"""
Performance monitoring and profiling for Poker GTO Trainer.

This module provides:
- FPS monitoring with 60fps target
- Response time tracking
- Memory usage monitoring
- UI refresh rate optimization
- Performance benchmarking
"""
import time
import tracemalloc
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, field
from collections import deque
from PyQt6.QtCore import QObject, pyqtSignal, QTimer, QElapsedTimer


@dataclass
class PerformanceMetric:
    """A single performance metric measurement."""
    name: str
    value: float
    unit: str
    timestamp: float = field(default_factory=time.time)


@dataclass
class FrameMetric:
    """Frame rendering metric."""
    frame_time_ms: float
    fps: float
    timestamp: float = field(default_factory=time.time)


@dataclass
class ResponseTimeMetric:
    """Response time metric for user actions."""
    action: str
    response_time_ms: float
    timestamp: float = field(default_factory=time.time)


class PerformanceMonitor(QObject):
    """Main performance monitoring class."""

    # Signals
    fps_updated = pyqtSignal(float)
    frame_time_updated = pyqtSignal(float)
    performance_warning = pyqtSignal(str)
    memory_updated = pyqtSignal(float)

    # Performance thresholds
    TARGET_FPS = 60.0
    MAX_RESPONSE_TIME_MS = 50.0
    WARNING_FPS = 30.0
    CRITICAL_FPS = 20.0
    MAX_MEMORY_MB = 500.0

    def __init__(self, parent: Optional[QObject] = None):
        super().__init__(parent)

        # Frame tracking
        self._frame_times: deque = deque(maxlen=120)  # Last 2 seconds at 60fps
        self._fps_history: deque = deque(maxlen=300)  # Last 5 seconds
        self._current_fps = 0.0

        # Response time tracking
        self._response_times: Dict[str, deque] = {}
        self._action_start_times: Dict[str, float] = {}

        # Memory tracking
        self._memory_history: deque = deque(maxlen=60)  # Last minute
        self._peak_memory_mb = 0.0

        # Timers
        self._frame_timer = QElapsedTimer()
        self._last_frame_time = 0.0
        self._monitoring_enabled = True

        # Benchmark timers
        self._benchmark_timers: Dict[str, float] = {}

        # FPS update timer
        self._fps_update_timer = QTimer(self)
        self._fps_update_timer.timeout.connect(self._update_fps)
        self._fps_update_timer.start(100)  # Update every 100ms

        # Memory monitoring timer
        self._memory_timer = QTimer(self)
        self._memory_timer.timeout.connect(self._update_memory)
        self._memory_timer.start(1000)  # Update every second

        # Start frame timer
        self._frame_timer.start()

    def start_frame(self):
        """Mark the start of a frame."""
        self._last_frame_time = self._frame_timer.nsecsElapsed() / 1_000_000

    def end_frame(self):
        """Mark the end of a frame and record frame time."""
        if not self._monitoring_enabled:
            return

        current_time = self._frame_timer.nsecsElapsed() / 1_000_000
        frame_time = current_time - self._last_frame_time

        self._frame_times.append(frame_time)

        # Reset for next frame
        self._last_frame_time = current_time

    def _update_fps(self):
        """Update FPS calculation."""
        if not self._monitoring_enabled or len(self._frame_times) < 10:
            return

        # Calculate average frame time over last second
        recent_frames = list(self._frame_times)
        avg_frame_time = sum(recent_frames) / len(recent_frames)

        if avg_frame_time > 0:
            fps = 1000.0 / avg_frame_time
            self._current_fps = fps
            self._fps_history.append(fps)

            self.fps_updated.emit(fps)
            self.frame_time_updated.emit(avg_frame_time)

            # Check for performance warnings
            if fps < self.CRITICAL_FPS:
                self.performance_warning.emit(
                    f"CRITICAL: Low FPS detected ({fps:.1f} fps)")
            elif fps < self.WARNING_FPS:
                self.performance_warning.emit(
                    f"Warning: Low FPS detected ({fps:.1f} fps)")

    def _update_memory(self):
        """Update memory usage."""
        if not self._monitoring_enabled:
            return

        tracemalloc.start()
        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        current_mb = current / 1024 / 1024
        peak_mb = peak / 1024 / 1024

        self._memory_history.append(current_mb)
        self._peak_memory_mb = max(self._peak_memory_mb, peak_mb)

        self.memory_updated.emit(current_mb)

        # Check for memory warnings
        if current_mb > self.MAX_MEMORY_MB:
            self.performance_warning.emit(
                f"Warning: High memory usage ({current_mb:.1f} MB)")

    def start_action(self, action_name: str):
        """Start timing an action.

        Args:
            action_name: Name of the action being timed
        """
        self._action_start_times[action_name] = time.perf_counter()

    def end_action(self, action_name: str) -> float:
        """End timing an action and record response time.

        Args:
            action_name: Name of the action

        Returns:
            Response time in milliseconds
        """
        if action_name not in self._action_start_times:
            return 0.0

        end_time = time.perf_counter()
        start_time = self._action_start_times[action_name]
        response_time_ms = (end_time - start_time) * 1000

        # Store response time
        if action_name not in self._response_times:
            self._response_times[action_name] = deque(maxlen=100)
        self._response_times[action_name].append(response_time_ms)

        # Clean up
        del self._action_start_times[action_name]

        # Check for response time warning
        if response_time_ms > self.MAX_RESPONSE_TIME_MS:
            self.performance_warning.emit(
                f"Warning: Slow response time for {action_name} "
                f"({response_time_ms:.1f} ms)")

        return response_time_ms

    def start_benchmark(self, name: str):
        """Start a benchmark.

        Args:
            name: Name of the benchmark
        """
        self._benchmark_timers[name] = time.perf_counter()

    def end_benchmark(self, name: str) -> float:
        """End a benchmark.

        Args:
            name: Name of the benchmark

        Returns:
            Elapsed time in seconds
        """
        if name not in self._benchmark_timers:
            return 0.0

        elapsed = time.perf_counter() - self._benchmark_timers[name]
        del self._benchmark_timers[name]

        return elapsed

    def benchmark_function(self, name: str, func: Callable, *args, **kwargs):
        """Benchmark a function call.

        Args:
            name: Name for the benchmark
            func: Function to benchmark
            *args: Positional arguments
            **kwargs: Keyword arguments

        Returns:
            Result of the function and elapsed time
        """
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start

        return result, elapsed

    def get_current_fps(self) -> float:
        """Get current FPS.

        Returns:
            Current frames per second
        """
        return self._current_fps

    def get_average_fps(self, seconds: int = 5) -> float:
        """Get average FPS over a time period.

        Args:
            seconds: Time period in seconds

        Returns:
            Average frames per second
        """
        if len(self._fps_history) < 10:
            return self._current_fps

        num_samples = min(len(self._fps_history), seconds * 10)  # 10 updates per second
        recent_fps = list(self._fps_history)[-num_samples:]
        return sum(recent_fps) / len(recent_fps) if recent_fps else 0.0

    def get_frame_time(self) -> float:
        """Get current frame time.

        Returns:
            Frame time in milliseconds
        """
        if len(self._frame_times) > 0:
            return self._frame_times[-1]
        return 0.0

    def get_average_frame_time(self, frames: int = 60) -> float:
        """Get average frame time.

        Args:
            frames: Number of frames to average

        Returns:
            Average frame time in milliseconds
        """
        if len(self._frame_times) < frames:
            return self.get_frame_time()

        recent_frames = list(self._frame_times)[-frames:]
        return sum(recent_frames) / len(recent_frames)

    def get_response_time(self, action_name: str) -> Optional[float]:
        """Get average response time for an action.

        Args:
            action_name: Name of the action

        Returns:
            Average response time in milliseconds, or None if not available
        """
        if action_name not in self._response_times or len(self._response_times[action_name]) == 0:
            return None

        times = list(self._response_times[action_name])
        return sum(times) / len(times)

    def get_all_response_times(self) -> Dict[str, float]:
        """Get average response times for all actions.

        Returns:
            Dictionary of action names to average response times
        """
        result = {}
        for action_name, times in self._response_times.items():
            if times:
                result[action_name] = sum(times) / len(times)
        return result

    def get_memory_usage(self) -> float:
        """Get current memory usage.

        Returns:
            Memory usage in MB
        """
        if len(self._memory_history) > 0:
            return self._memory_history[-1]
        return 0.0

    def get_peak_memory_usage(self) -> float:
        """Get peak memory usage.

        Returns:
            Peak memory usage in MB
        """
        return self._peak_memory_mb

    def get_performance_summary(self) -> Dict:
        """Get a summary of all performance metrics.

        Returns:
            Dictionary with performance summary
        """
        return {
            "fps": {
                "current": self._current_fps,
                "average": self.get_average_fps(),
                "frame_time_ms": self.get_frame_time(),
                "avg_frame_time_ms": self.get_average_frame_time(),
            },
            "response_times": self.get_all_response_times(),
            "memory": {
                "current_mb": self.get_memory_usage(),
                "peak_mb": self.get_peak_memory_usage(),
            },
            "status": self._get_status(),
        }

    def _get_status(self) -> str:
        """Get overall performance status.

        Returns:
            Status string ('good', 'warning', 'critical')
        """
        fps = self._current_fps
        memory = self.get_memory_usage()

        if fps < self.CRITICAL_FPS or memory > self.MAX_MEMORY_MB * 1.5:
            return "critical"
        elif fps < self.WARNING_FPS or memory > self.MAX_MEMORY_MB:
            return "warning"
        else:
            return "good"

    def reset(self):
        """Reset all metrics."""
        self._frame_times.clear()
        self._fps_history.clear()
        self._response_times.clear()
        self._action_start_times.clear()
        self._memory_history.clear()
        self._peak_memory_mb = 0.0
        self._current_fps = 0.0

    def enable(self):
        """Enable performance monitoring."""
        self._monitoring_enabled = True

    def disable(self):
        """Disable performance monitoring."""
        self._monitoring_enabled = False

    def is_enabled(self) -> bool:
        """Check if monitoring is enabled.

        Returns:
            True if enabled
        """
        return self._monitoring_enabled


class PerformanceProfiler:
    """Context manager for profiling code blocks."""

    def __init__(self, monitor: PerformanceMonitor, name: str):
        self.monitor = monitor
        self.name = name

    def __enter__(self):
        self.monitor.start_action(self.name)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        elapsed = self.monitor.end_action(self.name)
        return False


# Global performance monitor instance
performance_monitor = PerformanceMonitor()