"""Report Generator: generate session summaries and reports.

Provides session summary, win/loss tracking, key performance metrics,
and export to Markdown, HTML, and PDF formats.
"""
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from database.models import get_connection, query_hands, query_decisions_for_hand
from analytics.ev_analyzer import EVAnalyzer
from analytics.leak_detector import LeakDetector
from analytics.stats_calculator import StatsCalculator


class ReportGenerator:
    """Generate various types of reports from hand history data."""

    def __init__(self, db_path: str | None = None):
        self.db_path = db_path
        self.conn = get_connection(db_path)

        # Initialize analyzers
        self.stats_calc = StatsCalculator(db_path)
        self.ev_analyzer = EVAnalyzer(db_path)
        self.leak_detector = LeakDetector(db_path)

    def generate_session_summary(
        self,
        player_seat: int = 0,
        num_hands: int = 100,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict:
        """Generate a summary of hands in the session.

        Args:
            player_seat: Player seat to analyze
            num_hands: Number of hands to include
            start_date: ISO format date string for report start
            end_date: ISO format date string for report end

        Returns:
            Dict with total_hands, total_profit, win_rate, etc.
        """
        # Query hands with date filtering
        query = "SELECT * FROM hand_record"
        params = []

        if start_date and end_date:
            query += " WHERE timestamp BETWEEN ? AND ?"
            params.extend([start_date, end_date])
        elif start_date:
            query += " WHERE timestamp >= ?"
            params.append(start_date)
        elif end_date:
            query += " WHERE timestamp <= ?"
            params.append(end_date)

        query += " ORDER BY timestamp DESC LIMIT ?"
        params.append(num_hands)

        hands = [dict(r) for r in self.conn.execute(query, params).fetchall()]

        if not hands:
            return {
                "total_hands": 0,
                "total_profit": 0,
                "total_pot_won": 0,
                "total_pot_lost": 0,
                "win_rate": 0,
                "win_hands": 0,
                "loss_hands": 0,
                "tie_hands": 0,
                "avg_pot_size": 0,
                "max_win": 0,
                "max_loss": 0,
                "start_time": None,
                "end_time": None,
                "duration_minutes": 0,
            }

        total_profit = sum(h["hero_stack_change"] for h in hands)
        total_pot_won = sum(h["pot_size"] for h in hands if h["hero_stack_change"] > 0)
        total_pot_lost = sum(h["pot_size"] for h in hands if h["hero_stack_change"] < 0)

        win_hands = sum(1 for h in hands if h["hero_stack_change"] > 0)
        loss_hands = sum(1 for h in hands if h["hero_stack_change"] < 0)
        tie_hands = sum(1 for h in hands if h["hero_stack_change"] == 0)

        avg_pot = sum(h["pot_size"] for h in hands) / len(hands) if hands else 0
        max_win = max((h["hero_stack_change"] for h in hands), default=0)
        max_loss = min((h["hero_stack_change"] for h in hands), default=0)

        win_rate = (win_hands / len(hands) * 100) if hands else 0

        start_time = min((h["timestamp"] for h in hands), default=None)
        end_time = max((h["timestamp"] for h in hands), default=None)

        # Calculate duration
        duration = 0
        if start_time and end_time:
            start = datetime.fromisoformat(start_time)
            end = datetime.fromisoformat(end_time)
            duration = (end - start).total_seconds() / 60

        return {
            "total_hands": len(hands),
            "total_profit": total_profit,
            "total_pot_won": total_pot_won,
            "total_pot_lost": total_pot_lost,
            "win_rate": win_rate,
            "win_hands": win_hands,
            "loss_hands": loss_hands,
            "tie_hands": tie_hands,
            "avg_pot_size": avg_pot,
            "max_win": max_win,
            "max_loss": max_loss,
            "start_time": start_time,
            "end_time": end_time,
            "duration_minutes": round(duration, 1),
        }

    def generate_comprehensive_report(
        self,
        player_seat: int = 0,
        num_hands: int = 100,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict:
        """Generate a comprehensive report with all analysis.

        Args:
            player_seat: Player seat to analyze
            num_hands: Number of hands to include
            start_date: ISO format date string for report start
            end_date: ISO format date string for report end

        Returns:
            Complete report data including summary, stats, leaks, and EV analysis.
        """
        # Session summary
        summary = self.generate_session_summary(player_seat, num_hands, start_date, end_date)

        # Calculate statistics
        stats = self.stats_calc.calculate_all_stats(player_seat, num_hands)

        # Detect leaks
        leaks = self.leak_detector.detect_all(player_seat)

        # Analyze EV
        ev_analysis = self.ev_analyzer.analyze_session_ev(num_hands=num_hands)

        # Get EV leaks summary
        ev_leaks = self.ev_analyzer.get_ev_leaks_summary(player_seat)

        # Generate recommendations
        recommendations = self._generate_recommendations(leaks, ev_analysis)

        report = {
            "metadata": {
                "generated_at": datetime.now().isoformat(),
                "player_seat": player_seat,
                "num_hands": num_hands,
                "date_range": {
                    "start": start_date,
                    "end": end_date,
                },
            },
            "summary": summary,
            "statistics": stats,
            "leaks": leaks,
            "ev_analysis": ev_analysis,
            "ev_leaks": ev_leaks,
            "recommendations": recommendations,
        }

        return report

    def _generate_recommendations(self, leaks: dict, ev_analysis: dict) -> list[dict]:
        """Generate actionable recommendations based on analysis."""
        recommendations = []

        # Position-based recommendations
        for leak in leaks.get("position_leaks", []):
            if leak["type"] == "position_vpip":
                if leak["direction"] == "too loose":
                    recommendations.append({
                        "category": "position",
                        "priority": "high" if leak["actual"] > leak["target"] + 15 else "medium",
                        "issue": f"Playing too loose in {leak['position']}",
                        "suggestion": f"Tighten up opening range in {leak['position']}. Target: {leak['target']}%",
                    })
                else:
                    recommendations.append({
                        "category": "position",
                        "priority": "medium",
                        "issue": f"Playing too tight in {leak['position']}",
                        "suggestion": f"Consider opening wider in {leak['position']}. Target: {leak['target']}%",
                    })

        # Hand strength recommendations
        for leak in leaks.get("hand_strength_leaks", []):
            if leak["type"] == "folding_premium":
                recommendations.append({
                    "category": "hand_strength",
                    "priority": "critical",
                    "issue": "Folding premium hands",
                    "suggestion": "Never fold premium hands (AA, KK, QQ, AK) preflop without extreme circumstances.",
                })
            elif leak["type"] == "overplaying_weak":
                recommendations.append({
                    "category": "hand_strength",
                    "priority": "high",
                    "issue": "Overplaying weak hands",
                    "suggestion": "Be more selective with weak hands. Focus on postflop play and pot control.",
                })

        # Action frequency recommendations
        for leak in leaks.get("action_frequency_leaks", []):
            if leak["type"] == "fold_heavy":
                recommendations.append({
                    "category": "action_frequency",
                    "priority": "high",
                    "issue": "Folding too often",
                    "suggestion": "Look for spots to defend and value-call. Folding >65% indicates passiveness.",
                })
            elif leak["type"] == "call_heavy":
                recommendations.append({
                    "category": "action_frequency",
                    "priority": "medium",
                    "issue": "Calling too often",
                    "suggestion": "Replace marginal calls with folds or raises. Calling stations are exploitable.",
                })
            elif leak["type"] == "low_af":
                recommendations.append({
                    "category": "action_frequency",
                    "priority": "medium",
                    "issue": "Low aggression factor",
                    "suggestion": "Increase raise frequency in value spots. Target AF > 1.0.",
                })

        # EV-based recommendations
        total_ev_lost = ev_analysis.get("ev_lost", 0)
        if total_ev_lost < -20:
            recommendations.append({
                "category": "ev",
                "priority": "high",
                "issue": f"Significant EV loss ({total_ev_lost:.1f} BB/100)",
                "suggestion": "Review worst decisions and compare with GTO strategy. Focus on high-impact spots.",
            })

        # Sort by priority
        priority_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        recommendations.sort(key=lambda r: priority_order.get(r["priority"], 99))

        return recommendations

    def generate_position_report(
        self,
        player_seat: int = 0,
        num_hands: int = 100,
    ) -> dict:
        """Generate statistics by position.

        Args:
            player_seat: Player seat to analyze
            num_hands: Number of hands to include

        Returns:
            Dict with position names as keys and stats as values.
        """
        return self.stats_calc.calculate_position_stats(player_seat, num_hands)

    def generate_stake_report(self, stack_depth: str | None = None) -> dict:
        """Generate report for specific stack depth.

        Args:
            stack_depth: Filter by stack depth (e.g., "100bb", "250bb")
                       If None, includes all.

        Returns:
            Dict with statistics for the specified stack depth.
        """
        hands = query_hands(self.conn, limit=10000)

        if stack_depth:
            hands = [h for h in hands if h["stack_depth"] == stack_depth]

        if not hands:
            return {
                "stack_depth": stack_depth or "all",
                "total_hands": 0,
                "total_profit": 0,
                "win_rate": 0,
                "avg_profit_per_hand": 0,
            }

        total_profit = sum(h["hero_stack_change"] for h in hands)
        win_rate = (sum(1 for h in hands if h["hero_stack_change"] > 0) / len(hands) * 100) if hands else 0
        avg_profit = total_profit / len(hands) if hands else 0

        return {
            "stack_depth": stack_depth or "all",
            "total_hands": len(hands),
            "total_profit": total_profit,
            "win_rate": win_rate,
            "avg_profit_per_hand": avg_profit,
        }

    def generate_leak_analysis(self) -> dict:
        """Analyze common leaks in play.

        Returns:
            Dict with leak detection results.
        """
        from analytics.leak_detector import LeakDetector

        detector = LeakDetector(self.conn)
        leaks = detector.detect_all()

        return {
            "position_leaks": leaks.get("position_leaks", []),
            "hand_strength_leaks": leaks.get("hand_strength_leaks", []),
            "action_frequency_leaks": leaks.get("action_frequency_leaks", []),
            "ev_leaks": leaks.get("ev_leaks", []),
            "summary": leaks.get("summary", ""),
        }

    def export_to_markdown(
        self,
        report: dict | None = None,
        output_path: str | Path | None = None,
        player_seat: int = 0,
        num_hands: int = 100,
    ) -> Path | str:
        """Export report to Markdown format.

        Args:
            report: Report data from generate_comprehensive_report()
            output_path: Path for the output file. If None, returns the markdown string.
            player_seat: Player seat (used only if report is None)
            num_hands: Number of hands (used only if report is None)

        Returns:
            Path to the generated file or markdown string.
        """
        if report is None:
            report = self.generate_comprehensive_report(player_seat, num_hands)

        md_lines = []

        # Title and metadata
        md_lines.append("# Poker GTO Training Report\n")
        md_lines.append(f"**Generated:** {report['metadata']['generated_at']}\n")
        md_lines.append(f"**Hands Analyzed:** {report['metadata']['num_hands']}\n")
        md_lines.append(f"**Date Range:** {report['metadata']['date_range']['start'] or 'All'} to {report['metadata']['date_range']['end'] or 'All'}\n")
        md_lines.append("---\n")

        # Session Summary
        summary = report["summary"]
        md_lines.append("## Session Summary\n")
        md_lines.append(f"- **Hands Played:** {summary['total_hands']}\n")
        md_lines.append(f"- **Duration:** {summary['duration_minutes']} minutes\n")
        md_lines.append(f"- **Total Profit:** {summary['total_profit']} BB\n")
        md_lines.append(f"- **Win Rate:** {summary['win_rate']}%\n")
        md_lines.append(f"- **Average Pot:** {summary['avg_pot_size']:.2f} BB\n")
        md_lines.append("\n")

        # Statistics
        md_lines.append("## Key Statistics\n")
        stats = report["statistics"]

        # VPIP/PFR
        vpip_pfr = stats.get("vpip_pfr", {})
        md_lines.append("### VPIP / PFR\n")
        md_lines.append(f"- **VPIP:** {vpip_pfr.get('vpip', 0)}% (Sample: {vpip_pfr.get('sample', 0)} hands)\n")
        md_lines.append(f"- **PFR:** {vpip_pfr.get('pfr', 0)}%\n")
        md_lines.append("\n")

        # Aggression Factor
        af = stats.get("af", {})
        md_lines.append("### Aggression Factor\n")
        md_lines.append(f"- **AF:** {af.get('af', 0)} (Bets: {af.get('bets', 0)}, Raises: {af.get('raises', 0)}, Calls: {af.get('calls', 0)})\n")
        md_lines.append("\n")

        # Win Rate
        win_rate = stats.get("win_rate", {})
        md_lines.append("### Win Rate\n")
        md_lines.append(f"- **BB/100:** {win_rate.get('win_rate_bb_per_100', 0)}\n")
        md_lines.append(f"- **Total Profit:** {win_rate.get('total_profit', 0)} BB\n")
        md_lines.append("\n")

        # Position Stats
        pos_stats = stats.get("position_stats", {})
        if pos_stats:
            md_lines.append("### Position Statistics\n")
            md_lines.append("| Position | Hands | VPIP | PFR | Profit/Hand |\n")
            md_lines.append("|----------|-------|------|-----|-------------|\n")
            for pos, data in sorted(pos_stats.items()):
                md_lines.append(f"| {pos} | {data['hands']} | {data['vpip']}% | {data['pfr']}% | {data['profit_per_hand']} |\n")
            md_lines.append("\n")

        # Leaks
        md_lines.append("## Leak Analysis\n")
        md_lines.append(f"**Summary:** {report['leaks'].get('summary', 'No leaks detected')}\n")
        md_lines.append("\n")

        if report["leaks"].get("position_leaks"):
            md_lines.append("### Position Leaks\n")
            for leak in report["leaks"]["position_leaks"]:
                md_lines.append(f"- {leak['message']}\n")
            md_lines.append("\n")

        if report["leaks"].get("hand_strength_leaks"):
            md_lines.append("### Hand Strength Leaks\n")
            for leak in report["leaks"]["hand_strength_leaks"]:
                md_lines.append(f"- {leak['message']}\n")
            md_lines.append("\n")

        if report["leaks"].get("action_frequency_leaks"):
            md_lines.append("### Action Frequency Leaks\n")
            for leak in report["leaks"]["action_frequency_leaks"]:
                md_lines.append(f"- {leak['message']}\n")
            md_lines.append("\n")

        # EV Analysis
        ev_analysis = report.get("ev_analysis", {})
        md_lines.append("## EV Analysis\n")
        md_lines.append(f"- **Total Actual EV:** {ev_analysis.get('total_ev', 0)} BB\n")
        md_lines.append(f"- **Total GTO EV:** {ev_analysis.get('total_gto_ev', 0)} BB\n")
        md_lines.append(f"- **EV Loss:** {ev_analysis.get('ev_lost', 0)} BB\n")
        md_lines.append(f"- **Decisions Analyzed:** {ev_analysis.get('num_decisions', 0)}\n")
        md_lines.append("\n")

        if ev_analysis.get("worst_decisions"):
            md_lines.append("### Worst Decisions\n")
            md_lines.append("| Hand | Position | Street | Action | EV Loss |\n")
            md_lines.append("|------|----------|--------|--------|---------|\n")
            for dec in ev_analysis["worst_decisions"][:10]:
                md_lines.append(f"| {dec.get('hand', 'N/A')} | {dec.get('position', 'N/A')} | {dec.get('street', 'N/A')} | {dec.get('action', 'N/A')} | {dec.get('ev_loss', 0)} |\n")
            md_lines.append("\n")

        # EV by Position
        if ev_analysis.get("ev_by_position"):
            md_lines.append("### EV Loss by Position\n")
            md_lines.append("| Position | Avg EV Loss |\n")
            md_lines.append("|----------|-------------|\n")
            for pos, loss in sorted(ev_analysis["ev_by_position"].items()):
                md_lines.append(f"| {pos} | {loss} |\n")
            md_lines.append("\n")

        # Recommendations
        md_lines.append("## Recommendations\n")
        for rec in report.get("recommendations", []):
            priority_emoji = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢"}
            emoji = priority_emoji.get(rec.get("priority"), "⚪")
            md_lines.append(f"{emoji} **{rec.get('priority', 'unknown').upper()}** - {rec.get('issue', 'N/A')}\n")
            md_lines.append(f"   → {rec.get('suggestion', 'N/A')}\n")
            md_lines.append("\n")

        report_text = "\n".join(md_lines)

        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(report_text, encoding="utf-8")
            return output_path
        else:
            return report_text

    def export_to_html(
        self,
        report: dict | None = None,
        output_path: str | Path | None = None,
        player_seat: int = 0,
        num_hands: int = 100,
    ) -> Path | str:
        """Export report to HTML format.

        Args:
            report: Report data from generate_comprehensive_report()
            output_path: Path for the output file. If None, returns the HTML string.
            player_seat: Player seat (used only if report is None)
            num_hands: Number of hands (used only if report is None)

        Returns:
            Path to the generated file or HTML string.
        """
        if report is None:
            report = self.generate_comprehensive_report(player_seat, num_hands)

        html_content = self._generate_html_content(report)

        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(html_content, encoding="utf-8")
            return output_path
        else:
            return html_content

    def _generate_html_content(self, report: dict) -> str:
        """Generate HTML content for the report."""
        summary = report.get("summary", {})
        stats = report.get("statistics", {})
        ev_analysis = report.get("ev_analysis", {})

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Poker GTO Training Report</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            line-height: 1.6;
            max-width: 900px;
            margin: 0 auto;
            padding: 20px;
            color: #333;
            background: #f5f5f5;
        }}
        .container {{
            background: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        h1 {{ color: #2c3e50; border-bottom: 3px solid #3498db; padding-bottom: 10px; }}
        h2 {{ color: #34495e; margin-top: 30px; border-left: 4px solid #3498db; padding-left: 10px; }}
        h3 {{ color: #7f8c8d; }}
        .metadata {{ background: #ecf0f1; padding: 15px; border-radius: 5px; margin: 20px 0; }}
        .stat-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; margin: 20px 0; }}
        .stat-card {{ background: #f8f9fa; padding: 15px; border-radius: 5px; border-left: 4px solid #3498db; }}
        .stat-value {{ font-size: 1.5em; font-weight: bold; color: #2c3e50; }}
        .stat-label {{ color: #7f8c8d; font-size: 0.9em; }}
        table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
        th, td {{ padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }}
        th {{ background: #34495e; color: white; }}
        tr:hover {{ background: #f5f5f5; }}
        .leak {{ background: #fff3cd; padding: 10px; margin: 5px 0; border-left: 4px solid #ffc107; border-radius: 3px; }}
        .recommendation {{ margin: 15px 0; padding: 15px; border-radius: 5px; }}
        .priority-critical {{ background: #f8d7da; border-left: 4px solid #dc3545; }}
        .priority-high {{ background: #fff3cd; border-left: 4px solid #ffc107; }}
        .priority-medium {{ background: #d1ecf1; border-left: 4px solid #17a2b8; }}
        .priority-low {{ background: #d4edda; border-left: 4px solid #28a745; }}
        .positive {{ color: #28a745; font-weight: bold; }}
        .negative {{ color: #dc3545; font-weight: bold; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🃏 Poker GTO Training Report</h1>

        <div class="metadata">
            <strong>Generated:</strong> {report['metadata'].get('generated_at', 'N/A')}<br>
            <strong>Hands Analyzed:</strong> {report['metadata'].get('num_hands', 0)}<br>
            <strong>Date Range:</strong> {report['metadata']['date_range'].get('start') or 'N/A'} to {report['metadata']['date_range'].get('end') or 'N/A'}
        </div>

        <h2>Session Summary</h2>
        <div class="stat-grid">
            <div class="stat-card">
                <div class="stat-value">{summary.get('total_hands', 0)}</div>
                <div class="stat-label">Hands Played</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{summary.get('duration_minutes', 0)} min</div>
                <div class="stat-label">Duration</div>
            </div>
            <div class="stat-card">
                <div class="stat-value {'positive' if summary.get('total_profit', 0) >= 0 else 'negative'}">{summary.get('total_profit', 0)} BB</div>
                <div class="stat-label">Total Profit</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{summary.get('win_rate', 0)}%</div>
                <div class="stat-label">Win Rate</div>
            </div>
        </div>

        <h2>Key Statistics</h2>
        <h3>VPIP / PFR</h3>
        <div class="stat-grid">
            <div class="stat-card">
                <div class="stat-value">{stats.get('vpip_pfr', {}).get('vpip', 0)}%</div>
                <div class="stat-label">VPIP (Sample: {stats.get('vpip_pfr', {}).get('sample', 0)})</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{stats.get('vpip_pfr', {}).get('pfr', 0)}%</div>
                <div class="stat-label">PFR</div>
            </div>
        </div>

        <h3>Aggression Factor</h3>
        <div class="stat-card">
            <div class="stat-value">{stats.get('af', {}).get('af', 0)}</div>
            <div class="stat-label">AF (Bets: {stats.get('af', {}).get('bets', 0)}, Raises: {stats.get('af', {}).get('raises', 0)}, Calls: {stats.get('af', {}).get('calls', 0)})</div>
        </div>

        <h3>Win Rate</h3>
        <div class="stat-card">
            <div class="stat-value {'positive' if stats.get('win_rate', {}).get('win_rate_bb_per_100', 0) >= 0 else 'negative'}">{stats.get('win_rate', {}).get('win_rate_bb_per_100', 0)} BB/100</div>
            <div class="stat-label">Total Profit: {stats.get('win_rate', {}).get('total_profit', 0)} BB</div>
        </div>
"""

        # Position stats table
        pos_stats = stats.get("position_stats", {})
        if pos_stats:
            html += """
        <h3>Position Statistics</h3>
        <table>
            <tr><th>Position</th><th>Hands</th><th>VPIP</th><th>PFR</th><th>Profit/Hand</th></tr>
"""
            for pos, data in sorted(pos_stats.items()):
                profit_class = "positive" if data["profit_per_hand"] >= 0 else "negative"
                html += f'            <tr><td>{pos}</td><td>{data["hands"]}</td><td>{data["vpip"]}%</td><td>{data["pfr"]}%</td><td class="{profit_class}">{data["profit_per_hand"]}</td></tr>\n'
            html += "        </table>\n"

        # Leaks section
        html += f"""
        <h2>Leak Analysis</h2>
        <div class="stat-card">
            <div class="stat-value">{report['leaks'].get('summary', 'No leaks detected')}</div>
        </div>
"""

        if report["leaks"].get("position_leaks"):
            html += "        <h3>Position Leaks</h3>\n"
            for leak in report["leaks"]["position_leaks"]:
                html += f'        <div class="leak">{leak["message"]}</div>\n'

        if report["leaks"].get("hand_strength_leaks"):
            html += "        <h3>Hand Strength Leaks</h3>\n"
            for leak in report["leaks"]["hand_strength_leaks"]:
                html += f'        <div class="leak">{leak["message"]}</div>\n'

        if report["leaks"].get("action_frequency_leaks"):
            html += "        <h3>Action Frequency Leaks</h3>\n"
            for leak in report["leaks"]["action_frequency_leaks"]:
                html += f'        <div class="leak">{leak["message"]}</div>\n'

        # EV Analysis
        ev_loss_class = "positive" if ev_analysis.get("ev_lost", 0) >= 0 else "negative"

        html += f"""
        <h2>EV Analysis</h2>
        <div class="stat-grid">
            <div class="stat-card">
                <div class="stat-value">{ev_analysis.get('total_ev', 0)} BB</div>
                <div class="stat-label">Total Actual EV</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{ev_analysis.get('total_gto_ev', 0)} BB</div>
                <div class="stat-label">Total GTO EV</div>
            </div>
            <div class="stat-card">
                <div class="stat-value {ev_loss_class}">{ev_analysis.get('ev_lost', 0)} BB</div>
                <div class="stat-label">EV Loss</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{ev_analysis.get('num_decisions', 0)}</div>
                <div class="stat-label">Decisions Analyzed</div>
            </div>
        </div>
"""

        if ev_analysis.get("worst_decisions"):
            html += """
        <h3>Worst Decisions</h3>
        <table>
            <tr><th>Hand</th><th>Position</th><th>Street</th><th>Action</th><th>EV Loss</th></tr>
"""
            for dec in ev_analysis["worst_decisions"][:10]:
                html += f'            <tr><td>{dec.get("hand", "N/A")}</td><td>{dec.get("position", "N/A")}</td><td>{dec.get("street", "N/A")}</td><td>{dec.get("action", "N/A")}</td><td class="negative">{dec.get("ev_loss", 0)}</td></tr>\n'
            html += "        </table>\n"

        # EV by position
        if ev_analysis.get("ev_by_position"):
            html += """
        <h3>EV Loss by Position</h3>
        <table>
            <tr><th>Position</th><th>Avg EV Loss</th></tr>
"""
            for pos, loss in sorted(ev_analysis["ev_by_position"].items()):
                loss_class = "positive" if loss >= 0 else "negative"
                html += f'            <tr><td>{pos}</td><td class="{loss_class}">{loss}</td></tr>\n'
            html += "        </table>\n"

        # Recommendations
        html += """
        <h2>Recommendations</h2>
"""
        for rec in report.get("recommendations", []):
            html += f"""
        <div class="recommendation priority-{rec.get('priority', 'medium')}">
            <strong>{rec.get('priority', 'unknown').upper()}</strong> - {rec.get('issue', 'N/A')}<br>
            <em>{rec.get('suggestion', 'N/A')}</em>
        </div>
"""

        html += """
    </div>
</body>
</html>
"""
        return html

    def export_to_pdf(
        self,
        report: dict | None = None,
        output_path: str | Path | None = None,
        player_seat: int = 0,
        num_hands: int = 100,
    ) -> Path:
        """Export report to PDF format.

        Requires weasyprint or similar library. Falls back to HTML if PDF library not available.

        Args:
            report: Report data from generate_comprehensive_report()
            output_path: Path for the output file
            player_seat: Player seat (used only if report is None)
            num_hands: Number of hands (used only if report is None)

        Returns:
            Path to the generated file (or HTML fallback).
        """
        if report is None:
            report = self.generate_comprehensive_report(player_seat, num_hands)

        if output_path is None:
            output_path = Path.cwd() / f"poker_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        else:
            output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            from weasyprint import HTML

            html_content = self._generate_html_content(report)
            HTML(string=html_content).write_pdf(output_path)
            return output_path
        except ImportError:
            # Fallback: generate HTML and inform user
            html_path = output_path.with_suffix(".html")
            self.export_to_html(report, html_path)
            print(f"PDF export requires 'weasyprint'. Generated HTML instead: {html_path}")
            return html_path

    def export_to_text(self, output_path: str | None = None) -> str:
        """Export a full report to text format.

        Args:
            output_path: Path to save the report. If None, returns the text.

        Returns:
            The report text if output_path is None, otherwise None.
        """
        summary = self.generate_session_summary()
        positions = self.generate_position_report()
        leak_analysis = self.generate_leak_analysis()

        lines = [
            "=" * 70,
            "Poker GTO Trainer - Session Report",
            "=" * 70,
            "",
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "-" * 70,
            "SESSION SUMMARY",
            "-" * 70,
            f"Total Hands: {summary['total_hands']}",
            f"Total Profit: ${summary['total_profit']:+d}",
            f"Win Rate: {summary['win_rate']:.1f}%",
            f"Avg Pot Size: ${summary['avg_pot_size']:.2f}",
            f"Max Win: ${summary['max_win']:+d}",
            f"Max Loss: ${summary['max_loss']:+d}",
            f"Wins: {summary['win_hands']} | Losses: {summary['loss_hands']} | Ties: {summary['tie_hands']}",
            "",
            "-" * 70,
            "POSITION STATISTICS",
            "-" * 70,
        ]

        for pos, stats in sorted(positions.items(), key=lambda x: x[1].get("profit", 0), reverse=True):
            if stats.get("hands", 0) > 0:
                lines.append(
                    f"{pos:8s}: {stats['hands']:3d} hands, "
                    f"${stats.get('profit', 0):+6d}, "
                    f"Win Rate: {stats.get('win_rate', 0):5.1f}%"
                )

        lines.extend([
            "",
            "-" * 70,
            "LEAK ANALYSIS",
            "-" * 70,
        ])

        for leak_name, leak_data in leak_analysis.items():
            if leak_data:
                if isinstance(leak_data, str):
                    lines.append(f"\n{leak_data}")
                elif isinstance(leak_data, list) and leak_data:
                    lines.append(f"\n{leak_name.replace('_', ' ').title()}:")
                    for item in leak_data:
                        msg = item.get("message", str(item))
                        lines.append(f"  - {msg}")

        report_text = "\n".join(lines)

        if output_path:
            output_path = Path(output_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(report_text, encoding="utf-8")
            return None
        else:
            return report_text

    def export_to_json(self, output_path: str) -> dict:
        """Export report data to JSON format.

        Args:
            output_path: Path to save the JSON file.

        Returns:
            The report data dict.
        """
        report_data = {
            "generated_at": datetime.now().isoformat(),
            "summary": self.generate_session_summary(),
            "positions": self.generate_position_report(),
            "stack_depths": {
                depth: self.generate_stake_report(depth)
                for depth in ["100bb", "250bb", "400bb", "20bb"]
            },
            "leaks": self.generate_leak_analysis(),
        }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)

        return report_data

    def close(self):
        """Close all database connections."""
        if self.stats_calc:
            self.stats_calc.close()
        if self.ev_analyzer:
            self.ev_analyzer.close()
        if self.leak_detector:
            self.leak_detector.close()
        if self.conn:
            self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


# Convenience function for quick report generation
def generate_quick_report(
    db_path: str | None = None,
    output_format: str = "markdown",
    output_dir: str | None = None,
    player_seat: int = 0,
    num_hands: int = 100,
) -> Path | str:
    """Generate a quick report and save it to a file.

    Args:
        db_path: Path to database
        output_format: One of "markdown", "html", "pdf", "text"
        output_dir: Directory to save report. Default: current directory
        player_seat: Player seat to analyze
        num_hands: Number of hands to analyze

    Returns:
        Path to the generated report file or content string.
    """
    with ReportGenerator(db_path) as gen:
        report = gen.generate_comprehensive_report(player_seat, num_hands)

        if output_dir is None:
            output_dir = Path.cwd()
        else:
            output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        extension = {"markdown": ".md", "html": ".html", "pdf": ".pdf", "text": ".txt"}.get(output_format, ".md")
        filename = f"poker_report_{timestamp}{extension}"
        output_path = output_dir / filename

        if output_format == "markdown":
            return gen.export_to_markdown(report, output_path)
        elif output_format == "html":
            return gen.export_to_html(report, output_path)
        elif output_format == "pdf":
            return gen.export_to_pdf(report, output_path)
        elif output_format == "text":
            return gen.export_to_text(str(output_path))
        else:
            raise ValueError(f"Unknown format: {output_format}")