"""Detail screen for showing host/service information."""
import datetime
from typing import TYPE_CHECKING, Any

from rich.text import Text
from textual import work
from textual.app import ComposeResult
from textual.containers import Horizontal, ScrollableContainer, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, DataTable, Label, Static, TabbedContent, TabPane

from nagios_tui.models import AlertStateType, AlertType, NotificationType
from nagios_tui.utils import format_datetime, format_relative_time

if TYPE_CHECKING:
    pass


class DetailScreen(ModalScreen[None]):
    """Enhanced Modal screen for displaying detailed host/service information and history."""

    BINDINGS = [
        ("escape", "dismiss", "Close"),
        ("f", "force_check", "Force Check"),
        ("a", "acknowledge", "Acknowledge"),
        ("d", "schedule_downtime", "Downtime"),
        ("u", "remove_ack", "Remove ACK"),
        ("r", "refresh_history", "Refresh History"),
    ]

    def __init__(
        self,
        item: Any,  # Host or Service
        client: Any,  # NagiosClient
        is_service: bool = False,
        name: str | None = None,
    ):
        """Initialize the detail screen."""
        super().__init__(name=name)
        self.item = item
        self.nagios_client = client
        self._is_service = is_service
        self.history_alerts: list[dict[str, Any]] = []
        self.history_notifications: list[dict[str, Any]] = []

    def compose(self) -> ComposeResult:
        """Compose the detail screen layout with tabs."""
        title = self._get_title()

        with Vertical(id="modal-container"):
            yield Label(f"[bold]{title}[/bold]", id="modal-title")

            with TabbedContent():
                with TabPane("Information", id="tab-info"):
                    with ScrollableContainer(id="details-list"):
                        for label, value in self._get_details():
                            with Horizontal(classes="detail-row"):
                                yield Static(f"[cyan]{label}:[/cyan]", classes="detail-label")
                                yield Static(str(value), classes="detail-value")

                    with Horizontal(id="modal-actions-buttons"):
                        yield Button("Force Check (F)", id="btn-force", variant="primary")
                        yield Button("Ack (A)", id="btn-ack", variant="warning")
                        yield Button("Downtime (D)", id="btn-down", variant="default")
                        yield Button("Remove ACK (U)", id="btn-unack", variant="error")

                if not self._is_service:
                    with TabPane("Services", id="tab-services"):
                        yield DataTable(id="host-services-table")

                with TabPane("History", id="tab-history"):
                    yield DataTable(id="history-table")

                with TabPane("Notifications", id="tab-notif"):
                    yield DataTable(id="notif-history-table")

            with Horizontal(id="modal-footer"):
                yield Static(
                    "[b]F[/b]: Force Check | [b]A[/b]: Ack | [b]D[/b]: Down | [b]U[/b]: Un-Ack | [b]R[/b]: Ref History | [b]Esc[/b]: Close",
                    id="action-hint"
                )

    def on_mount(self) -> None:
        """Load history when screen is mounted."""
        self._setup_tables()
        self.run_history_refresh()
        if not self._is_service:
            self._populate_host_services()

    def _setup_tables(self) -> None:
        """Initialize DataTables."""
        # History Table
        hist_table = self.query_one("#history-table", DataTable)
        hist_table.add_columns("TIME", "TYPE", "STATE", "OUTPUT")
        hist_table.zebra_stripes = True

        # Notifications Table
        notif_table = self.query_one("#notif-history-table", DataTable)
        notif_table.add_columns("TIME", "TYPE", "CONTACT", "OUTPUT")
        notif_table.zebra_stripes = True

        # Host Services Table
        if not self._is_service:
            svc_table = self.query_one("#host-services-table", DataTable)
            svc_table.add_columns("SERVICE", "STATUS", "OUTPUT")
            svc_table.zebra_stripes = True

    def _get_title(self) -> str:
        """Get the screen title."""
        if self._is_service:
            return f"SERVICE: {self.item.name} @ {self.item.host_name}"
        return f"HOST: {self.item.name}"

    def _get_details(self) -> list[tuple[str, str]]:
        """Get the detail rows to display."""
        item = self.item
        details = []

        if self._is_service:
            details.extend([
                ("Host", item.host_name),
                ("Service", item.name),
                ("Status", f"{item.state.display_name}{item.badges}"),
            ])
        else:
            details.extend([
                ("Host", item.name),
                ("Status", f"{item.state.display_name}{item.badges}"),
            ])

        details.extend([
            ("Last Check", format_relative_time(item.last_check)),
            ("Next Check", format_relative_time(item.next_check)),
            ("Check Attempts", f"{item.current_attempt}/{item.max_attempts}"),
            ("State Type", item.state_type or "N/A"),
            ("Last State Change", format_relative_time(item.last_state_change)),
            ("Acknowledged", "Yes" if item.is_acknowledged else "No"),
            ("In Downtime", "Yes" if item.in_downtime else "No"),
            ("Notifications", "Enabled" if item.notifications_enabled else "Disabled"),
            ("Active Checks", "Enabled" if item.active_checks_enabled else "Disabled"),
            ("Flapping", "Yes" if item.is_flapping else "No"),
        ])

        if item.performance_data:
            details.append(("Performance Data", item.performance_data))

        details.append(("Output", item.plugin_output or "N/A"))

        return details

    def _populate_host_services(self) -> None:
        """Populate the services table if the item is a Host."""
        if self._is_service:
            return

        table = self.query_one("#host-services-table", DataTable)
        table.clear()

        # Accessing app services
        app_services = getattr(self.app, "services", [])
        for svc in app_services:
            if svc.host_name == self.item.name:
                table.add_row(
                    svc.name,
                    Text(svc.state.display_name, style=svc.state.style),
                    Text(svc.plugin_output, no_wrap=True)
                )

    @work
    async def run_history_refresh(self) -> None:
        """Helper to run async history refresh."""
        await self.refresh_history()

    async def refresh_history(self) -> None:
        """Fetch historical data for the last 7 days."""
        if not self.nagios_client:
            return

        end_ts = int(datetime.datetime.now().timestamp())
        start_ts = end_ts - (7 * 86400) # Last 7 days

        host_name = self.item.host_name if self._is_service else self.item.name
        svc_desc = self.item.name if self._is_service else None

        try:
            self.history_alerts = await self.nagios_client.get_alerts(
                start_ts, end_ts, host_name=host_name, service_description=svc_desc
            )
            self.history_notifications = await self.nagios_client.get_notifications(
                start_ts, end_ts, host_name=host_name, service_description=svc_desc
            )
            self._update_history_tables()
        except Exception as e:
            self.app.notify(f"History load error: {e}", severity="error")

    def _update_history_tables(self) -> None:

        """Update the history tables with fetched data."""
        # Alerts History
        table = self.query_one("#history-table", DataTable)
        table.clear()

        sorted_alerts = sorted(self.history_alerts, key=lambda x: int(x.get("timestamp") or 0), reverse=True)
        for a in sorted_alerts:
            state_val = a.get("state")
            state_type = a.get("state_type", 1)
            obj_type = a.get("object_type", 2)

            alert_st = AlertType.from_api_value(state_val)
            if state_type == 2:
                state_display = "RECOVERY"
                state_style = "bold #9ece6a"
            else:
                state_display = alert_st.get_display_name(obj_type)
                state_style = alert_st.get_style(obj_type)

            st_type_enum = AlertStateType(state_type) if state_type in [0, 1, 2] else None
            type_display = st_type_enum.display_name if st_type_enum else str(state_type)

            table.add_row(
                format_datetime(a.get("timestamp")),
                type_display,
                Text(state_display, style=state_style),
                Text(str(a.get("plugin_output") or a.get("message") or ""), no_wrap=True)
            )

        # Notifications History
        notif_table = self.query_one("#notif-history-table", DataTable)
        notif_table.clear()

        sorted_notif = sorted(self.history_notifications, key=lambda x: int(x.get("timestamp") or 0), reverse=True)
        for n in sorted_notif:
            notif_type = NotificationType.from_api_value(n.get("notification_type"))
            notif_table.add_row(
                format_datetime(n.get("timestamp")),
                Text(notif_type.display_name, style=notif_type.style),
                str(n.get("contact", "-")),
                Text(str(n.get("message", "")), no_wrap=True)
            )

    async def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle action button presses."""
        btn_id = event.button.id
        if btn_id == "btn-force":
            await self.action_force_check()
        elif btn_id == "btn-ack":
            await self.action_acknowledge()
        elif btn_id == "btn-down":
            await self.action_schedule_downtime()
        elif btn_id == "btn-unack":
            await self.action_remove_ack()

    async def action_force_check(self) -> None:
        """Schedule an immediate check."""
        if self._is_service:
            success = await self.nagios_client.schedule_check(
                self.item.host_name, self.item.name
            )
        else:
            success = await self.nagios_client.schedule_check(self.item.name)

        if success:
            self.app.notify("Check scheduled", severity="information")
        else:
            self.app.notify("Failed to schedule check", severity="error")

    async def action_acknowledge(self) -> None:
        """Acknowledge the problem."""
        if self._is_service:
            success = await self.nagios_client.acknowledge_problem(
                self.item.host_name, self.item.name
            )
        else:
            success = await self.nagios_client.acknowledge_problem(self.item.name)

        if success:
            self.app.notify("Problem acknowledged", severity="information")
            self.dismiss()
        else:
            self.app.notify("Failed to acknowledge", severity="error")

    async def action_schedule_downtime(self) -> None:
        """Schedule 1 hour of downtime."""
        if self._is_service:
            success = await self.nagios_client.schedule_downtime(
                self.item.host_name, self.item.name, duration=3600
            )
        else:
            success = await self.nagios_client.schedule_downtime(
                self.item.name, duration=3600
            )

        if success:
            self.app.notify("Downtime scheduled (1h)", severity="information")
            self.dismiss()
        else:
            self.app.notify("Failed to schedule downtime", severity="error")

    async def action_remove_ack(self) -> None:
        """Remove acknowledgement."""
        if self._is_service:
            success = await self.nagios_client.remove_acknowledgement(
                self.item.host_name, self.item.name
            )
        else:
            success = await self.nagios_client.remove_acknowledgement(self.item.name)

        if success:
            self.app.notify("Acknowledgement removed", severity="information")
            self.dismiss()
        else:
            self.app.notify("Failed to remove acknowledgement", severity="error")

    def action_refresh_history(self) -> None:
        """Manually refresh history data."""
        self.run_history_refresh()
