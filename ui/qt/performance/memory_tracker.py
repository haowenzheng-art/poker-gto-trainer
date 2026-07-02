"""
Memory leak detection and cleanup utilities.

This module provides:
- Memory usage tracking
- Leaked object detection
- Cleanup utilities
- Memory snapshots
"""
import gc
import sys
import weakref
import tracemalloc
from typing import Dict, List, Set, Optional, Callable, Any
from dataclasses import dataclass, field
from collections import defaultdict
from PyQt6.QtCore import QObject, pyqtSignal, QTimer
from PyQt6.QtWidgets import QWidget


@dataclass
class MemorySnapshot:
    """A snapshot of memory usage."""
    timestamp: float
    total_objects: int
    tracked_objects: Dict[str, int]
    memory_mb: float
    description: str = ""


@dataclass
class LeakedObject:
    """Information about a leaked object."""
    obj_id: int
    obj_type: str
    size_bytes: int
    traceback: str = ""


class ObjectTracker:
    """Track specific objects for leak detection."""

    def __init__(self):
        self._tracked_objects: Dict[int, weakref.ref] = {}
        self._object_info: Dict[int, Dict] = {}
        self._leaked_objects: List[LeakedObject] = []

    def track(self, obj: Any, info: Optional[Dict] = None):
        """Track an object.

        Args:
            obj: Object to track
            info: Additional info about the object
        """
        obj_id = id(obj)

        # Create weak reference
        ref = weakref.ref(obj, self._on_object_deleted)

        self._tracked_objects[obj_id] = ref
        self._object_info[obj_id] = info or {}

    def _on_object_deleted(self, ref: weakref.ref):
        """Called when a tracked object is deleted."""
        # Find and remove the object
        for obj_id, tracked_ref in list(self._tracked_objects.items()):
            if tracked_ref is ref:
                del self._tracked_objects[obj_id]
                if obj_id in self._object_info:
                    del self._object_info[obj_id]
                break

    def is_alive(self, obj: Any) -> bool:
        """Check if an object is still alive.

        Args:
            obj: Object to check

        Returns:
            True if object is still alive
        """
        obj_id = id(obj)
        if obj_id not in self._tracked_objects:
            return False

        ref = self._tracked_objects[obj_id]
        return ref() is not None

    def get_alive_count(self) -> int:
        """Get count of tracked objects still alive.

        Returns:
            Number of alive objects
        """
        count = 0
        for ref in self._tracked_objects.values():
            if ref() is not None:
                count += 1
        return count

    def cleanup(self):
        """Clean up dead references."""
        for obj_id in list(self._tracked_objects.keys()):
            if self._tracked_objects[obj_id]() is None:
                del self._tracked_objects[obj_id]
                if obj_id in self._object_info:
                    del self._object_info[obj_id]


class MemoryLeakDetector(QObject):
    """Detect memory leaks in Qt applications."""

    leak_detected = pyqtSignal(str)
    memory_warning = pyqtSignal(str)

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)

        self._snapshots: List[MemorySnapshot] = []
        self._baseline_snapshot: Optional[MemorySnapshot] = None
        self._object_tracker = ObjectTracker()

        # Monitoring settings
        self._monitoring_enabled = True
        self._check_interval_ms = 5000  # Check every 5 seconds
        self._leak_threshold_mb = 10.0  # Warn if leak > 10MB
        self._object_growth_threshold = 0.2  # Warn if object count grows > 20%

        # Timer for periodic checks
        self._check_timer = QTimer(self)
        self._check_timer.timeout.connect(self._check_memory)
        self._check_timer.start(self._check_interval_ms)

        # Track Qt widgets
        self._widget_refs: Dict[int, weakref.ref] = {}

    def start_tracking(self):
        """Start memory leak detection."""
        tracemalloc.start()
        self.take_baseline()

    def stop_tracking(self):
        """Stop memory leak detection."""
        self._check_timer.stop()
        tracemalloc.stop()

    def take_baseline(self, description: str = "baseline"):
        """Take a baseline memory snapshot.

        Args:
            description: Description for the snapshot
        """
        self._baseline_snapshot = self.take_snapshot(description)

    def take_snapshot(self, description: str = "") -> MemorySnapshot:
        """Take a memory snapshot.

        Args:
            description: Description for the snapshot

        Returns:
            MemorySnapshot
        """
        import time

        # Count objects by type
        objects_by_type = defaultdict(int)
        for obj in gc.get_objects():
            obj_type = type(obj).__name__
            objects_by_type[obj_type] += 1

        # Get memory usage
        current_mb = self._get_current_memory_mb()

        snapshot = MemorySnapshot(
            timestamp=time.time(),
            total_objects=sum(objects_by_type.values()),
            tracked_objects=dict(objects_by_type),
            memory_mb=current_mb,
            description=description,
        )

        self._snapshots.append(snapshot)

        return snapshot

    def _get_current_memory_mb(self) -> float:
        """Get current memory usage in MB.

        Returns:
            Memory usage in MB
        """
        try:
            current, _ = tracemalloc.get_traced_memory()
            return current / 1024 / 1024
        except Exception:
            return 0.0

    def _check_memory(self):
        """Check for memory leaks."""
        if not self._monitoring_enabled:
            return

        if self._baseline_snapshot is None:
            return

        current = self.take_snapshot("check")

        # Calculate differences
        memory_diff = current.memory_mb - self._baseline_snapshot.memory_mb
        object_diff = current.total_objects - self._baseline_snapshot.total_objects
        object_growth = object_diff / self._baseline_snapshot.total_objects if self._baseline_snapshot.total_objects > 0 else 0

        # Check for memory leak
        if memory_diff > self._leak_threshold_mb:
            self.leak_detected.emit(
                f"Memory leak detected: {memory_diff:.1f} MB growth since baseline")

        # Check for object count growth
        if object_growth > self._object_growth_threshold:
            self.leak_detected.emit(
                f"Object count growth: {object_diff} objects ({object_growth*100:.1f}%)")

        # Find which object types increased the most
        self._check_object_type_growth(current, self._baseline_snapshot)

    def _check_object_type_growth(self, current: MemorySnapshot,
                                   baseline: MemorySnapshot):
        """Check which object types have grown significantly."""
        growth_by_type = {}

        for obj_type, current_count in current.tracked_objects.items():
            baseline_count = baseline.tracked_objects.get(obj_type, 0)
            diff = current_count - baseline_count

            if diff > 10:  # Only report significant growth
                growth_by_type[obj_type] = diff

        if growth_by_type:
            # Sort by growth
            sorted_growth = sorted(growth_by_type.items(),
                                   key=lambda x: x[1], reverse=True)

            top_growth = sorted_growth[:5]
            growth_str = ", ".join([f"{t}: +{c}" for t, c in top_growth])
            self.memory_warning.emit(f"Object type growth: {growth_str}")

    def track_widget(self, widget: QWidget, name: str = ""):
        """Track a Qt widget for cleanup.

        Args:
            widget: Widget to track
            name: Optional name for the widget
        """
        widget_id = id(widget)

        # Create weak reference
        ref = weakref.ref(widget, lambda ref: self._on_widget_deleted(widget_id))

        self._widget_refs[widget_id] = ref

        if name:
            self._object_tracker.track(widget, {"type": "widget", "name": name})

    def _on_widget_deleted(self, widget_id: int):
        """Called when a tracked widget is deleted."""
        if widget_id in self._widget_refs:
            del self._widget_refs[widget_id]

    def get_tracked_widget_count(self) -> int:
        """Get count of tracked widgets still alive.

        Returns:
            Number of alive widgets
        """
        count = 0
        for ref in self._widget_refs.values():
            if ref() is not None:
                count += 1
        return count

    def force_garbage_collection(self) -> Dict:
        """Force garbage collection and return stats.

        Returns:
            Dictionary with collection stats
        """
        # Get stats before collection
        before_objects = len(gc.get_objects())

        # Run collection
        collected = gc.collect()

        # Get stats after
        after_objects = len(gc.get_objects())

        return {
            "before_objects": before_objects,
            "after_objects": after_objects,
            "collected": collected,
            "freed": before_objects - after_objects,
        }

    def get_object_count_by_type(self, obj_type: str) -> int:
        """Get count of objects of a specific type.

        Args:
            obj_type: Type name to count

        Returns:
            Number of objects
        """
        count = 0
        for obj in gc.get_objects():
            if type(obj).__name__ == obj_type:
                count += 1
        return count

    def get_largest_objects(self, count: int = 10) -> List[tuple]:
        """Get the largest objects by memory usage.

        Args:
            count: Number of objects to return

        Returns:
            List of (object_type, size_bytes) tuples
        """
        sizes = []

        for obj in gc.get_objects():
            try:
                size = sys.getsizeof(obj)
                sizes.append((type(obj).__name__, size))
            except Exception:
                pass

        # Sort by size descending
        sizes.sort(key=lambda x: x[1], reverse=True)

        return sizes[:count]

    def get_memory_history(self, limit: int = 10) -> List[MemorySnapshot]:
        """Get recent memory snapshots.

        Args:
            limit: Maximum number of snapshots

        Returns:
            List of recent snapshots
        """
        return self._snapshots[-limit:]

    def reset(self):
        """Reset tracking."""
        self._snapshots.clear()
        self._baseline_snapshot = None
        self._object_tracker = ObjectTracker()
        self._widget_refs.clear()

    def enable(self):
        """Enable leak detection."""
        self._monitoring_enabled = True

    def disable(self):
        """Disable leak detection."""
        self._monitoring_enabled = False

    def is_enabled(self) -> bool:
        """Check if leak detection is enabled.

        Returns:
            True if enabled
        """
        return self._monitoring_enabled


class CleanupManager:
    """Manage cleanup of resources."""

    def __init__(self):
        self._cleanup_handlers: List[Callable] = []

    def register_cleanup(self, handler: Callable):
        """Register a cleanup handler.

        Args:
            handler: Function to call during cleanup
        """
        self._cleanup_handlers.append(handler)

    def cleanup(self):
        """Run all cleanup handlers."""
        for handler in self._cleanup_handlers:
            try:
                handler()
            except Exception:
                pass

    def force_gc(self) -> int:
        """Force garbage collection.

        Returns:
            Number of objects collected
        """
        return gc.collect()


# Global leak detector instance
leak_detector = MemoryLeakDetector()
cleanup_manager = CleanupManager()


def track_object(obj: Any, name: str = ""):
    """Track an object for leak detection.

    Args:
        obj: Object to track
        name: Optional name
    """
    leak_detector._object_tracker.track(obj, {"name": name})


def track_widget(widget: QWidget, name: str = ""):
    """Track a Qt widget for leak detection.

    Args:
        widget: Widget to track
        name: Optional name
    """
    leak_detector.track_widget(widget, name)


def force_cleanup():
    """Force cleanup and garbage collection."""
    stats = leak_detector.force_garbage_collection()
    return stats