"""
Performance monitoring and optimization for Poker GTO Trainer.

This package provides tools for:
- Performance monitoring
- FPS optimization
- Memory leak detection
- UI refresh optimization
"""

from ui.qt.performance.monitor import (
    PerformanceMonitor,
    PerformanceProfiler,
    performance_monitor,
)

__all__ = [
    'PerformanceMonitor',
    'PerformanceProfiler',
    'performance_monitor',
]