"""Setup screen for first-run configuration."""
from textual import on
from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.screen import Screen
from textual.widgets import Button, Checkbox, Footer, Header, Input, Label

from nagios_tui.config import Config


class SetupScreen(Screen[Config]):
    """Screen for initial Nagios TUI configuration."""

    def compose(self) -> ComposeResult:
        """Compose the setup screen layout."""
        yield Header()
        with Container(id="setup-container"):
            yield Label("[bold cyan]Nagios TUI - Initial Setup[/bold cyan]", id="setup-title")

            with Vertical(id="setup-form"):
                yield Label("Nagios URL (e.g., http://nagios.example.com/nagios/cgi-bin/):")
                yield Input(placeholder="https://nagios.example.com/nagios/cgi-bin/", id="url-input")

                yield Label("Username:")
                yield Input(placeholder="nagiosadmin", id="user-input")

                yield Label("Password:")
                yield Input(placeholder="password", password=True, id="password-input")

                with Horizontal(id="setup-options"):
                    with Vertical():
                        yield Label("Refresh Interval (seconds):")
                        yield Input(value="30", id="refresh-input")
                    with Vertical():
                        yield Label("SSL Verification:")
                        yield Checkbox("Verify SSL", value=False, id="ssl-checkbox")
                    with Vertical():
                        yield Label("Debug Mode:")
                        yield Checkbox("Enable Debug Logging", value=False, id="debug-checkbox")

                yield Label("", id="setup-error")

                with Horizontal(id="setup-buttons"):
                    yield Button("Save Configuration", variant="primary", id="save-button")
                    yield Button("Quit", variant="error", id="quit-button")

        yield Footer()

    @on(Button.Pressed, "#quit-button")
    def action_quit(self) -> None:
        """Quit the application."""
        self.app.exit()

    @on(Button.Pressed, "#save-button")
    def action_save(self) -> None:
        """Save the configuration and proceed."""
        url = self.query_one("#url-input", Input).value.strip()
        user = self.query_one("#user-input", Input).value.strip()
        password = self.query_one("#password-input", Input).value.strip()
        refresh = self.query_one("#refresh-input", Input).value.strip()
        verify_ssl = self.query_one("#ssl-checkbox", Checkbox).value
        debug = self.query_one("#debug-checkbox", Checkbox).value

        # Basic validation
        if not url:
            self._set_error("URL is required")
            return
        if not url.startswith("http"):
            self._set_error("URL must start with http:// or https://")
            return
        if not user:
            self._set_error("Username is required")
            return
        if not password:
            self._set_error("Password is required")
            return

        try:
            refresh_int = int(refresh)
        except ValueError:
            self._set_error("Refresh interval must be a number")
            return

        config = Config(
            nagios_url=url,
            nagios_user=user,
            nagios_password=password,
            refresh_interval=refresh_int,
            verify_ssl=verify_ssl,
            debug=debug
        )

        if config.save():
            self.notify("Configuration saved successfully!")
            self.dismiss(config)
        else:
            self._set_error("Failed to save configuration file")

    def _set_error(self, message: str) -> None:
        """Set the error message."""
        error_label = self.query_one("#setup-error", Label)
        error_label.update(f"[red]{message}[/red]")
