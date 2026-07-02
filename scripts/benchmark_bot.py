"""Performance benchmark for the GTO Bot decision pipeline.

Measures decision latency, cache hit rates, and P99 latency across
different game configurations (player count, stack depth, hand count).

Usage:
    python scripts/benchmark_bot.py
"""
import random
import time
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.table import Table
from bot.gto_bot import GTOBot
from strategy.loader import StrategyLoader


def run_benchmark(num_players: int, num_hands: int, stack_bb: int,
                  seed: int = 42, warmup: bool = True) -> dict:
    """Run a benchmark for a specific game configuration.

    Returns dict with latency stats, cache hit rates, and timing.
    """
    random.seed(seed)
    StrategyLoader._default_instance = None
    shared_loader = StrategyLoader(cache_size=200)

    warmup_time = 0.0
    if warmup:
        stack_depth = f"{stack_bb}bb"
        t0 = time.time()
        shared_loader.warmup(num_players=num_players, stack_depth=stack_depth)
        warmup_time = time.time() - t0

    table = Table(num_players=num_players, stack_bb=stack_bb)
    bots = {}
    for p in table.state.players:
        bots[p.seat] = GTOBot(p, loader=shared_loader)

    decision_times = []
    sources = {"lookup": 0, "closest": 0, "fallback": 0}
    hand_times = []

    for hand_num in range(num_hands):
        state = table.start_hand()
        actions_this_hand = 0
        t_hand = time.time()

        while not state.is_hand_over and actions_this_hand < 200:
            current = state.get_player_at_seat(state.current_seat)
            if not current or not current.can_act():
                break
            available = table.get_available_actions()
            if not available:
                break

            bot = bots.get(current.seat, GTOBot(current, loader=shared_loader))
            t1 = time.time()
            action = bot.decide(state, available, table.get_position_name(current.seat))
            dt_ms = (time.time() - t1) * 1000
            decision_times.append(dt_ms)

            sources[bot.last_source] = sources.get(bot.last_source, 0) + 1
            state = table.process_action(action)
            actions_this_hand += 1

        hand_times.append(time.time() - t_hand)
        table.get_showdown_results()
        table.advance_dealer()

    total_decisions = sum(sources.values())
    decision_times.sort()

    if decision_times:
        avg_ms = sum(decision_times) / len(decision_times)
        p50 = decision_times[len(decision_times) // 2]
        p95 = decision_times[int(len(decision_times) * 0.95)]
        p99 = decision_times[int(len(decision_times) * 0.99)]
        max_ms = decision_times[-1]
    else:
        avg_ms = p50 = p95 = p99 = max_ms = 0

    lookup_rate = sources["lookup"] / total_decisions * 100 if total_decisions else 0

    return {
        "config": f"{num_players}p/{stack_bb}bb/{num_hands}h",
        "num_players": num_players,
        "stack_bb": stack_bb,
        "num_hands": num_hands,
        "total_decisions": total_decisions,
        "warmup_s": round(warmup_time, 2),
        "sources": sources,
        "cache_entries": shared_loader.cache.size(),
        "lookup_rate_pct": round(lookup_rate, 1),
        "latency_avg_ms": round(avg_ms, 1),
        "latency_p50_ms": round(p50, 1),
        "latency_p95_ms": round(p95, 1),
        "latency_p99_ms": round(p99, 1),
        "latency_max_ms": round(max_ms, 1),
        "total_time_s": round(sum(hand_times), 2),
        "avg_hand_s": round(sum(hand_times) / num_hands, 3) if num_hands else 0,
    }


def print_report(results: list[dict]):
    """Print a formatted benchmark report."""
    print("\n" + "=" * 72)
    print("GTO Bot Performance Benchmark Report")
    print("=" * 72)

    print(f"\n{'Config':<18} {'Decisions':>10} {'Cache':>6} {'Hit%':>6} "
          f"{'Avg':>7} {'P50':>7} {'P95':>7} {'P99':>7} {'Max':>8} {'s/hand':>7}")
    print("-" * 72)

    for r in results:
        print(f"{r['config']:<18} {r['total_decisions']:>10} {r['cache_entries']:>6} "
              f"{r['lookup_rate_pct']:>5.1f}% "
              f"{r['latency_avg_ms']:>6.1f} {r['latency_p50_ms']:>6.1f} "
              f"{r['latency_p95_ms']:>6.1f} {r['latency_p99_ms']:>6.1f} "
              f"{r['latency_max_ms']:>7.1f} {r['avg_hand_s']:>6.3f}")

    print("-" * 72)

    # Summary
    all_p99 = [r["latency_p99_ms"] for r in results]
    all_p95 = [r["latency_p95_ms"] for r in results]
    avg_p99 = sum(all_p99) / len(all_p99) if all_p99 else 0

    print(f"\nTargets:")
    print(f"  P95 < 100ms:   {'PASS' if max(all_p95) < 100 else 'FAIL'} (worst P95 = {max(all_p95):.1f}ms)")
    print(f"  P99 < 200ms:   {'PASS' if max(all_p99) < 200 else 'FAIL'} (worst P99 = {max(all_p99):.1f}ms)")
    print(f"  Avg P99:       {avg_p99:.1f}ms")

    total_decisions = sum(r["total_decisions"] for r in results)
    total_lookup = sum(r["sources"]["lookup"] for r in results)
    print(f"  Overall cache: {total_lookup / total_decisions * 100:.1f}% ({total_lookup}/{total_decisions})")

    print("\nDecision Sources Breakdown:")
    for r in results:
        s = r["sources"]
        total = sum(s.values())
        if total == 0:
            continue
        print(f"  {r['config']}: lookup={s['lookup']}({s['lookup']/total*100:.0f}%) "
              f"closest={s['closest']}({s['closest']/total*100:.0f}%) "
              f"fallback={s['fallback']}({s['fallback']/total*100:.0f}%)")


def main():
    configs = [
        # (num_players, num_hands, stack_bb)
        (2, 100, 100),   # Heads-up cash
        (6, 50, 100),    # 6-max cash
        (9, 30, 100),    # Full ring
        (2, 50, 250),    # Deep stack HU
        (4, 30, 400),    # Ultra deep
        (4, 30, 20),     # Short stack
    ]

    results = []
    for np_, nh_, sb_ in configs:
        print(f"Running {np_}p/{sb_}bb/{nh_}h...", end=" ", flush=True)
        t0 = time.time()
        r = run_benchmark(np_, nh_, sb_)
        elapsed = time.time() - t0
        print(f"done ({elapsed:.1f}s, {r['total_decisions']} decisions)")
        results.append(r)

    print_report(results)


if __name__ == "__main__":
    main()
