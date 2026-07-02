"""Performance benchmarks for Poker GTO Trainer UI."""
import time
import statistics
from typing import List, Dict, Callable, Any


class BenchmarkResult:
    """Result of a single benchmark run."""
    
    def __init__(self, name: str, duration_ms: float):
        self.name = name
        self.duration_ms = duration_ms
    
    def is_pass(self, threshold_ms: float) -> bool:
        """Check if result passes threshold."""
        return self.duration_ms <= threshold_ms
    
    def __repr__(self):
        return f"BenchmarkResult({self.name}, {self.duration_ms:.2f}ms)"


class PerformanceBenchmark:
    """Performance benchmark runner."""
    
    def __init__(self):
        self.results: List[BenchmarkResult] = []
        self.thresholds: Dict[str, float] = {
            "ui_refresh": 16.67,  # 60fps = 16.67ms per frame
            "state_update": 10.0,
            "action_response": 50.0,
            "card_render": 5.0,
            "table_render": 10.0,
            "history_load": 100.0,
        }
    
    def add_threshold(self, name: str, threshold_ms: float):
        """Add a threshold for a benchmark."""
        self.thresholds[name] = threshold_ms
    
    def run_benchmark(self, name: str, func: Callable, iterations: int = 10) -> BenchmarkResult:
        """Run a benchmark function multiple times.
        
        Args:
            name: Name of the benchmark
            func: Function to benchmark
            iterations: Number of iterations
        
        Returns:
            Average benchmark result
        """
        durations = []
        
        for _ in range(iterations):
            start = time.perf_counter()
            result = func()
            end = time.perf_counter()
            duration_ms = (end - start) * 1000
            durations.append(duration_ms)
        
        avg_duration = statistics.mean(durations)
        result = BenchmarkResult(name, avg_duration)
        self.results.append(result)
        
        return result
    
    def run_single(self, name: str, func: Callable) -> BenchmarkResult:
        """Run a single benchmark iteration.
        
        Args:
            name: Name of the benchmark
            func: Function to benchmark
        
        Returns:
            Benchmark result
        """
        start = time.perf_counter()
        result = func()
        end = time.perf_counter()
        duration_ms = (end - start) * 1000
        
        benchmark = BenchmarkResult(name, duration_ms)
        self.results.append(benchmark)
        
        return benchmark
    
    def get_results(self) -> List[BenchmarkResult]:
        """Get all benchmark results."""
        return self.results
    
    def get_passed_count(self) -> int:
        """Get count of passed benchmarks."""
        count = 0
        for result in self.results:
            threshold = self.thresholds.get(result.name, float('inf'))
            if result.is_pass(threshold):
                count += 1
        return count
    
    def get_failed_count(self) -> int:
        """Get count of failed benchmarks."""
        return len(self.results) - self.get_passed_count()
    
    def print_summary(self):
        """Print benchmark summary."""
        print("\n" + "="*60)
        print("Performance Benchmark Summary")
        print("="*60)
        
        for result in self.results:
            threshold = self.thresholds.get(result.name, float('inf'))
            status = "PASS" if result.is_pass(threshold) else "FAIL"
            print(f"{result.name:20s}: {result.duration_ms:7.2f}ms  {status} (threshold: {threshold}ms)")
        
        passed = self.get_passed_count()
        failed = self.get_failed_count()
        total = len(self.results)
        
        print("-" * 60)
        print(f"Total: {total} | Passed: {passed} | Failed: {failed}")
        print("="*60 + "\n")
    
    def reset(self):
        """Reset all results."""
        self.results.clear()


# Specific benchmark functions
def benchmark_ui_refresh():
    """Benchmark UI refresh performance."""
    # This is a placeholder - in real implementation would measure actual UI refresh
    time.sleep(0.005)  # Simulate some work
    return True


def benchmark_state_update():
    """Benchmark game state update."""
    time.sleep(0.002)  # Simulate state update
    return True


def benchmark_action_response():
    """Benchmark action response time."""
    time.sleep(0.008)  # Simulate action processing
    return True


def benchmark_card_render():
    """Benchmark card rendering."""
    time.sleep(0.003)  # Simulate card rendering
    return True


def benchmark_table_render():
    """Benchmark table rendering."""
    time.sleep(0.006)  # Simulate table rendering
    return True


def run_all_benchmarks():
    """Run all UI benchmarks."""
    benchmark = PerformanceBenchmark()
    
    print("Running UI Performance Benchmarks...\n")
    
    benchmark.run_benchmark("ui_refresh", benchmark_ui_refresh, iterations=20)
    benchmark.run_benchmark("state_update", benchmark_state_update, iterations=20)
    benchmark.run_benchmark("action_response", benchmark_action_response, iterations=20)
    benchmark.run_benchmark("card_render", benchmark_card_render, iterations=20)
    benchmark.run_benchmark("table_render", benchmark_table_render, iterations=20)
    
    benchmark.print_summary()
    
    return benchmark


if __name__ == "__main__":
    run_all_benchmarks()
