"""Game loop: ties together the engine, bots, and UI."""
from models.action import Action, ActionType
from engine.table import Table
from bot.gto_bot import GTOBot
from ui.display import (
    console, display_game, display_actions, display_hand_result,
    display_main_menu, display_settings,
)


class GameSession:
    def __init__(self, num_players: int = 6, stack_bb: int = 100,
                 hero_seat: int = 0, sb: int = 5, bb: int = 10):
        self.num_players = num_players
        self.stack_bb = stack_bb
        self.hero_seat = hero_seat
        self.sb = sb
        self.bb = bb
        self.table = Table(num_players, sb, bb, stack_bb, hero_seat)
        self.bots: dict[int, GTOBot] = {}
        self.hands_played = 0

        # Create bots
        for p in self.table.state.players:
            if not p.is_human:
                self.bots[p.seat] = GTOBot(p)

    def play_hand(self):
        """Play one complete hand."""
        state = self.table.start_hand()

        while not state.is_hand_over:
            display_game(state, self.hero_seat)

            current = state.get_player_at_seat(state.current_seat)
            if not current:
                break

            if current.is_human:
                # Hero's turn
                available = self.table.get_available_actions()
                if not available:
                    break

                display_actions(available, state, current)

                action = self._get_human_action(available)
                if action is None:
                    return  # user quit
                state = self.table.process_action(action)
            else:
                # Bot's turn
                bot = self.bots.get(current.seat)
                if bot:
                    pos_name = self.table.get_position_name(current.seat)
                    available = self.table.get_available_actions()
                    action = bot.decide(state, available, pos_name)
                    state = self.table.process_action(action)
                else:
                    break

        # Show results
        results = self.table.get_showdown_results()
        display_game(state, self.hero_seat, show_bots=True)
        display_hand_result(state, self.table.hero, results)

        self.hands_played += 1

    def _get_human_action(self, available: list[Action]) -> Action | None:
        """Get action from human input."""
        while True:
            try:
                raw = console.input("[bold cyan]  Choose action (number or q to quit): [/bold cyan]")
                if raw.strip().lower() in ('q', 'quit', 'exit'):
                    return None

                idx = int(raw.strip()) - 1
                if 0 <= idx < len(available):
                    return available[idx]

                # Check if user typed a custom amount for bet/raise
                # e.g. "b 50" means bet 50
                parts = raw.strip().split()
                if len(parts) == 2:
                    try:
                        amount = int(parts[1])
                        # Find matching action type
                        for a in available:
                            if a.type in (ActionType.BET, ActionType.RAISE) and a.amount == amount:
                                return a
                        # Allow custom amount
                        for a in available:
                            if a.type == ActionType.BET:
                                return Action(ActionType.BET, amount)
                            if a.type == ActionType.RAISE:
                                return Action(ActionType.RAISE, amount)
                    except ValueError:
                        pass

                console.print("[red]  Invalid choice. Try again.[/red]")
            except (ValueError, IndexError):
                console.print("[red]  Invalid input. Enter a number.[/red]")
            except KeyboardInterrupt:
                return None


def run():
    """Main entry point."""
    num_players = 6
    stack_bb = 100
    hero_seat = 0
    sb = 5
    bb = 10

    while True:
        display_main_menu()
        try:
            choice = console.input("[bold]  Choose: [/bold]").strip()
        except (KeyboardInterrupt, EOFError):
            break

        if choice == '0':
            break
        elif choice == '2':
            # Settings
            while True:
                display_settings(num_players, stack_bb, hero_seat, sb, bb)
                try:
                    setting = console.input("[bold]  Choose: [/bold]").strip()
                except (KeyboardInterrupt, EOFError):
                    break

                if setting == '0':
                    break
                elif setting == '1':
                    try:
                        val = int(console.input("  Number of players (2-9): ").strip())
                        num_players = max(2, min(9, val))
                    except ValueError:
                        pass
                elif setting == '2':
                    try:
                        val = int(console.input("  Stack depth in BB (e.g. 100, 250, 400): ").strip())
                        stack_bb = max(10, min(1000, val))
                    except ValueError:
                        pass
                elif setting == '3':
                    try:
                        val = int(console.input(f"  Your seat (0-{num_players-1}): ").strip())
                        hero_seat = max(0, min(num_players - 1, val))
                    except ValueError:
                        pass
        elif choice == '1':
            # New game
            session = GameSession(num_players, stack_bb, hero_seat, sb, bb)
            while True:
                try:
                    session.play_hand()
                    cont = console.input("\n[bold]  Play another hand? (Y/n): [/bold]").strip().lower()
                    if cont in ('n', 'no', 'q'):
                        break
                except KeyboardInterrupt:
                    break

    console.print("[bold blue]  Thanks for playing![/bold blue]")
