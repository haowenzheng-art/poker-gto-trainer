"""Rich-based display for the poker game."""
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import box
from treys import Card

from models.game_state import GameState
from models.player import Player
from engine.deck import card_pretty


console = Console()


SUIT_COLORS = {
    '♠': "blue",
    '♥': "red",
    '♦': "red",
    '♣': "blue",
}


def _card_text(card: int) -> Text:
    """Create a rich Text object for a card."""
    s = card_pretty(card)
    rank = s[0]
    suit = s[1]
    color = SUIT_COLORS.get(suit, "white")
    return Text(f"{rank}{suit}", style=color)


def _hand_text(hand: tuple[int, int] | None, show: bool = False) -> Text:
    """Create display text for a hand."""
    if not hand:
        return Text("  -  ", style="dim")
    if not show:
        return Text("[ ?? ]", style="dim yellow")
    c1 = _card_text(hand[0])
    c2 = _card_text(hand[1])
    return Text.assemble("[ ", c1, " ", c2, " ]")


def _community_text(cards: list[int]) -> Text:
    """Create display text for community cards."""
    if not cards:
        return Text("  (no community cards yet)", style="dim")
    parts = []
    for i, c in enumerate(cards):
        parts.append(_card_text(c))
        if i < len(cards) - 1:
            parts.append(Text("  "))
    return Text.assemble(*parts)


def display_game(state: GameState, hero_seat: int, show_bots: bool = False):
    """Display the full game state."""
    console.clear()

    # Round info
    round_names = {
        "preflop": "Pre-Flop",
        "flop": "Flop",
        "turn": "Turn",
        "river": "River",
        "showdown": "Showdown",
    }
    round_name = round_names.get(state.round, state.round)

    # Community cards
    community = _community_text(state.community_cards)

    # Header
    header = Text.assemble(
        Text(f"  {round_name}  ", style="bold white on blue"),
        Text(f"   Pot: ", style="white"),
        Text(f"{state.pot}", style="bold yellow"),
        Text(f"   Bet: ", style="white"),
        Text(f"{state.current_bet}", style="bold cyan"),
    )

    console.print(Panel(header, style="blue"))
    console.print()

    # Community cards panel
    if state.community_cards:
        console.print(Panel(community, title="Board", border_style="green", padding=(0, 2)))
        console.print()

    # Players table
    table = Table(show_header=True, box=box.SIMPLE, header_style="bold", pad_edge=False)
    table.add_column("Pos", width=6, style="cyan")
    table.add_column("Player", width=15)
    table.add_column("Stack", width=8, justify="right", style="yellow")
    table.add_column("Hand", width=14)
    table.add_column("Bet", width=6, justify="right", style="green")
    table.add_column("Status", width=8)

    # Sort by seat
    sorted_players = sorted(state.players, key=lambda p: p.seat)

    for p in sorted_players:
        # Position name (simplified)
        pos = _pos_label(p.seat, state.dealer_seat, len(state.players), state)

        # Player name
        name_text = p.name
        if p.seat == hero_seat:
            name_text = f"[bold green]{p.name}[/bold green]"

        # Current action indicator
        if p.seat == state.current_seat and not state.is_hand_over:
            name_text = f">>> {name_text}"

        # Hand display
        show_hand = (p.seat == hero_seat) or (show_bots) or (state.round == "showdown" and p.is_active)
        hand_display = _hand_text(p.hand, show=show_hand)

        # Status
        if p.is_all_in:
            status = "[bold red]ALL-IN[/bold red]"
        elif not p.is_active:
            status = "[dim]Fold[/dim]"
        elif p.seat == state.dealer_seat:
            status = "D"
        else:
            status = ""

        # Bet
        bet_str = str(p.current_bet) if p.current_bet > 0 else ""

        table.add_row(
            pos,
            name_text,
            str(p.stack),
            hand_display,
            bet_str,
            status,
        )

    console.print(table)
    console.print()

    # Last actions
    active = [p for p in state.players if p.last_action]
    if active:
        actions = " | ".join(f"{p.name}: {p.last_action}" for p in active if p.last_action)
        console.print(Text(f"  Actions: {actions}", style="dim"))


def display_actions(available: list, state: GameState, hero: Player):
    """Display available actions for the hero."""
    console.print()
    console.print(Text("  Your turn:", style="bold green"))

    to_call = hero.to_call_amount(state.current_bet)

    for i, action in enumerate(available, 1):
        if action.type.value == "fold":
            label = f"[{i}] Fold"
        elif action.type.value == "check":
            label = f"[{i}] Check"
        elif action.type.value == "call":
            label = f"[{i}] Call {action.amount}"
        elif action.type.value == "bet":
            label = f"[{i}] Bet {action.amount}"
        elif action.type.value == "raise":
            label = f"[{i}] Raise to {action.amount}"
        elif action.type.value == "all_in":
            label = f"[{i}] All-In {action.amount}"
        else:
            label = f"[{i}] {action.type.value} {action.amount}"

        console.print(Text(f"    {label}", style="white"))

    console.print()


def display_showdown(state: GameState, results: dict, hero_seat: int):
    """Display showdown results."""
    console.print()
    console.print(Panel("  SHOWDOWN  ", style="bold yellow"))

    if 'distributions' in results:
        for dist in results['distributions']:
            winner_names = []
            for seat in dist['winners']:
                p = state.get_player_at_seat(seat)
                if p:
                    winner_names.append(p.name)
            hand_name = dist.get('hand', 'Last standing')
            names = ", ".join(winner_names)
            console.print(
                Text(f"  {names} wins {dist['amount']} with {hand_name}", style="bold yellow")
            )

    # Show all hands
    console.print()
    for p in sorted(state.players, key=lambda x: x.seat):
        if p.is_active and p.hand:
            hand = _hand_text(p.hand, show=True)
            name = f"{p.name}: "
            console.print(Text("  ") + Text(name) + hand)

    console.print()


def display_hand_result(state: GameState, hero: Player, results: dict | None):
    """Display the result of a completed hand."""
    console.print()
    if results:
        display_showdown(state, results, hero.seat)

    # Show hero's stack change
    console.print(Text(f"  Your stack: {hero.stack}", style="bold cyan"))
    console.print()


def _pos_label(seat: int, dealer_seat: int, num_players: int, state: GameState) -> str:
    """Get position label for display."""
    if seat == dealer_seat:
        return "BTN"
    if num_players == 2:
        return "BB" if seat != dealer_seat else "BTN/SB"
    if seat == state.sb_seat:
        return "SB"
    if seat == state.bb_seat:
        return "BB"

    # Simple distance-based labeling
    dist = (seat - dealer_seat) % num_players
    if dist <= 2:
        return f"EP{dist}" if dist > 0 else "BTN"
    elif dist >= num_players - 2:
        return "SB" if dist == num_players - 1 else "BB"
    elif dist >= num_players - 3:
        return "CO"
    else:
        return f"MP{dist}"


def display_main_menu():
    """Display the main menu."""
    console.clear()
    console.print(Panel(
        Text("  Texas Hold'em GTO Trainer  ", style="bold white"),
        border_style="bright_blue",
    ))
    console.print()
    console.print("  [1] New Game")
    console.print("  [2] Settings")
    console.print("  [0] Quit")
    console.print()


def display_settings(num_players: int, stack_bb: int, hero_seat: int, sb: int, bb: int):
    """Display settings menu."""
    console.clear()
    console.print(Panel(
        Text("  Settings  ", style="bold yellow"),
        border_style="yellow",
    ))
    console.print()
    console.print(f"  [1] Players: {num_players}")
    console.print(f"  [2] Stack depth: {stack_bb}bb ({stack_bb * bb} chips)")
    console.print(f"  [3] Your seat: {hero_seat}")
    console.print(f"  [4] Blinds: {sb}/{bb}")
    console.print(f"  [0] Back")
    console.print()
