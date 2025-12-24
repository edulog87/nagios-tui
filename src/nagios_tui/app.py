"""Main application for Nagios TUI."""
import datetime
import re
from typing import Any

from rich.text import Text
from textual import on, work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Container
from textual.widgets import DataTable, Footer, Header, Input, Static

from nagios_tui.client import NagiosAPIError, NagiosClient
from nagios_tui.config import Config
from nagios_tui.models import (
    AlertStateType,
    AlertType,
    Comment,
    Downtime,
    Host,
    HostGroup,
    HostState,
    NotificationType,
    Service,
    ServiceGroup,
    ServiceState,
    Stats,
)
from nagios_tui.screens.detail import DetailScreen
from nagios_tui.screens.help import HelpScreen
from nagios_tui.screens.setup import SetupScreen
from nagios_tui.theme import APP_CSS
from nagios_tui.utils import format_datetime, format_relative_time, setup_logging
from nagios_tui.widgets.stats import create_status_text


class ViewType:
    """View type constants."""
    SERVICES = "services"
    HOSTS = "hosts"
    HOSTGROUPS = "hostgroups"
    SERVICEGROUPS = "servicegroups"
    COMMENTS = "comments"
    DOWNTIMES = "downtimes"
    NOTIFICATIONS = "notifications"
    ALERTS = "alerts"
    HOST_SERVICES = "host_services"  # Services for a selected host


class NagiosTUI(App[None]):
    """Main Nagios TUI Application."""

    TITLE = "Nagios TUI"
    CSS = APP_CSS

    BINDINGS = [
        Binding("q", "quit", "Quit"),
        Binding("question_mark", "show_help", "Help"),
        Binding("r", "refresh", "Refresh"),
        Binding("p", "toggle_auto_refresh", "Pause"),
        Binding("slash", "show_search", "Search"),
        Binding("escape", "clear_search", "Clear", show=False),
        # View switching
        Binding("tab", "next_view", "Next View"),
        Binding("1", "switch_view('services')", "Svc", key_display="1"),
        Binding("2", "switch_view('hosts')", "Host", key_display="2"),
        Binding("3", "switch_view('hostgroups')", "HG", key_display="3"),
        Binding("4", "switch_view('servicegroups')", "SG", key_display="4"),
        Binding("5", "switch_view('comments')", "Comm", key_display="5"),
        Binding("6", "switch_view('downtimes')", "Down", key_display="6"),
        Binding("7", "switch_view('notifications')", "Notif", key_display="7"),
        Binding("8", "switch_view('alerts')", "Alerts", key_display="8"),
        # Filtering
        Binding("f1", "filter_status(2)", "OK/UP", show=False),
        Binding("f2", "filter_status(4)", "WARN", show=False),
        Binding("f3", "filter_status(16)", "CRIT/DOWN", show=False),
        Binding("f4", "filter_status(8)", "UNKN/UNREACH", show=False),
        Binding("f5", "clear_filters", "Clear Filters", show=False),
        # Sorting
        Binding("s", "sort_by('status')", "Sort Status", show=False),
        Binding("n", "sort_by('name')", "Sort Name", show=False),
        Binding("t", "sort_by('time')", "Sort Time", show=False),
        Binding("S", "reverse_sort", "Reverse Sort", show=False),
        # Refresh interval
        Binding("plus", "adjust_refresh(5)", "+Interval", show=False),
        Binding("minus", "adjust_refresh(-5)", "-Interval", show=False),
        # Actions
        Binding("enter", "show_detail", "Details", show=False),
        Binding("backspace", "go_back", "Back", show=False),
        # Date navigation
        Binding("comma", "prev_day", "Prev Day", key_display=","),
        Binding("full_stop", "next_day", "Next Day", key_display="."),
    ]

    def __init__(self, config: Config | None = None):
        """Initialize the application."""
        super().__init__()
        self.config = config
        self.nagios = NagiosClient(config) if config else None

        # View state
        self.current_view = ViewType.SERVICES
        self.view_order = [
            ViewType.SERVICES,
            ViewType.HOSTS,
            ViewType.HOSTGROUPS,
            ViewType.SERVICEGROUPS,
            ViewType.COMMENTS,
            ViewType.DOWNTIMES,
            ViewType.NOTIFICATIONS,
            ViewType.ALERTS,
        ]

        # Data storage
        self.hosts: list[Host] = []
        self.services: list[Service] = []
        self.hostgroups: list[HostGroup] = []
        self.servicegroups: list[ServiceGroup] = []
        self.comments: list[Comment] = []
        self.downtimes: list[Downtime] = []
        self.archive_notifications: list[dict[str, Any]] = []
        self.archive_alerts: list[dict[str, Any]] = []
        self.stats = Stats()

        # Display state
        self.all_rows: list[list[Any]] = []
        self.search_filter = ""
        self.status_filter: int | None = None
        self.sort_mode = "status"
        self.sort_reverse = False

        # Refresh state
        self.do_auto_refresh = config.auto_refresh if config else True
        self.refresh_interval = config.refresh_interval if config else 30
        self.last_refresh: float = 0

        # Selected group/host (for drill-down views)
        self.selected_group: str | None = None
        self.selected_host: str | None = None

        # Date filter (for notifications)
        self.selected_date = datetime.date.today()

    def compose(self) -> ComposeResult:
        """Compose the application layout."""
        yield Header()

        # Stats panel
        with Container(id="info-panel"):
            yield Static(id="stat-hosts", classes="stat-box")
            yield Static(id="stat-services", classes="stat-box")

        # View tabs indicator
        yield Static(id="view-tabs")

        # Search container
        with Container(id="search-container"):
            yield Input(placeholder="Search (regex supported)...", id="search-input")

        # Main content - table for list views, tree for group views
        yield DataTable(id="main-table")

        # Status bar
        yield Static(id="status-bar")

        yield Footer()

    async def on_mount(self) -> None:
        """Handle application mount."""
        # Setup table
        table = self.query_one("#main-table", DataTable)
        table.cursor_type = "row"
        table.zebra_stripes = True
        table.focus()

        # Update view tabs
        self._update_view_tabs()

        # Check if config exists
        if self.config is None:
            self.push_screen(SetupScreen(), self._handle_setup_complete)
        else:
            # Initial data load
            self.refresh_data()
            # Setup auto-refresh timer
            self.set_interval(1.0, self._check_auto_refresh)

    def _handle_setup_complete(self, config: Config | None) -> None:
        """Handle completion of the setup screen."""
        if config:
            self.config = config
            self.nagios = NagiosClient(self.config)
            self.do_auto_refresh = self.config.auto_refresh
            self.refresh_interval = self.config.refresh_interval
            self.refresh_data()
            self.set_interval(1.0, self._check_auto_refresh)
        else:
            self.exit()

    def _check_auto_refresh(self) -> None:
        """Check if auto-refresh should trigger."""
        if self.do_auto_refresh:
            now = datetime.datetime.now().timestamp()
            if now - self.last_refresh >= self.refresh_interval:
                self.refresh_data()

    def _update_view_tabs(self) -> None:
        """Update the view tabs display."""
        tabs = []
        view_names = {
            ViewType.SERVICES: "1.Services",
            ViewType.HOSTS: "2.Hosts",
            ViewType.HOSTGROUPS: "3.HostGroups",
            ViewType.SERVICEGROUPS: "4.ServiceGroups",
            ViewType.COMMENTS: "5.Comm",
            ViewType.DOWNTIMES: "6.Down",
            ViewType.NOTIFICATIONS: "7.Notif",
            ViewType.ALERTS: "8.Alerts",
        }
        for view in self.view_order:
            name = view_names.get(view, view.capitalize())
            if view == self.current_view:
                tabs.append(f"[bold #7aa2f7][{name}][/bold #7aa2f7]")
            else:
                tabs.append(f"[dim]{name}[/dim]")

        tab_line = "  ".join(tabs)
        self.query_one("#view-tabs", Static).update(f"  {tab_line}")

    def _update_stats_display(self) -> None:
        """Update the statistics display boxes."""
        host_stats = self.query_one("#stat-hosts", Static)
        svc_stats = self.query_one("#stat-services", Static)

        host_content = (
            f"[bold]HOSTS[/bold]\n"
            f"[green]UP: {self.stats.hosts_up}[/green] | "
            f"[red]DOWN: {self.stats.hosts_down}[/red] | "
            f"[#ff9e64]UNREACH: {self.stats.hosts_unreachable}[/#ff9e64]"
        )

        svc_content = (
            f"[bold]SERVICES[/bold]\n"
            f"[green]OK: {self.stats.services_ok}[/green] | "
            f"[yellow]WARN: {self.stats.services_warning}[/yellow] | "
            f"[red]CRIT: {self.stats.services_critical}[/red] | "
            f"[#bb9af7]UNKN: {self.stats.services_unknown}[/#bb9af7]"
        )

        host_stats.update(host_content)
        svc_stats.update(svc_content)

    def _format_relative_time(self, timestamp: Any) -> str:
        """Format a timestamp as relative time."""
        return format_relative_time(timestamp)

    def _format_datetime(self, timestamp: Any) -> str:
        """Format a timestamp as a date/time string."""
        return format_datetime(timestamp)

    # === View Switching ===

    def action_next_view(self) -> None:
        """Switch to the next view."""
        current_idx = self.view_order.index(self.current_view)
        next_idx = (current_idx + 1) % len(self.view_order)
        self._switch_to_view(self.view_order[next_idx])

    def action_switch_view(self, view: str) -> None:
        """Switch to a specific view."""
        if view in self.view_order:
            self._switch_to_view(view)

    def _switch_to_view(self, view: str) -> None:
        """Internal method to switch views."""
        old_view = self.current_view
        self.current_view = view
        self.search_filter = ""
        self.status_filter = None
        self.selected_group = None

        # Clear search input
        search_input = self.query_one("#search-input", Input)
        search_input.value = ""

        # Hide search if visible
        search_container = self.query_one("#search-container")
        search_container.remove_class("-visible")

        self._update_view_tabs()

        # If switching to an archive view, trigger data refresh immediately
        if view in [ViewType.NOTIFICATIONS, ViewType.ALERTS] and old_view != view:
            self.refresh_data()
        else:
            self._update_table()

        self.notify(f"Switched to {view.capitalize()} view", timeout=1)

    # === Search ===

    def action_show_search(self) -> None:
        """Show the search input."""
        search_container = self.query_one("#search-container")
        search_container.add_class("-visible")
        self.query_one("#search-input", Input).focus()

    def action_clear_search(self) -> None:
        """Clear search and filters."""
        search_container = self.query_one("#search-container")
        if search_container.has_class("-visible"):
            search_container.remove_class("-visible")
            self.query_one("#search-input", Input).value = ""
        self.search_filter = ""
        self.status_filter = None
        self._update_table()

    @on(Input.Changed, "#search-input")
    def on_search_changed(self, event: Input.Changed) -> None:
        """Handle search input changes."""
        self.search_filter = event.value
        self._update_table()

    # === Filtering ===

    def action_filter_status(self, status: int) -> None:
        """Filter by status code."""
        if self.status_filter == status:
            self.status_filter = None
            self.notify("Filter cleared", timeout=1)
        else:
            self.status_filter = status
            # Dynamic names based on current view
            if self.current_view in [ViewType.SERVICES, ViewType.DOWNTIMES]:
                names = {2: "OK", 4: "WARNING", 16: "CRITICAL", 8: "UNKNOWN"}
            else:
                names = {2: "UP", 4: "DOWN", 8: "UNREACHABLE"}

            self.notify(f"Filter: {names.get(status, 'Status ' + str(status))}", timeout=1)
        self._update_table()

    def action_clear_filters(self) -> None:
        """Clear all filters."""
        self.search_filter = ""
        self.status_filter = None
        self.query_one("#search-input", Input).value = ""
        self.query_one("#search-container").remove_class("-visible")
        self._update_table()
        self.notify("Filters cleared", timeout=1)

    # === Sorting ===

    def action_sort_by(self, mode: str) -> None:
        """Sort by the specified mode."""
        if self.sort_mode == mode:
            self.sort_reverse = not self.sort_reverse
        else:
            self.sort_mode = mode
            self.sort_reverse = False
        self._update_table()
        direction = "desc" if self.sort_reverse else "asc"
        self.notify(f"Sorted by {mode} ({direction})", timeout=1)

    def action_reverse_sort(self) -> None:
        """Reverse the current sort order."""
        self.sort_reverse = not self.sort_reverse
        self._update_table()

    # === Refresh ===

    def action_refresh(self) -> None:
        """Manually refresh data."""
        self.refresh_data()

    def action_toggle_auto_refresh(self) -> None:
        """Toggle auto-refresh."""
        self.do_auto_refresh = not self.do_auto_refresh
        status = "enabled" if self.do_auto_refresh else "paused"
        self.notify(f"Auto-refresh {status}", timeout=2)

    def action_adjust_refresh(self, delta: int) -> None:
        """Adjust the refresh interval."""
        self.refresh_interval = max(5, min(300, self.refresh_interval + delta))
        self.notify(f"Refresh interval: {self.refresh_interval}s", timeout=1)

    # === Help ===

    def action_show_help(self) -> None:
        """Show the help screen."""
        self.push_screen(HelpScreen())

    # === Details and Navigation ===

    def action_show_detail(self) -> None:
        """Show detail screen for selected row."""
        table = self.query_one("#main-table", DataTable)
        if table.cursor_row is None:
            return

        try:
            # Get the row key for the currently selected row
            row_key = table.coordinate_to_cell_key(table.cursor_coordinate).row_key
            row_data = table.get_row(row_key)

            if self.current_view == ViewType.SERVICES:
                self._show_service_detail(row_data)
            elif self.current_view == ViewType.HOSTS:
                self._show_host_detail(row_data)
            elif self.current_view == ViewType.HOST_SERVICES:
                self._show_host_service_detail(row_data)
        except Exception:
            pass

    def action_go_back(self) -> None:
        """Go back from drill-down view."""
        if self.current_view == ViewType.HOST_SERVICES:
            # Return to hosts view
            self.selected_host = None
            self.current_view = ViewType.HOSTS
            self._update_view_tabs()
            self._update_table()
            self.notify("Returned to hosts view", timeout=1)
        elif self.selected_group:
            # Clear group selection (for comments/downtimes)
            self.selected_group = None
            self._update_table()

    def action_prev_day(self) -> None:
        """Show data for the previous day."""
        if self.current_view in [ViewType.COMMENTS, ViewType.NOTIFICATIONS, ViewType.ALERTS]:
            self.selected_date -= datetime.timedelta(days=1)
            self.refresh_data()
            self.notify(f"Date: {self.selected_date}", timeout=1)

    def action_next_day(self) -> None:
        """Show data for the next day."""
        if self.current_view in [ViewType.COMMENTS, ViewType.NOTIFICATIONS, ViewType.ALERTS]:
            self.selected_date += datetime.timedelta(days=1)
            self.refresh_data()
            self.notify(f"Date: {self.selected_date}", timeout=1)

    # === Row Selection ===

    @on(DataTable.RowSelected)
    def on_row_selected(self, event: DataTable.RowSelected) -> None:
        """Handle row selection in the table."""
        row_data = event.data_table.get_row(event.row_key)

        if self.current_view == ViewType.SERVICES:
            self.selected_host = None
            self.selected_group = None
            self._show_service_detail(row_data)
        elif self.current_view == ViewType.HOSTS:
            self.selected_host = None
            self.selected_group = None
            self._show_host_detail(row_data)
        elif self.current_view == ViewType.HOST_SERVICES:
            self._show_host_service_detail(row_data)
        elif self.current_view == ViewType.HOSTGROUPS:
            self._handle_hostgroup_selection(row_data)
        elif self.current_view == ViewType.SERVICEGROUPS:
            self._handle_servicegroup_selection(row_data)
        elif self.current_view == ViewType.COMMENTS:
            self._show_comment_detail(row_data)
        elif self.current_view == ViewType.DOWNTIMES:
            self._show_downtime_detail(row_data)
        elif self.current_view == ViewType.NOTIFICATIONS or self.current_view == ViewType.ALERTS:
            pass # Detail for archive not implemented yet

    def _show_service_detail(self, row_data: list[Any]) -> None:
        """Show service detail screen."""
        host_name = str(row_data[0])
        service_name = str(row_data[1])

        # Find the service
        for service in self.services:
            if service.host_name == host_name and service.name == service_name:
                self.push_screen(DetailScreen(service, self.nagios, is_service=True))
                return

    def _show_host_detail(self, row_data: list[Any]) -> None:
        """Show host detail screen."""
        host_name = str(row_data[0])

        # Find the host
        for host in self.hosts:
            if host.name == host_name:
                self.push_screen(DetailScreen(host, self.nagios, is_service=False))
                return

    def _show_host_service_detail(self, row_data: list[Any]) -> None:
        """Show service detail screen for a service in host drill-down view."""
        service_name = str(row_data[0])

        # Find the service
        for service in self.services:
            if service.host_name == self.selected_host and service.name == service_name:
                self.push_screen(DetailScreen(service, self.nagios, is_service=True))
                return

    def _handle_hostgroup_selection(self, row_data: list[Any]) -> None:
        """Handle hostgroup row selection."""
        if self.selected_group:
            # We're viewing group members, show host detail
            host_name = str(row_data[0])
            for host in self.hosts:
                if host.name == host_name:
                    self.push_screen(DetailScreen(host, self.nagios, is_service=False))
                    return
        else:
            # Select the group and show its members
            group_name = str(row_data[0])
            self.selected_group = group_name
            self._update_table()

    def _handle_servicegroup_selection(self, row_data: list[Any]) -> None:
        """Handle servicegroup row selection."""
        # For now, just drill down if not already in a group
        if not self.selected_group:
            group_name = str(row_data[0])
            self.selected_group = group_name
            self._update_table()
            self.notify(f"Selected {group_name}", timeout=1)

    def _show_comment_detail(self, row_data: list[Any]) -> None:
        """Show detail for a comment."""
        # Find the comment
        host_name = str(row_data[1])
        service_name: str | None = str(row_data[2])
        if service_name == "-":
            service_name = None

        for comment in self.comments:
            if comment.host_name == host_name and comment.service_description == service_name:
                # We can reuse DetailScreen or create a specific one
                # For now, just show a notification
                self.notify(f"Comment: {comment.comment_data}", timeout=5)
                return

    def _show_downtime_detail(self, row_data: list[Any]) -> None:
        """Show detail for a downtime."""
        host_name = str(row_data[1])
        service_name: str | None = str(row_data[2])
        if service_name == "-":
            service_name = None

        for downtime in self.downtimes:
            if downtime.host_name == host_name and downtime.service_description == service_name:
                self.notify(f"Downtime by {downtime.author}: {downtime.comment_data}", timeout=5)
                return

    # === Data Refresh ===

    @work
    async def refresh_data(self) -> None:
        """Refresh all data from Nagios."""
        if not self.nagios:
            return

        self.last_refresh = datetime.datetime.now().timestamp()
        status_bar = self.query_one("#status-bar", Static)
        status_bar.update(" [bold reverse blink] FETCHING DATA... [/bold reverse blink] ")

        try:
            # Fetch all data
            self.hosts, self.services, self.stats = await self.nagios.get_all_data()

            # Fetch comments and downtimes
            try:
                # Fetch comments and downtimes
                self.comments = await self.nagios.get_comments()
            except Exception as e:
                self.notify(f"Comments error: {e}", severity="error")
                self.comments = []

            try:
                self.downtimes = await self.nagios.get_downtimes()
            except Exception:
                self.downtimes = []

            try:
                self.hostgroups = await self.nagios.get_hostgroups()
            except Exception:
                self.hostgroups = []

            try:
                self.servicegroups = await self.nagios.get_servicegroups()
            except Exception:
                self.servicegroups = []

            # Archive data (only if in respective views to avoid heavy requests)
            if self.current_view in [ViewType.NOTIFICATIONS, ViewType.ALERTS]:
                start_ts = int(datetime.datetime.combine(self.selected_date, datetime.time.min).timestamp())
                end_ts = int(datetime.datetime.combine(self.selected_date, datetime.time.max).timestamp())

                if self.current_view == ViewType.NOTIFICATIONS:
                    try:
                        self.archive_notifications = await self.nagios.get_notifications(start_ts, end_ts)
                    except Exception:
                        self.archive_notifications = []
                else:
                    try:
                        self.archive_alerts = await self.nagios.get_alerts(start_ts, end_ts)
                    except Exception:
                        self.archive_alerts = []

            self._update_stats_display()
            self._update_table()

        except NagiosAPIError as e:
            status_bar.update(f"Error: {e}")
            self.notify(str(e), severity="error", timeout=5)
        except Exception as e:
            status_bar.update(f"Error: {e}")
            self.notify(f"Unexpected error: {e}", severity="error", timeout=5)

    def _update_table(self) -> None:
        """Update the main data table based on current view and filters."""
        table = self.query_one("#main-table", DataTable)
        table.clear(columns=True)

        if self.current_view == ViewType.SERVICES:
            self._populate_services_table(table)
        elif self.current_view == ViewType.HOSTS:
            self._populate_hosts_table(table)
        elif self.current_view == ViewType.HOSTGROUPS:
            self._populate_hostgroups_table(table)
        elif self.current_view == ViewType.SERVICEGROUPS:
            self._populate_servicegroups_table(table)
        elif self.current_view == ViewType.COMMENTS:
            self._populate_comments_table(table)
        elif self.current_view == ViewType.DOWNTIMES:
            self._populate_downtimes_table(table)
        elif self.current_view == ViewType.NOTIFICATIONS:
            self._populate_notifications_table(table)
        elif self.current_view == ViewType.ALERTS:
            self._populate_alerts_table(table)
        elif self.current_view == ViewType.HOST_SERVICES:
            self._populate_host_services_table(table)

        self._update_status_bar()

    def _populate_notifications_table(self, table: DataTable[Any]) -> None:
        """Populate the table with archive notifications."""
        table.add_columns("TIME", "HOST", "SERVICE", "TYPE", "CONTACT", "OUTPUT")

        # Sort by timestamp descending (newest first)
        sorted_notifications = sorted(
            self.archive_notifications,
            key=lambda x: int(x.get("timestamp") or 0),
            reverse=True
        )

        rows = []
        for n in sorted_notifications:
            notif_type_raw = n.get("notification_type")

            # Format types using models
            notif_type = NotificationType.from_api_value(notif_type_raw)
            type_display = notif_type.display_name
            type_styled = Text(type_display, style=notif_type.style)

            host_name = str(n.get("host_name") or n.get("name") or "-")
            service_desc = str(n.get("description") or n.get("service_description") or "-")

            rows.append([
                self._format_datetime(n.get("timestamp")),
                host_name,
                service_desc,
                type_styled,
                str(n.get("contact", "-")),
                Text(str(n.get("message", "")), no_wrap=True)
            ])

        for row in rows:
            table.add_row(*row)

    def _populate_alerts_table(self, table: DataTable[Any]) -> None:
        """Populate the table with archive alerts using Nagios historical bitmasks."""
        table.add_columns("TIME", "HOST", "SERVICE", "TYPE", "STATE", "OUTPUT")

        # Sort by timestamp descending (newest first)
        sorted_alerts = sorted(
            self.archive_alerts,
            key=lambda x: int(x.get("timestamp") or 0),
            reverse=True
        )

        rows = []
        for a in sorted_alerts:
            state_val = a.get("state")
            obj_type = a.get("object_type", 2) # 0=Nagios, 1=Host, 2=Service
            state_type = a.get("state_type", 1) # 0=SOFT, 1=HARD, 2=RECOVERY

            # Use AlertType for historical bitmask mapping (8=OK, 16=WARN, 32=CRIT, 64=UNKN)
            alert_st = AlertType.from_api_value(state_val)

            # Formatting state display
            if state_type == 2: # RECOVERY event
                state_display = "RECOVERY"
                state_style = "bold #9ece6a" # Always green for recovery
            else:
                state_display = alert_st.get_display_name(obj_type)
                state_style = alert_st.get_style(obj_type)

            state_styled = Text(state_display, style=state_style)

            host_name = str(a.get("host_name") or a.get("name") or "-")
            service_desc = str(a.get("service_description") or a.get("description") or "-")

            # Alert type display (SOFT/HARD/RECOVERY)
            st_type_enum = AlertStateType(state_type) if state_type in [0, 1, 2] else None
            alert_type_display = st_type_enum.display_name if st_type_enum else str(state_type)

            rows.append([
                self._format_datetime(a.get("timestamp")),
                host_name,
                service_desc,
                alert_type_display,
                state_styled,
                Text(str(a.get("plugin_output") or a.get("message") or ""), no_wrap=True)
            ])

        for row in rows:
            table.add_row(*row)

    def _populate_services_table(self, table: DataTable[Any]) -> None:
        """Populate the table with services."""
        table.add_columns("HOST", "SERVICE", "STATUS", "LAST CHECK", "OUTPUT")

        rows = []
        for svc in self.services:
            # Apply filters
            if self.status_filter is not None and svc.state.value != self.status_filter:
                continue

            if self.search_filter:
                try:
                    pattern = re.compile(self.search_filter, re.IGNORECASE)
                    if not (pattern.search(svc.host_name) or pattern.search(svc.name)):
                        continue
                except re.error:
                    if self.search_filter.lower() not in svc.host_name.lower() and \
                       self.search_filter.lower() not in svc.name.lower():
                        continue

            status_text = create_status_text(svc.state.display_name, svc.badges)
            rows.append([
                svc.host_name,
                svc.name,
                status_text,
                self._format_relative_time(svc.last_check),
                Text(svc.plugin_output, no_wrap=True),
                svc.state.value,  # For sorting
            ])

        # Sort
        rows = self._sort_rows(rows, status_col=5)

        # Add to table (without sort column)
        for row in rows:
            table.add_row(*row[:-1])

    def _populate_hosts_table(self, table: DataTable[Any]) -> None:
        """Populate the table with hosts."""
        table.add_columns("HOST", "STATUS", "LAST CHECK", "OUTPUT")

        rows = []
        for host in self.hosts:
            # Apply filters
            if self.status_filter is not None and host.state.value != self.status_filter:
                continue

            if self.search_filter:
                try:
                    pattern = re.compile(self.search_filter, re.IGNORECASE)
                    if not pattern.search(host.name):
                        continue
                except re.error:
                    if self.search_filter.lower() not in host.name.lower():
                        continue

            status_text = create_status_text(host.state.display_name, host.badges)
            rows.append([
                host.name,
                status_text,
                self._format_relative_time(host.last_check),
                Text(host.plugin_output, no_wrap=True),
                host.state.value,  # For sorting
            ])

        # Sort
        rows = self._sort_rows(rows, status_col=4)

        # Add to table (without sort column)
        for row in rows:
            table.add_row(*row[:-1])

    def _populate_hostgroups_table(self, table: DataTable[Any]) -> None:
        """Populate the table with host groups."""
        if self.selected_group:
            table.add_columns("HOST", "STATUS", "LAST CHECK", "OUTPUT")

            # Find the group
            group = next((g for g in self.hostgroups if g.name == self.selected_group), None)
            if not group:
                table.add_row("Group not found", "", "", "")
                return

            rows = []
            for host_name in group.members:
                # Find host details
                host = next((h for h in self.hosts if h.name == host_name), None)
                if host:
                    status_text = create_status_text(host.state.display_name, host.badges)
                    rows.append([
                        host.name,
                        status_text,
                        self._format_relative_time(host.last_check),
                        Text(host.plugin_output, no_wrap=True),
                        host.state.value
                    ])
                else:
                    rows.append([host_name, "Unknown", "N/A", "Host details not found", 0])

            # Sort by status
            rows = sorted(rows, key=lambda x: (-int(str(x[4])), x[0]))
            for row in rows:
                table.add_row(*row[:-1])
        else:
            table.add_columns("GROUP NAME", "ALIAS", "MEMBERS", "UP", "DOWN", "UNREACH")

            if not self.hostgroups:
                table.add_row("No host groups found", "-", "-", "-", "-", "-")
                return

            for hg in self.hostgroups:
                # Calculate stats for this group
                up = 0
                down = 0
                unreach = 0
                for host_name in hg.members:
                    host = next((h for h in self.hosts if h.name == host_name), None)
                    if host:
                        if host.state == HostState.UP:
                            up += 1
                        elif host.state == HostState.DOWN:
                            down += 1
                        else:
                            unreach += 1

                table.add_row(
                    hg.name,
                    hg.alias,
                    str(len(hg.members)),
                    f"[green]{up}[/green]",
                    f"[red]{down}[/red]",
                    f"[#ff9e64]{unreach}[/#ff9e64]"
                )

    def _populate_servicegroups_table(self, table: DataTable[Any]) -> None:
        """Populate the table with service groups."""
        if self.selected_group:
            table.add_columns("HOST", "SERVICE", "STATUS", "LAST CHECK", "OUTPUT")

            # Find the group
            group = next((g for g in self.servicegroups if g.name == self.selected_group), None)
            if not group:
                table.add_row("Group not found", "", "", "", "")
                return

            rows = []
            for member in group.members:
                # Service group members in objectjson are lists [host, service]
                if isinstance(member, list) and len(member) >= 2:
                    m: Any = member
                    h_name = str(m[0])
                    s_name = str(m[1])
                elif isinstance(member, dict):
                    h_name = str(member.get("host_name", ""))
                    s_name = str(member.get("service_description", ""))
                else:
                    continue


                # Find service details
                svc = next((s for s in self.services if s.host_name == h_name and s.name == s_name), None)
                if svc:
                    status_text = create_status_text(svc.state.display_name, svc.badges)
                    rows.append([
                        svc.host_name,
                        svc.name,
                        status_text,
                        self._format_relative_time(svc.last_check),
                        Text(svc.plugin_output, no_wrap=True),
                        svc.state.value
                    ])
                else:
                    rows.append([h_name or "N/A", s_name or "N/A", "Unknown", "N/A", "Details not found", 0])

            # Sort by status
            rows = sorted(rows, key=lambda x: (-(int(str(x[5]))), x[0], x[1]))
            for row in rows:
                table.add_row(*row[:-1])
        else:
            table.add_columns("GROUP NAME", "ALIAS", "MEMBERS", "OK", "WARN", "CRIT", "UNKN")

            if not self.servicegroups:
                table.add_row("No service groups found", "-", "-", "-", "-", "-", "-")
                return

            for sg in self.servicegroups:
                # Calculate stats for this group
                ok = 0
                warn = 0
                crit = 0
                unkn = 0
                for member in sg.members:
                    if isinstance(member, list) and len(member) >= 2:
                        m_sg: Any = member
                        h_name = str(m_sg[0])
                        s_name = str(m_sg[1])
                    elif isinstance(member, dict):
                        h_name = str(member.get("host_name", ""))
                        s_name = str(member.get("service_description", ""))
                    else:
                        continue


                    svc = next((s for s in self.services if s.host_name == h_name and s.name == s_name), None)
                    if svc:
                        if svc.state == ServiceState.OK:
                            ok += 1
                        elif svc.state == ServiceState.WARNING:
                            warn += 1
                        elif svc.state == ServiceState.CRITICAL:
                            crit += 1
                        else:
                            unkn += 1

                table.add_row(
                    sg.name,
                    sg.alias,
                    str(len(sg.members)),
                    f"[green]{ok}[/green]",
                    f"[yellow]{warn}[/yellow]",
                    f"[red]{crit}[/red]",
                    f"[#bb9af7]{unkn}[/#bb9af7]"
                )

    def _populate_comments_table(self, table: DataTable[Any]) -> None:
        """Populate the table with comments/acknowledgements for the selected date."""
        table.add_columns("TYPE", "HOST", "SERVICE", "AUTHOR", "TIME", "COMMENT")

        rows = []
        for comment in self.comments:
            # Filter by date
            if comment.entry_time:
                comment_date = datetime.date.fromtimestamp(comment.entry_time)
                if comment_date != self.selected_date:
                    continue

            # Apply search filter
            if self.search_filter:
                try:
                    pattern = re.compile(self.search_filter, re.IGNORECASE)
                    if not (pattern.search(comment.host_name) or
                           pattern.search(comment.service_description) or
                           pattern.search(comment.author) or
                           pattern.search(comment.comment_data)):
                        continue
                except re.error:
                    search_lower = self.search_filter.lower()
                    if not (search_lower in comment.host_name.lower() or
                           search_lower in comment.service_description.lower() or
                           search_lower in comment.author.lower() or
                           search_lower in comment.comment_data.lower()):
                        continue

            # Determine type
            entry_type = "Host" if comment.entry_type == 1 else "Service"

            rows.append([
                entry_type,
                comment.host_name,
                comment.service_description or "-",
                comment.author,
                self._format_relative_time(comment.entry_time),
                Text(comment.comment_data, no_wrap=True),
                comment.entry_time or 0,  # For sorting
            ])

        # Sort by time (newest first)
        rows = sorted(rows, key=lambda x: -int(str(x[6])))
        if self.sort_reverse:
            rows = list(reversed(rows))

        for row in rows:
            table.add_row(*row[:-1])

    def _populate_downtimes_table(self, table: DataTable[Any]) -> None:
        """Populate the table with scheduled downtimes."""
        table.add_columns("TYPE", "HOST", "SERVICE", "AUTHOR", "START", "END", "COMMENT")

        rows = []
        for downtime in self.downtimes:
            # Apply search filter
            if self.search_filter:
                try:
                    pattern = re.compile(self.search_filter, re.IGNORECASE)
                    if not (pattern.search(downtime.host_name) or
                           pattern.search(downtime.service_description) or
                           pattern.search(downtime.author) or
                           pattern.search(downtime.comment_data)):
                        continue
                except re.error:
                    search_lower = self.search_filter.lower()
                    if not (search_lower in downtime.host_name.lower() or
                           search_lower in downtime.service_description.lower() or
                           search_lower in downtime.author.lower() or
                           search_lower in downtime.comment_data.lower()):
                        continue

            # Determine type
            entry_type = "Host" if downtime.entry_type == 1 else "Service"

            # Mark if currently in effect
            status_marker = " [IN EFFECT]" if downtime.is_in_effect else ""

            rows.append([
                entry_type,
                downtime.host_name,
                downtime.service_description or "-",
                downtime.author,
                self._format_datetime(downtime.start_time),
                self._format_datetime(downtime.end_time),
                Text(downtime.comment_data + status_marker, no_wrap=True),
                downtime.start_time or 0,  # For sorting
            ])

        # Sort by start time (newest first)
        rows = sorted(rows, key=lambda x: -int(str(x[7])))
        if self.sort_reverse:
            rows = list(reversed(rows))

        for row in rows:
            table.add_row(*row[:-1])

    def _populate_host_services_table(self, table: DataTable[Any]) -> None:
        """Populate the table with services for the selected host."""
        table.add_columns("SERVICE", "STATUS", "LAST CHECK", "OUTPUT")

        rows = []
        for svc in self.services:
            # Filter by selected host
            if svc.host_name != self.selected_host:
                continue

            # Apply status filter
            if self.status_filter is not None and svc.state.value != self.status_filter:
                continue

            # Apply search filter
            if self.search_filter:
                try:
                    pattern = re.compile(self.search_filter, re.IGNORECASE)
                    if not pattern.search(svc.name):
                        continue
                except re.error:
                    if self.search_filter.lower() not in svc.name.lower():
                        continue

            status_text = create_status_text(svc.state.display_name, svc.badges)
            rows.append([
                svc.name,
                status_text,
                self._format_relative_time(svc.last_check),
                Text(svc.plugin_output, no_wrap=True),
                svc.state.value,  # For sorting
            ])

        # Sort
        rows = self._sort_rows(rows, status_col=4)

        # Add to table (without sort column)
        for row in rows:
            table.add_row(*row[:-1])

    def _sort_rows(self, rows: list[list[Any]], status_col: int) -> list[list[Any]]:
        """Sort rows based on current sort mode."""
        if not rows:
            return rows

        if self.sort_mode == "status":
            # Sort by status (problems first)
            rows = sorted(rows, key=lambda x: (-x[status_col], str(x[0])))
        elif self.sort_mode == "name":
            rows = sorted(rows, key=lambda x: str(x[0]).lower())
        elif self.sort_mode == "time":
            # Keep original order (already sorted by API)
            pass

        if self.sort_reverse:
            rows = list(reversed(rows))

        return rows

    def _update_status_bar(self) -> None:
        """Update the status bar."""
        table = self.query_one("#main-table", DataTable)
        row_count = table.row_count

        # Build status parts
        parts = []

        # Auto-refresh indicator
        if self.do_auto_refresh:
            parts.append(f"[green]AUTO[/green] {self.refresh_interval}s")
        else:
            parts.append("[yellow]PAUSED[/yellow]")

        # View name
        if self.current_view == ViewType.HOST_SERVICES and self.selected_host:
            view_name = f"HOST: {self.selected_host} (Backspace to go back)"
        elif self.current_view in [ViewType.COMMENTS, ViewType.NOTIFICATIONS, ViewType.ALERTS]:
            view_name = f"{self.current_view.upper()} [{self.selected_date}] (,, . to change day)"
        elif self.selected_group:
            view_name = f"{self.selected_group} (Backspace to go back)"
        else:
            view_name = self.current_view.upper()
        parts.append(f"VIEW: {view_name}")

        # Row count
        if self.current_view == ViewType.SERVICES:
            total = len(self.services)
        elif self.current_view == ViewType.HOSTS:
            total = len(self.hosts)
        elif self.current_view == ViewType.COMMENTS:
            total = len(self.comments)
        elif self.current_view == ViewType.DOWNTIMES:
            total = len(self.downtimes)
        elif self.current_view == ViewType.HOST_SERVICES:
            total = sum(1 for svc in self.services if svc.host_name == self.selected_host)
        else:
            total = 0

        parts.append(f"COUNT: {row_count}/{total}")

        # Filter info
        if self.status_filter is not None:
            if self.current_view in [ViewType.SERVICES, ViewType.DOWNTIMES, ViewType.HOST_SERVICES]:
                names = {2: "OK", 4: "WARN", 16: "CRIT", 8: "UNKN"}
            else:
                names = {2: "UP", 4: "DOWN", 8: "UNREACH"}
            parts.append(f"FILTER: {names.get(self.status_filter, '?')}")

        if self.search_filter:
            parts.append(f"SEARCH: {self.search_filter[:15]}")

        status_text = " | ".join(parts)
        self.query_one("#status-bar", Static).update(status_text)

    async def on_unmount(self) -> None:
        """Clean up on unmount."""
        if self.nagios:
            await self.nagios.close()


def main() -> None:
    """Main entry point."""
    config = Config.load()
    setup_logging(config)
    app = NagiosTUI(config=config)
    app.run()


if __name__ == "__main__":
    main()
