"""Help screen showing all keybindings and usage information."""
from textual.app import ComposeResult
from textual.containers import ScrollableContainer, Vertical
from textual.screen import ModalScreen
from textual.widgets import Label, Static

HELP_TEXT = """[bold cyan]Navigation[/bold cyan]
  [yellow]Tab[/yellow]           Cycle through views (Services → Hosts → Comments → Downtimes)
  [yellow]1[/yellow]             Switch to Services view
  [yellow]2[/yellow]             Switch to Hosts view
  [yellow]3[/yellow]             Switch to Comments view
  [yellow]4[/yellow]             Switch to Downtimes view
  [yellow]↑/↓[/yellow]           Navigate rows in table
  [yellow]Page Up/Down[/yellow]  Navigate quickly through large lists
  [yellow]Home/End[/yellow]      Jump to first/last row
  [yellow]Enter[/yellow]         View details / Drill down into host services
  [yellow]Backspace[/yellow]     Go back from host drill-down view

[bold cyan]Filtering & Search[/bold cyan]
  [yellow]/[/yellow]             Open search bar (supports regex)
  [yellow]Escape[/yellow]        Close search bar / Clear filters
  [yellow]F1[/yellow]            Filter: Show only OK/UP items
  [yellow]F2[/yellow]            Filter: Show only WARNING/DOWN items
  [yellow]F3[/yellow]            Filter: Show only CRITICAL items
  [yellow]F4[/yellow]            Filter: Show only UNKNOWN/UNREACHABLE items
  [yellow]F5[/yellow]            Clear all filters

[bold cyan]Sorting[/bold cyan]
  [yellow]s[/yellow]             Sort by status (problems first)
  [yellow]n[/yellow]             Sort by name alphabetically
  [yellow]t[/yellow]             Sort by last check time
  [yellow]Shift+S[/yellow]       Reverse sort order

[bold cyan]Actions (in detail view)[/bold cyan]
  [yellow]f[/yellow]             Force immediate check
  [yellow]a[/yellow]             Acknowledge problem
  [yellow]d[/yellow]             Schedule downtime (1 hour)
  [yellow]D[/yellow]             Schedule downtime (custom duration)
  [yellow]u[/yellow]             Remove acknowledgement

[bold cyan]Auto-refresh[/bold cyan]
  [yellow]r[/yellow]             Manual refresh
  [yellow]p[/yellow]             Pause/Resume auto-refresh
  [yellow]+/-[/yellow]           Increase/Decrease refresh interval (5s steps)

[bold cyan]Host Drill-Down[/bold cyan]
  In Hosts view:
    [yellow]Enter[/yellow]       Drill down to show all services for selected host
  In Host Services view:
    [yellow]Enter[/yellow]       View service details
    [yellow]Backspace[/yellow]   Return to hosts view

[bold cyan]Notifications View[/bold cyan]
  [yellow]Left Arrow[/yellow]  Previous day
  [yellow]Right Arrow[/yellow] Next day
  [yellow]Enter[/yellow]       View notification details

[bold cyan]General[/bold cyan]
  [yellow]?[/yellow]             Show this help
  [yellow]q[/yellow]             Quit application
  [yellow]Ctrl+C[/yellow]        Force quit
"""


class HelpScreen(ModalScreen[None]):
    """Modal screen showing help and keybindings."""

    BINDINGS = [
        ("escape", "dismiss", "Close"),
        ("q", "dismiss", "Close"),
        ("question_mark", "dismiss", "Close"),
    ]

    def compose(self) -> ComposeResult:
        """Compose the help screen layout."""
        with Vertical(id="help-container"):
            yield Label("[bold magenta]Nagios TUI - Help & Keybindings[/bold magenta]", id="help-title")
            with ScrollableContainer(id="help-content"):
                yield Static(HELP_TEXT)
            yield Static("[dim]Press Escape, Q, or ? to close[/dim]", id="help-footer")

    def on_click(self) -> None:
        """Dismiss on click anywhere."""
        self.dismiss()
