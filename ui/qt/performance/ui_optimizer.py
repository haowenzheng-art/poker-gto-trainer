"""
UI refresh rate optimization and update batching.

This module provides:
- Efficient UI updates
- Batched refresh operations
- Smart update scheduling
- 60fps target optimization
"""
from typing import Dict, Set, Callable, Optional, List, Any
from collections import defaultdict, deque
from dataclasses import dataclass, field
from PyQt6.QtCore import QObject, pyqtSignal, QTimer, QEventLoop
from PyQt6.QtWidgets import QWidget

from ui.qt.performance.monitor import performance_monitor


@dataclass
class UpdateRequest:
    """A UI update request."""
    widget_id: int
    update_type: str
    data: Any = None
    priority: int = 0  # Higher priority = update first


@dataclass
class UpdateStats:
    """Statistics for UI updates."""
    total_updates: int = 0
    batched_updates: int = 0
    skipped_updates: int = 0
    avg_batch_size: float = 0.0


class UpdateBatcher(QObject):
    """Batch UI updates for efficient rendering."""

    # Signals
    batch_processed = pyqtSignal(int)  # Number of updates processed

    def __init__(self, batch_interval_ms: int = 16, parent: Optional[QObject] = None):
        super().__init__(parent)

        self._batch_interval_ms = batch_interval_ms  # ~60fps
        self._pending_updates: Dict[int, List[UpdateRequest]] = defaultdict(list)
        self._widget_updates: Set[int] = set()

        # Update timer
        self._batch_timer = QTimer(self)
        self._batch_timer.timeout.connect(self._process_batch)
        self._batch_timer.setSingleShot(True)

        # Stats
        self._stats = UpdateStats()

        # Maximum updates per frame
        self._max_updates_per_frame = 50

    def request_update(self, widget: QWidget, update_type: str,
                       data: Any = None, priority: int = 0):
        """Request an update for a widget.

        Args:
            widget: Widget to update
            update_type: Type of update
            data: Optional data for the update
            priority: Update priority
        """
        widget_id = id(widget)

        # Check if widget is still alive
        if not hasattr(widget, 'parent') or widget.parent() is None:
            return

        # Add to pending updates
        self._pending_updates[widget_id].append(
            UpdateRequest(widget_id, update_type, data, priority)
        )
        self._widget_updates.add(widget_id)

        # Start timer if not running
        if not self._batch_timer.isActive():
            self._batch_timer.start(self._batch_interval_ms)

    def cancel_update(self, widget: QWidget, update_type: Optional[str] = None):
        """Cancel pending updates for a widget.

        Args:
            widget: Widget to cancel updates for
            update_type: Specific update type to cancel, or None for all
        """
        widget_id = id(widget)

        if update_type is None:
            # Cancel all updates for this widget
            if widget_id in self._pending_updates:
                self._stats.skipped_updates += len(self._pending_updates[widget_id])
                del self._pending_updates[widget_id]
            self._widget_updates.discard(widget_id)
        else:
            # Cancel specific update type
            if widget_id in self._pending_updates:
                remaining = []
                for req in self._pending_updates[widget_id]:
                    if req.update_type != update_type:
                        remaining.append(req)
                    else:
                        self._stats.skipped_updates += 1

                if remaining:
                    self._pending_updates[widget_id] = remaining
                else:
                    del self._pending_updates[widget_id]
                    self._widget_updates.discard(widget_id)

    def _process_batch(self):
        """Process all pending updates."""
        if not self._pending_updates:
            return

        # Track widget objects (they may have been deleted)
        widget_map: Dict[int, QWidget] = {}
        for widget_id in list(self._widget_updates):
            # Find the widget by iterating through parent's children
            # This is a simple approach - in production, use widget registry
            pass

        # Process updates by priority
        all_updates = []
        for widget_id, updates in self._pending_updates.items():
            all_updates.extend(updates)

        # Sort by priority
        all_updates.sort(key=lambda x: x.priority, reverse=True)

        # Limit updates per frame
        updates_to_process = all_updates[:self._max_updates_per_frame]

        # Process updates
        processed = 0
        for req in updates_to_process:
            # Here you would actually apply the update
            # This is a placeholder for the actual update logic
            processed += 1

        # Update stats
        self._stats.total_updates += processed
        self._stats.batched_updates += 1
        self._stats.avg_batch_size = (
            self._stats.avg_batch_size * 0.9 + processed * 0.1
        )

        # Clear processed updates
        self._pending_updates.clear()
        self._widget_updates.clear()

        self.batch_processed.emit(processed)

    def get_stats(self) -> UpdateStats:
        """Get update statistics.

        Returns:
            UpdateStats
        """
        return self._stats

    def reset_stats(self):
        """Reset statistics."""
        self._stats = UpdateStats()

    def set_max_updates_per_frame(self, count: int):
        """Set maximum updates per frame.

        Args:
            count: Maximum updates
        """
        self._max_updates_per_frame = count

    def set_batch_interval(self, interval_ms: int):
        """Set batch interval.

        Args:
            interval_ms: Interval in milliseconds
        """
        self._batch_interval_ms = interval_ms


class SmartUpdater(QObject):
    """Intelligent UI updater with performance-aware scheduling."""

    update_completed = pyqtSignal()

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)

        self._update_queue: deque = deque()
        self._is_updating = False
        self._deferred_updates: List[Callable] = []

        # Performance-aware settings
        self._target_fps = 60
        self._min_frame_time_ms = 1000 / self._target_fps

        # Throttling
        self._update_throttle_ms = 16  # Minimum time between updates
        self._last_update_time = 0

    def schedule_update(self, callback: Callable, priority: int = 0):
        """Schedule an update callback.

        Args:
            callback: Function to call
            priority: Update priority
        """
        self._update_queue.append((callback, priority))

        # Process immediately if not updating
        if not self._is_updating:
            QTimer.singleShot(0, self._process_queue)

    def schedule_deferred(self, callback: Callable):
        """Schedule a deferred update (executed after all immediate updates).

        Args:
            callback: Function to call
        """
        self._deferred_updates.append(callback)

    def _process_queue(self):
        """Process the update queue."""
        if self._is_updating:
            return

        import time

        # Check if we should throttle
        current_time = time.perf_counter() * 1000
        time_since_last_update = current_time - self._last_update_time

        if time_since_last_update < self._update_throttle_ms:
            # Wait before processing
            QTimer.singleShot(
                int(self._update_throttle_ms - time_since_last_update),
                self._process_queue
            )
            return

        self._is_updating = True
        self._last_update_time = current_time

        # Process all queued updates
        while self._update_queue:
            callback, _ = self._update_queue.popleft()
            try:
                callback()
            except Exception:
                pass

        # Process deferred updates
        for callback in self._deferred_updates:
            try:
                callback()
            except Exception:
                pass
        self._deferred_updates.clear()

        self._is_updating = False
        self.update_completed.emit()

    def is_updating(self) -> bool:
        """Check if currently updating.

        Returns:
            True if updating
        """
        return self._is_updating

    def get_queue_size(self) -> int:
        """Get number of pending updates.

        Returns:
            Queue size
        """
        return len(self._update_queue)


class WidgetUpdateOptimizer:
    """Optimize updates for specific widgets."""

    def __init__(self):
        self._widget_states: Dict[int, Dict] = {}
        self._update_handlers: Dict[str, Callable] = {}

    def register_update_handler(self, update_type: str, handler: Callable):
        """Register a handler for a specific update type.

        Args:
            update_type: Type of update
            handler: Handler function
        """
        self._update_handlers[update_type] = handler

    def should_update(self, widget: QWidget, update_type: str, data: Any) -> bool:
        """Check if a widget should be updated.

        Args:
            widget: Widget to check
            update_type: Type of update
            data: Update data

        Returns:
            True if update should proceed
        """
        widget_id = id(widget)

        if widget_id not in self._widget_states:
            self._widget_states[widget_id] = {}
            return True

        last_state = self._widget_states[widget_id].get(update_type)

        # Compare with last state
        if last_state is None:
            return True

        # Simple comparison - can be overridden for more complex logic
        if isinstance(data, dict):
            return data != last_state
        else:
            return data != last_state

    def record_update(self, widget: QWidget, update_type: str, data: Any):
        """Record an update for a widget.

        Args:
            widget: Widget
            update_type: Type of update
            data: Update data
        """
        widget_id = id(widget)

        if widget_id not in self._widget_states:
            self._widget_states[widget_id] = {}

        self._widget_states[widget_id][update_type] = data

    def clear_widget(self, widget: QWidget):
        """Clear recorded state for a widget.

        Args:
            widget: Widget to clear
        """
        widget_id = id(widget)
        if widget_id in self._widget_states:
            del self._widget_states[widget_id]


# Global instances
update_batcher = UpdateBatcher()
smart_updater = SmartUpdater()
widget_optimizer = WidgetUpdateOptimizer()


def request_widget_update(widget: QWidget, update_type: str, data: Any = None):
    """Request an optimized update for a widget.

    Args:
        widget: Widget to update
        update_type: Type of update
        data: Update data
    """
    # Check if update is needed
    if widget_optimizer.should_update(widget, update_type, data):
        update_batcher.request_update(widget, update_type, data)
        widget_optimizer.record_update(widget, update_type, data)


def schedule_update(callback: Callable, priority: int = 0):
    """Schedule an update callback.

    Args:
        callback: Function to call
        priority: Update priority
    """
    smart_updater.schedule_update(callback, priority)


def register_update_handler(update_type: str, handler: Callable):
    """Register an update handler.

    Args:
        update_type: Type of update
        handler: Handler function
    """
    widget_optimizer.register_update_handler(update_type, handler)