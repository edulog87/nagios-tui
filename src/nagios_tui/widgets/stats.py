"""Custom widgets for Nagios TUI."""
from typing import Any

from rich.text import Text
from textual.widgets import Static


class StatsBox(Static):
    """A widget for displaying statistics."""

    def __init__(
        self,
        title: str = "",
        *args: Any,
        **kwargs: Any,
    ) -> None:
        """Initialize the stats box."""
        super().__init__(*args, **kwargs)
        self.title = title
        self._stats: list[tuple[str, int, str]] = []  # (label, value, color)

    def set_stats(self, stats: list[tuple[str, int, str]]) -> None:
        """Set the statistics to display.

        Args:
            stats: List of (label, value, color) tuples
        """
        self._stats = stats
        self._refresh_display()

    def _refresh_display(self) -> None:
        """Refresh the display content."""
        parts = []
        for label, value, color in self._stats:
            parts.append(f"[{color}]{label}: {value}[/{color}]")

        content = f"[bold]{self.title}[/bold]\n" + " | ".join(parts)
        self.update(content)


class StatusBadge(Static):
    """A widget for displaying a status badge."""

    STATUS_STYLES = {
        "ok": "bold #9ece6a",
        "up": "bold #9ece6a",
        "warning": "bold #e0af68",
        "warn": "bold #e0af68",
        "critical": "bold #f7768e",
        "crit": "bold #f7768e",
        "down": "bold #f7768e",
        "unknown": "bold #bb9af7",
        "unkn": "bold #bb9af7",
        "unreachable": "bold #ff9e64",
        "unreach": "bold #ff9e64",
        "pending": "bold #565f89",
    }

    def __init__(
        self,
        status: str = "",
        badges: str = "",
        *args: Any,
        **kwargs: Any,
    ) -> None:
        """Initialize the status badge."""
        super().__init__(*args, **kwargs)
        self.status = status
        self.badges = badges

    def set_status(self, status: str, badges: str = "") -> None:
        """Set the status and badges."""
        self.status = status
        self.badges = badges
        self._refresh_display()

    def _refresh_display(self) -> None:
        """Refresh the display."""
        style = self.STATUS_STYLES.get(self.status.lower(), "white")
        text = Text(f"{self.status}{self.badges}", style=style)
        self.update(text)


def create_status_text(status: str, badges: str = "") -> Text:
    """Create a Rich Text object with appropriate styling for a status.

    Args:
        status: The status string (OK, WARN, CRIT, etc.)
        badges: Optional badges string (ACK, DT, etc.)

    Returns:
        A styled Rich Text object
    """
    styles = {
        "OK": "bold #9ece6a",
        "UP": "bold #9ece6a",
        "WARN": "bold #e0af68",
        "WARNING": "bold #e0af68",
        "CRIT": "bold #f7768e",
        "CRITICAL": "bold #f7768e",
        "DOWN": "bold #f7768e",
        "UNKN": "bold #bb9af7",
        "UNKNOWN": "bold #bb9af7",
        "UNREACH": "bold #ff9e64",
        "UNREACHABLE": "bold #ff9e64",
        "PENDING": "bold #565f89",
    }
    style = styles.get(status.upper(), "white")
    return Text(f"{status}{badges}", style=style)
