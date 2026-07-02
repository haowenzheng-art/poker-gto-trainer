"""Strategy export and import utilities.

Handles converting between StrategyResult objects and persistent formats (JSON).
"""
import json
import csv
import os
from strategy.format import StrategyResult, HandStrategy


def export_json(result: StrategyResult, filepath: str) -> None:
    """Export strategy to JSON file."""
    os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
    with open(filepath, 'w') as f:
        json.dump(result.to_dict(), f, indent=2)


def import_json(filepath: str) -> StrategyResult:
    """Import strategy from JSON file."""
    with open(filepath) as f:
        return StrategyResult.from_dict(json.load(f))


def export_csv(result: StrategyResult, filepath: str) -> None:
    """Export strategy to CSV for spreadsheet analysis."""
    os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
    with open(filepath, 'w', newline='') as f:
        writer = csv.writer(f)
        # Header
        actions = set()
        for hs in result.strategy.values():
            actions.update(hs.actions.keys())
        actions = sorted(actions)
        header = ["hand"] + actions + ["ev", "is_mixed", "dominant_action"]
        writer.writerow(header)

        for hand, hs in result.strategy.items():
            row = [hand]
            for action in actions:
                row.append(f"{hs.actions.get(action, 0.0):.3f}")
            row.append(f"{hs.ev:.4f}")
            row.append(str(hs.is_mixed))
            row.append(hs.dominant_action())
            writer.writerow(row)


def export_summary(result: StrategyResult, filepath: str) -> None:
    """Export a human-readable summary of the strategy."""
    os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
    lines = []
    meta = result.metadata
    lines.append(f"Strategy: {meta.scenario}")
    lines.append(f"Position: {meta.position}")
    lines.append(f"Depth: {meta.stack_depth}")
    lines.append(f"Players: {meta.num_players}")
    lines.append(f"Solver: {meta.solver}")
    lines.append("")

    # Count actions
    action_counts = {}
    for hs in result.strategy.values():
        dom = hs.dominant_action()
        action_counts[dom] = action_counts.get(dom, 0) + 1

    lines.append("Action distribution:")
    for action, count in sorted(action_counts.items()):
        pct = count / len(result.strategy) * 100 if result.strategy else 0
        lines.append(f"  {action}: {count} ({pct:.1f}%)")

    lines.append("")
    lines.append("Top 20 hands by EV:")
    sorted_hands = sorted(result.strategy.items(), key=lambda x: x[1].ev, reverse=True)
    for hand, hs in sorted_hands[:20]:
        actions_str = ", ".join(f"{a}:{f:.2f}" for a, f in hs.actions.items() if f > 0)
        lines.append(f"  {hand}: ev={hs.ev:.3f} [{actions_str}]")

    with open(filepath, 'w') as f:
        f.write("\n".join(lines))


def batch_export(input_dir: str, output_dir: str, format: str = "json") -> int:
    """Export all strategy files from input_dir to output_dir in the given format.

    Returns count of exported files.
    """
    count = 0
    for root, dirs, files in os.walk(input_dir):
        for fname in files:
            if not fname.endswith('.json'):
                continue
            src = os.path.join(root, fname)
            rel = os.path.relpath(src, input_dir)

            try:
                result = import_json(src)
            except (json.JSONDecodeError, KeyError):
                continue

            if format == "csv":
                dst = os.path.join(output_dir, rel.replace('.json', '.csv'))
                export_csv(result, dst)
            elif format == "summary":
                dst = os.path.join(output_dir, rel.replace('.json', '.txt'))
                export_summary(result, dst)
            else:
                dst = os.path.join(output_dir, rel)
                export_json(result, dst)

            count += 1

    return count
