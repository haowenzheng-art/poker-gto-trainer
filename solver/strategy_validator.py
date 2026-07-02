"""Strategy validator: checks strategy files for correctness.

Ensures probability sums, EV sanity, and dominant hand behavior.
"""
import json
import os
from dataclasses import dataclass, field

from strategy.format import StrategyResult, HandStrategy


# Hands that should NEVER fold in standard open-raise scenarios
NEVER_FOLD_OPEN = {"AA", "KK", "QQ", "JJ", "TT", "AKs", "AKo"}

# Hands that should ALWAYS raise in open-raise scenarios
ALWAYS_RAISE_OPEN = {"AA", "KK", "QQ", "AKs"}

# Hands that should NEVER fold facing a single raise (vs_raise scenario)
NEVER_FOLD_VS_RAISE = {"AA", "KK", "QQ", "JJ", "AKs"}
# AKo folding vs early position raise is sometimes correct in GTO


@dataclass
class ValidationIssue:
    severity: str   # "error", "warning", "info"
    category: str   # "probability", "ev", "dominant", "structure"
    hand: str       # hand name or "" for general
    message: str


@dataclass
class ValidationReport:
    strategy_id: str
    issues: list[ValidationIssue] = field(default_factory=list)
    is_valid: bool = True

    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "error"]

    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "warning"]

    def summary(self) -> str:
        errs = len(self.errors())
        warns = len(self.warnings())
        infos = len(self.issues) - errs - warns
        status = "PASS" if self.is_valid else "FAIL"
        return f"[{status}] {self.strategy_id}: {errs} errors, {warns} warnings, {infos} info"


class StrategyValidator:
    """Validate strategy results for correctness."""

    def validate(self, result: StrategyResult) -> ValidationReport:
        """Run all validations on a strategy result."""
        report = ValidationReport(
            strategy_id=f"{result.metadata.scenario}_{result.metadata.position}_{result.metadata.stack_depth}"
        )

        self._validate_structure(result, report)
        self._validate_probabilities(result, report)
        self._validate_ev(result, report)

        if result.metadata.street != "preflop" and result.metadata.board:
            self._validate_postflop(result, report)
        else:
            self._validate_dominant_hands(result, report)

        report.is_valid = len(report.errors()) == 0
        return report

    def validate_file(self, filepath: str) -> ValidationReport:
        """Validate a strategy JSON file."""
        with open(filepath) as f:
            result = StrategyResult.from_dict(json.load(f))
        return self.validate(result)

    def validate_directory(self, directory: str) -> list[ValidationReport]:
        """Validate all strategy files in a directory."""
        reports = []
        for root, dirs, files in os.walk(directory):
            for fname in sorted(files):
                if fname.endswith('.json'):
                    filepath = os.path.join(root, fname)
                    try:
                        report = self.validate_file(filepath)
                        reports.append(report)
                    except Exception as e:
                        reports.append(ValidationReport(
                            strategy_id=filepath,
                            is_valid=False,
                            issues=[ValidationIssue("error", "structure", "",
                                                      f"Failed to parse: {e}")],
                        ))
        return reports

    def _validate_structure(self, result: StrategyResult, report: ValidationReport):
        """Check basic structural correctness."""
        if not result.strategy:
            report.issues.append(ValidationIssue("error", "structure", "",
                                                   "Strategy is empty"))
            return

        if result.hand_count() < 50:
            report.issues.append(ValidationIssue("warning", "structure", "",
                                                   f"Only {result.hand_count()} hands (expected ~169)"))

        # Check metadata
        if not result.metadata.position:
            report.issues.append(ValidationIssue("warning", "structure", "",
                                                   "Missing position in metadata"))
        if not result.metadata.stack_depth:
            report.issues.append(ValidationIssue("warning", "structure", "",
                                                   "Missing stack_depth in metadata"))

    def _validate_probabilities(self, result: StrategyResult, report: ValidationReport):
        """Check that action probabilities sum to ~1.0."""
        for hand, hs in result.strategy.items():
            total = sum(hs.actions.values())
            if abs(total - 1.0) > 0.05:
                report.issues.append(ValidationIssue(
                    "error", "probability", hand,
                    f"Frequencies sum to {total:.3f} (expected ~1.0)"
                ))
            elif abs(total - 1.0) > 0.01:
                report.issues.append(ValidationIssue(
                    "warning", "probability", hand,
                    f"Frequencies sum to {total:.3f} (slightly off from 1.0)"
                ))

            # Check individual frequencies
            for action, freq in hs.actions.items():
                if freq < -0.01:
                    report.issues.append(ValidationIssue(
                        "error", "probability", hand,
                        f"Negative frequency {freq} for action {action}"
                    ))
                if freq > 1.01:
                    report.issues.append(ValidationIssue(
                        "error", "probability", hand,
                        f"Frequency >1: {freq} for action {action}"
                    ))

    def _validate_ev(self, result: StrategyResult, report: ValidationReport):
        """Check EV values for sanity."""
        evs = [hs.ev for hs in result.strategy.values() if hs.ev != 0]

        if not evs:
            return

        min_ev = min(evs)
        max_ev = max(evs)

        # EV should be between 0 and 1 for equity-based
        if min_ev < -0.5:
            report.issues.append(ValidationIssue(
                "warning", "ev", "",
                f"Suspiciously low EV: {min_ev:.3f}"
            ))
        if max_ev > 1.5:
            report.issues.append(ValidationIssue(
                "warning", "ev", "",
                f"Suspiciously high EV: {max_ev:.3f}"
            ))

    def _validate_dominant_hands(self, result: StrategyResult, report: ValidationReport):
        """Check that premium hands behave correctly."""
        scenario = result.metadata.scenario

        if scenario == "open_raise":
            # Premium hands should never fold
            for hand in NEVER_FOLD_OPEN:
                hs = result.get_hand(hand)
                if hs:
                    fold_freq = hs.actions.get("fold", 0.0)
                    if fold_freq > 0.01:
                        report.issues.append(ValidationIssue(
                            "error", "dominant", hand,
                            f"Fold frequency {fold_freq:.3f} (should be 0 for {hand} in open-raise)"
                        ))

            # Top hands should always raise
            for hand in ALWAYS_RAISE_OPEN:
                hs = result.get_hand(hand)
                if hs:
                    raise_freq = hs.actions.get("raise", 0.0)
                    if raise_freq < 0.95:
                        report.issues.append(ValidationIssue(
                            "warning", "dominant", hand,
                            f"Raise frequency {raise_freq:.3f} (should be ~1.0 for {hand})"
                        ))

        elif scenario == "vs_raise":
            for hand in NEVER_FOLD_VS_RAISE:
                hs = result.get_hand(hand)
                if hs:
                    fold_freq = hs.actions.get("fold", 0.0)
                    if fold_freq > 0.01:
                        report.issues.append(ValidationIssue(
                            "error", "dominant", hand,
                            f"Fold frequency {fold_freq:.3f} (should be 0 for {hand} vs raise)"
                        ))

        elif scenario in ("vs_3bet", "4bet", "squeeze", "cold_4bet"):
            # In higher-action scenarios, premium pairs should never fold
            never_fold_advanced = {"AA", "KK", "QQ"}
            for hand in never_fold_advanced:
                hs = result.get_hand(hand)
                if hs:
                    fold_freq = hs.actions.get("fold", 0.0)
                    if fold_freq > 0.01:
                        report.issues.append(ValidationIssue(
                            "error", "dominant", hand,
                            f"Fold frequency {fold_freq:.3f} (should be 0 for {hand} in {scenario})"
                        ))

        elif scenario in ("bb_defense", "sb_defense"):
            # BB/SB defense: JJ+ and AK should never fold to a single raise
            never_fold_defense = {"AA", "KK", "QQ", "JJ", "AKs"}
            for hand in never_fold_defense:
                hs = result.get_hand(hand)
                if hs:
                    fold_freq = hs.actions.get("fold", 0.0)
                    if fold_freq > 0.01:
                        report.issues.append(ValidationIssue(
                            "error", "dominant", hand,
                            f"Fold frequency {fold_freq:.3f} (should be 0 for {hand} in defense)"
                        ))

    # ================================================================
    # Postflop validation
    # ================================================================

    def _validate_postflop(self, result: StrategyResult, report: ValidationReport):
        """Validate postflop-specific rules."""
        self._validate_board_conflicts(result, report)
        self._validate_combo_counts(result, report)
        self._validate_postflop_actions(result, report)
        self._validate_postflop_premium(result, report)
        self._validate_range_advantage(result, report)
        self._validate_bet_distribution(result, report)
        self._validate_nut_hand_aggression(result, report)

    def _validate_board_conflicts(self, result: StrategyResult,
                                   report: ValidationReport):
        """Hands conflicting with board must be absent."""
        board = result.metadata.board
        if not board:
            return

        from engine.deck import make_card
        board_cards = {make_card(c[0], c[1]) for c in board}

        for hand_name, hs in result.strategy.items():
            from solver.solver_runner import _hand_from_name
            hand = _hand_from_name(hand_name)
            if hand is None:
                continue
            if any(c in board_cards for c in hand):
                report.issues.append(ValidationIssue(
                    "error", "structure", hand,
                    f"Hand {hand_name} conflicts with board {board}"
                ))

    def _validate_combo_counts(self, result: StrategyResult,
                                report: ValidationReport):
        """Combo counts must be > 0 for present hands."""
        for hand_name, hs in result.strategy.items():
            if hs.combo_count < 0:
                report.issues.append(ValidationIssue(
                    "error", "structure", hand_name,
                    f"Negative combo_count: {hs.combo_count}"
                ))

    def _validate_postflop_actions(self, result: StrategyResult,
                                    report: ValidationReport):
        """Postflop strategies should have bet/check style actions."""
        bet_actions = {"check", "bet_33", "bet_50", "bet_75", "bet_100",
                       "call", "raise_50", "raise_100"}
        has_bet_action = False
        for hs in result.strategy.values():
            if any(a in bet_actions for a in hs.actions):
                has_bet_action = True
                break
        if not has_bet_action:
            report.issues.append(ValidationIssue(
                "warning", "structure", "",
                "No postflop-style actions found (check/bet_*/raise_*)"
            ))

    def _validate_postflop_premium(self, result: StrategyResult,
                                    report: ValidationReport):
        """Premium hands should not fold on the flop."""
        board = result.metadata.board
        if not board:
            return

        # AA and KK never fold on any flop
        for hand in ("AA", "KK"):
            hs = result.get_hand(hand)
            if hs:
                fold_freq = hs.actions.get("fold", 0.0)
                if fold_freq > 0.01:
                    report.issues.append(ValidationIssue(
                        "error", "dominant", hand,
                        f"Fold frequency {fold_freq:.3f} (should be 0 for {hand} on flop)"
                    ))

        # QQ doesn't fold on boards without A or K
        board_ranks = {c[0] for c in board}
        if "A" not in board_ranks and "K" not in board_ranks:
            hs = result.get_hand("QQ")
            if hs:
                fold_freq = hs.actions.get("fold", 0.0)
                if fold_freq > 0.05:
                    report.issues.append(ValidationIssue(
                        "error", "dominant", "QQ",
                        f"Fold frequency {fold_freq:.3f} (should be ~0 for QQ on non-A/K board)"
                    ))

    def _validate_range_advantage(self, result: StrategyResult,
                                   report: ValidationReport):
        """Range advantage should be between 0.1 and 0.9."""
        ra = result.metadata.range_advantage
        na = result.metadata.nut_advantage

        if ra != 0.0:
            if ra < 0.1 or ra > 0.9:
                report.issues.append(ValidationIssue(
                    "warning", "ev", "",
                    f"Range advantage {ra:.3f} outside expected range [0.1, 0.9]"
                ))

        if na != 0.0:
            if na < 0.1 or na > 0.9:
                report.issues.append(ValidationIssue(
                    "warning", "ev", "",
                    f"Nut advantage {na:.3f} outside expected range [0.1, 0.9]"
                ))

    def _validate_bet_distribution(self, result: StrategyResult,
                                    report: ValidationReport):
        """Strategy should not be all-check or all-bet across all hands."""
        has_check = False
        has_bet = False
        for hs in result.strategy.values():
            if hs.actions.get("check", 0) > 0.1:
                has_check = True
            if any(v > 0.1 for k, v in hs.actions.items() if k.startswith("bet_")):
                has_bet = True
            if has_check and has_bet:
                break

        if not has_check:
            report.issues.append(ValidationIssue(
                "warning", "structure", "",
                "No hand checks with >10% frequency (suspicious for postflop)"
            ))
        if not has_bet:
            report.issues.append(ValidationIssue(
                "warning", "structure", "",
                "No hand bets with >10% frequency (suspicious for postflop)"
            ))

    def _validate_nut_hand_aggression(self, result: StrategyResult,
                                       report: ValidationReport):
        """Hands with very high equity should have some betting frequency."""
        for hand_name, hs in result.strategy.items():
            if hs.ev > 0.85:
                check_freq = hs.actions.get("check", 0.0)
                bet_freqs = [v for k, v in hs.actions.items()
                             if k.startswith("bet_") or k.startswith("raise_")]
                total_bet = sum(bet_freqs)
                if check_freq > 0.9 and total_bet < 0.05:
                    report.issues.append(ValidationIssue(
                        "warning", "dominant", hand_name,
                        f"EV {hs.ev:.3f} but check freq {check_freq:.3f} "
                        f"(strong hands should sometimes bet)"
                    ))
