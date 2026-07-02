#!/usr/bin/env python3
"""Postflop strategy precomputation script.

Usage:
    python scripts/run_postflop_solving.py                          # All depths, sequential
    python scripts/run_postflop_solving.py --depth 100bb            # Only 100bb
    python scripts/run_postflop_solving.py --depth 100bb --street flop
    python scripts/run_postflop_solving.py --parallel 4             # 4 parallel workers
    python scripts/run_postflop_solving.py --sims 500               # More accuracy
    python scripts/run_postflop_solving.py --continue               # Skip existing
    python scripts/run_postflop_solving.py --list                   # Just list scenarios
"""
import argparse
import json
import os
import sys
import time

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from solver.postflop_scenario_generator import (
    generate_postflop_scenarios, export_postflop_scenarios,
    postflop_scenario_summary,
)
from solver.batch_solver import BatchSolver, generate_report


def parse_args():
    parser = argparse.ArgumentParser(description="Postflop strategy precomputation")
    parser.add_argument("--depth", type=str, default=None,
                        help="Stack depth to solve (100bb, 250bb, 400bb). Default: all")
    parser.add_argument("--street", type=str, default=None,
                        help="Street to solve (flop, turn, river). Default: all")
    parser.add_argument("--pot-type", type=str, default=None,
                        help="Pot type (srp, 3bet, 4bet). Default: all")
    parser.add_argument("--texture", type=str, default=None,
                        help="Board texture filter (dry, semi_wet, wet). Default: all")
    parser.add_argument("--parallel", type=int, default=1,
                        help="Number of parallel workers (default: 1)")
    parser.add_argument("--sims", type=int, default=200,
                        help="Monte Carlo simulations per hand (default: 200)")
    parser.add_argument("--continue", dest="skip_existing", action="store_true",
                        help="Skip already-solved scenarios")
    parser.add_argument("--no-validate", action="store_true",
                        help="Skip validation pass")
    parser.add_argument("--list", action="store_true",
                        help="Just list scenarios without solving")
    parser.add_argument("--output", type=str, default="data/postflop",
                        help="Output directory (default: data/postflop)")
    parser.add_argument("--players", type=int, default=6,
                        help="Number of players (default: 6)")
    return parser.parse_args()


def main():
    args = parse_args()

    # Determine which depths to solve
    if args.depth:
        depths = [args.depth]
    else:
        depths = ["100bb", "250bb", "400bb"]

    print(f"=== Postflop Strategy Precomputation ===")
    print(f"Depths: {depths}")
    print(f"Players: {args.players}")
    print(f"Parallel: {args.parallel}")
    print(f"Simulations: {args.sims}")
    print()

    # Generate scenarios
    scenarios = generate_postflop_scenarios(
        stack_depths=depths, num_players=args.players
    )

    # Apply filters
    if args.street:
        scenarios = [s for s in scenarios if s.street == args.street]
    if args.pot_type:
        scenarios = [s for s in scenarios if s.pot_type == args.pot_type]
    if args.texture:
        scenarios = [s for s in scenarios if s.board_texture == args.texture]

    summary = postflop_scenario_summary(scenarios)

    print(f"Total scenarios: {summary['total']}")
    print(f"By pot type: {summary['by_pot_type']}")
    print(f"By depth: {summary['by_depth']}")
    print(f"By street: {summary['by_street']}")
    print(f"By texture: {summary['by_texture']}")
    print()

    # Export scenario definitions
    scenario_path = os.path.join(args.output, "..", "scenarios", "postflop_scenarios.json")
    export_postflop_scenarios(scenarios, scenario_path)
    print(f"Scenario definitions exported to {scenario_path}")

    if args.list:
        for s in scenarios[:20]:
            board_str = "".join(s.board)
            print(f"  {s.id} [{s.pot_type}/{s.board_texture}_{s.board_strength}] "
                  f"{s.stack_depth} {board_str} {'IP' if s.is_ip else 'OOP'}")
        if len(scenarios) > 20:
            print(f"  ... and {len(scenarios) - 20} more")
        return

    # Confirm before starting
    print(f"\nAbout to solve {summary['total']} scenarios...")
    if args.skip_existing:
        print("(Existing results will be skipped)")
    try:
        confirm = input("Proceed? [Y/n] ").strip().lower()
        if confirm in ('n', 'no'):
            print("Aborted.")
            return
    except (EOFError, KeyboardInterrupt):
        print("\nAborted.")
        return

    # Progress callback
    last_report_time = [0]

    def on_progress(progress):
        now = time.time()
        done = progress.completed + progress.failed + progress.skipped
        is_done = done >= progress.total
        if now - last_report_time[0] >= 2.0 or is_done:
            last_report_time[0] = now
            print(f"\r  {progress.summary()}", end="", flush=True)
            if is_done:
                print()

    # Run batch
    solver = BatchSolver(
        output_dir=args.output,
        max_workers=args.parallel,
        simulations=args.sims,
        skip_existing=args.skip_existing,
        validate=not args.no_validate,
        on_progress=on_progress,
    )

    start = time.time()
    progress = solver.run(scenarios)
    elapsed = time.time() - start

    print()
    print(f"=== Precomputation Complete ===")
    print(f"Total: {progress.total}")
    print(f"Completed: {progress.completed}")
    print(f"Failed: {progress.failed}")
    print(f"Skipped: {progress.skipped}")
    print(f"Validated OK: {progress.validated_ok}")
    print(f"Validated Fail: {progress.validated_fail}")
    print(f"Elapsed: {elapsed:.1f}s")
    if progress.errors:
        print(f"\nErrors ({len(progress.errors)}):")
        for err in progress.errors[:10]:
            print(f"  {err}")
        if len(progress.errors) > 10:
            print(f"  ... and {len(progress.errors) - 10} more")

    # Generate report
    report_path = os.path.join(args.output, "precompute_report.json")
    generate_report(progress, report_path)
    print(f"\nReport saved to {report_path}")

    # Show index summary
    for depth in depths:
        index_path = os.path.join(args.output, depth, "index.json")
        if os.path.exists(index_path):
            with open(index_path) as f:
                idx = json.load(f)
            print(f"\n{depth} index: {idx['total_strategies']} strategies")
            by_type = {}
            for s in idx['strategies']:
                key = s.get('pot_type', '') or s.get('scenario', '')
                by_type[key] = by_type.get(key, 0) + 1
            for t, c in sorted(by_type.items()):
                print(f"  {t}: {c}")


if __name__ == "__main__":
    main()
