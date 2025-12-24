"""Data models for Nagios entities."""
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any


class HostState(IntEnum):
    """Host state enumeration."""
    UP = 2
    DOWN = 4
    UNREACHABLE = 8

    @property
    def display_name(self) -> str:
        return {2: "UP", 4: "DOWN", 8: "UNREACH"}.get(self.value, "UNKN")

    @property
    def style(self) -> str:
        return {2: "bold #9ece6a", 4: "bold #f7768e", 8: "bold #e0af68"}.get(self.value, "white")


class ServiceState(IntEnum):
    """Service state enumeration."""
    OK = 2
    WARNING = 4
    CRITICAL = 16
    UNKNOWN = 8

    @property
    def display_name(self) -> str:
        return {2: "OK", 4: "WARN", 16: "CRIT", 8: "UNKN"}.get(self.value, "UNKN")

    @property
    def style(self) -> str:
        return {2: "bold #9ece6a", 4: "bold #e0af68", 16: "bold #f7768e", 8: "bold #bb9af7"}.get(self.value, "white")


class ObjectType(IntEnum):
    """Nagios object type constants."""
    HOST = 1
    SERVICE = 2

    @property
    def display_name(self) -> str:
        return {1: "Host", 2: "Service"}.get(self.value, "Other")


class NotificationType(IntEnum):
    """Nagios notification type constants."""
    RECOVERED = 1
    CRITICAL = 128
    WARNING = 64
    UNKNOWN = 32
    OK = 512
    # Alert list uses different bitmask or states
    # For notificationlist from archivejson.cgi:
    # 1=RECOVERY, 2=CRITICAL, 4=WARNING, 8=UNKNOWN (Host/Service states)
    # But user example shows 128 for CRITICAL, 512 for OK, 1 for PING OK (Host RECOVERY?)
    # Based on common Nagios bitmasks:
    # Service: 128=CRITICAL, 64=WARNING, 32=UNKNOWN, 512=RECOVERY/OK
    # Host: 1=UP/RECOVERY, 4=DOWN, 8=UNREACHABLE
    SERVICE_RECOVERY = 512
    SERVICE_CRITICAL = 128
    SERVICE_WARNING = 64
    SERVICE_UNKNOWN = 32
    HOST_UP = 1
    HOST_DOWN = 4
    HOST_UNREACHABLE = 8

    @property
    def display_name(self) -> str:
        return {
            512: "RECOVERY (OK)",
            128: "CRITICAL",
            64: "WARNING",
            32: "UNKNOWN",
            1: "UP (OK)",
            4: "DOWN",
            8: "UNREACHABLE"
        }.get(self.value, f"Type {self.value}")

    @property
    def style(self) -> str:
        return {
            512: "bold #9ece6a",
            128: "bold #f7768e",
            64: "bold #e0af68",
            32: "bold #bb9af7",
            1: "bold #9ece6a",
            4: "bold #f7768e",
            8: "bold #ff9e64"
        }.get(self.value, "white")

    @classmethod
    def from_api_value(cls, value: Any) -> "NotificationType":
        """Convert any API state/type value to NotificationType safely."""
        if value is None:
            return cls.SERVICE_UNKNOWN

        try:
            val = int(value)
            # Try to return existing value
            return cls(val)
        except (ValueError, TypeError):
            # Try common indices to bitmasks
            try:
                val = int(value)
                # Map standard indices if bitmasks are expected
                # 0=OK, 1=WARN, 2=CRIT, 3=UNKN
                mapping = {0: 512, 1: 64, 2: 128, 3: 32}
                if val in mapping:
                    return cls(mapping[val])
            except (ValueError, TypeError):
                pass
            return cls.SERVICE_UNKNOWN


class NagiosObjectType(IntEnum):
    """Nagios object type constants for alertlist."""
    NAGIOS = 0
    HOST = 1
    SERVICE = 2

    @property
    def display_name(self) -> str:
        return {0: "Nagios", 1: "Host", 2: "Service"}.get(self.value, "Other")


class AlertStateType(IntEnum):
    """Nagios alert state type (transition) for alertlist."""
    SOFT = 0
    HARD = 1
    RECOVERY = 2

    @property
    def display_name(self) -> str:
        return {0: "SOFT", 1: "HARD", 2: "RECOVERY"}.get(self.value, "TYPE " + str(self.value))


class AlertType(IntEnum):
    """Nagios alert state bitmask for archivejson alertlist."""
    OK = 8
    WARNING = 16
    CRITICAL = 32
    UNKNOWN = 64

    @classmethod
    def from_api_value(cls, value: Any) -> "AlertType":
        """Convert archivejson alertlist state bitmask to AlertType."""
        try:
            val = int(value)
            # Stricter mapping for archivejson alertlist bitmasks as per user specs
            if val == 8:
                return cls.OK
            if val == 16:
                return cls.WARNING
            if val == 32:
                return cls.CRITICAL
            if val == 64:
                return cls.UNKNOWN

            # Fallback for standard indices if encountered
            if val == 0:
                return cls.OK
            if val == 1:
                return cls.WARNING
            if val == 2:
                return cls.CRITICAL
            if val == 3:
                return cls.UNKNOWN

            return cls.OK
        except (ValueError, TypeError):
            return cls.OK

    def get_display_name(self, object_type: int) -> str:
        """Get display name based on object type."""
        if object_type == 1:  # Host
            return {8: "UP", 16: "DOWN", 32: "UNREACHABLE", 64: "UNKNOWN"}.get(self.value, "UP")
        # Service or Nagios
        return {8: "OK", 16: "WARNING", 32: "CRITICAL", 64: "UNKNOWN"}.get(self.value, "OK")

    def get_style(self, object_type: int) -> str:
        """Get style based on object type and severity."""
        if object_type == 1:  # Host
            return {8: "bold #9ece6a", 16: "bold #f7768e", 32: "bold #ff9e64", 64: "bold #bb9af7"}.get(self.value, "white")
        # Service
        return {8: "bold #9ece6a", 16: "bold #e0af68", 32: "bold #f7768e", 64: "bold #bb9af7"}.get(self.value, "white")


@dataclass
class Host:

    """Represents a Nagios host."""
    name: str
    state: HostState
    plugin_output: str = ""
    last_check: int | None = None
    next_check: int | None = None
    current_attempt: int = 0
    max_attempts: int = 0
    state_type: str = ""
    last_state_change: int | None = None
    last_time_up: int | None = None
    problem_has_been_acknowledged: bool = False
    scheduled_downtime_depth: int = 0
    notifications_enabled: bool = True
    active_checks_enabled: bool = True
    is_flapping: bool = False
    performance_data: str = ""
    raw_data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_api(cls, name: str, data: dict[str, Any]) -> "Host":
        """Create a Host instance from API response data."""
        return cls(
            name=name,
            state=HostState(data.get("status", 2)),
            plugin_output=str(data.get("plugin_output", "")),
            last_check=data.get("last_check"),
            next_check=data.get("next_check"),
            current_attempt=data.get("current_attempt", 0),
            max_attempts=data.get("max_attempts", 0),
            state_type=str(data.get("state_type", "")),
            last_state_change=data.get("last_state_change"),
            last_time_up=data.get("last_time_up"),
            problem_has_been_acknowledged=bool(data.get("problem_has_been_acknowledged")),
            scheduled_downtime_depth=data.get("scheduled_downtime_depth", 0),
            notifications_enabled=bool(data.get("notifications_enabled", True)),
            active_checks_enabled=bool(data.get("active_checks_enabled", True)),
            is_flapping=bool(data.get("is_flapping")),
            performance_data=str(data.get("performance_data", "")),
            raw_data=data
        )

    @property
    def is_acknowledged(self) -> bool:
        return self.problem_has_been_acknowledged

    @property
    def in_downtime(self) -> bool:
        return self.scheduled_downtime_depth > 0

    @property
    def badges(self) -> str:
        badges = ""
        if self.is_acknowledged:
            badges += " [dim]ACK[/dim]"
        if self.in_downtime:
            badges += " [dim]DT[/dim]"
        return badges


@dataclass
class Service:
    """Represents a Nagios service."""
    host_name: str
    name: str
    state: ServiceState
    plugin_output: str = ""
    last_check: int | None = None
    next_check: int | None = None
    current_attempt: int = 0
    max_attempts: int = 0
    state_type: str = ""
    last_state_change: int | None = None
    last_time_ok: int | None = None
    problem_has_been_acknowledged: bool = False
    scheduled_downtime_depth: int = 0
    notifications_enabled: bool = True
    active_checks_enabled: bool = True
    is_flapping: bool = False
    performance_data: str = ""
    raw_data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_api(cls, host_name: str, name: str, data: dict[str, Any]) -> "Service":
        """Create a Service instance from API response data."""
        return cls(
            host_name=host_name,
            name=name,
            state=ServiceState(data.get("status", 2)),
            plugin_output=str(data.get("plugin_output", "")),
            last_check=data.get("last_check"),
            next_check=data.get("next_check"),
            current_attempt=data.get("current_attempt", 0),
            max_attempts=data.get("max_attempts", 0),
            state_type=str(data.get("state_type", "")),
            last_state_change=data.get("last_state_change"),
            last_time_ok=data.get("last_time_ok"),
            problem_has_been_acknowledged=bool(data.get("problem_has_been_acknowledged")),
            scheduled_downtime_depth=data.get("scheduled_downtime_depth", 0),
            notifications_enabled=bool(data.get("notifications_enabled", True)),
            active_checks_enabled=bool(data.get("active_checks_enabled", True)),
            is_flapping=bool(data.get("is_flapping")),
            performance_data=str(data.get("performance_data", "")),
            raw_data=data
        )

    @property
    def key(self) -> str:
        return f"{self.host_name}::{self.name}"

    @property
    def is_acknowledged(self) -> bool:
        return self.problem_has_been_acknowledged

    @property
    def in_downtime(self) -> bool:
        return self.scheduled_downtime_depth > 0

    @property
    def badges(self) -> str:
        badges = ""
        if self.is_acknowledged:
            badges += " [dim]ACK[/dim]"
        if self.in_downtime:
            badges += " [dim]DT[/dim]"
        return badges


@dataclass
class HostGroup:
    """Represents a Nagios hostgroup."""
    name: str
    alias: str = ""
    members: list[str] = field(default_factory=list)
    raw_data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_api(cls, name: str, data: dict[str, Any]) -> "HostGroup":
        """Create a HostGroup from API response."""
        return cls(
            name=name,
            alias=str(data.get("alias", name)),
            members=data.get("members", []),
            raw_data=data
        )


@dataclass
class ServiceGroup:
    """Represents a Nagios servicegroup."""
    name: str
    alias: str = ""
    members: list[dict[str, str]] = field(default_factory=list)
    raw_data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_api(cls, name: str, data: dict[str, Any]) -> "ServiceGroup":
        """Create a ServiceGroup from API response."""
        return cls(
            name=name,
            alias=str(data.get("alias", name)),
            members=data.get("members", []),
            raw_data=data
        )


@dataclass
class Comment:
    """Represents a Nagios comment/acknowledgement."""
    comment_id: int
    entry_type: int  # 1=host, 2=service
    host_name: str
    service_description: str = ""
    entry_time: int | None = None
    author: str = ""
    comment_data: str = ""
    persistent: bool = False
    source: int = 0
    expires: bool = False
    expire_time: int | None = None
    raw_data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_api(cls, comment_id: str, data: dict[str, Any]) -> "Comment":
        """Create a Comment from API response."""
        return cls(
            comment_id=int(comment_id),
            entry_type=data.get("entry_type", 0),
            host_name=str(data.get("host_name", "")),
            service_description=str(data.get("service_description", "")),
            entry_time=data.get("entry_time"),
            author=str(data.get("author", "")),
            comment_data=str(data.get("comment_data", "")),
            persistent=bool(data.get("persistent", False)),
            source=data.get("source", 0),
            expires=bool(data.get("expires", False)),
            expire_time=data.get("expire_time"),
            raw_data=data
        )


@dataclass
class Downtime:
    """Represents a Nagios scheduled downtime."""
    downtime_id: int
    entry_type: int  # 1=host, 2=service
    host_name: str
    service_description: str = ""
    entry_time: int | None = None
    author: str = ""
    comment_data: str = ""
    start_time: int | None = None
    end_time: int | None = None
    fixed: bool = True
    duration: int = 0
    triggered_by: int = 0
    is_in_effect: bool = False
    raw_data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_api(cls, downtime_id: str, data: dict[str, Any]) -> "Downtime":
        """Create a Downtime from API response."""
        return cls(
            downtime_id=int(downtime_id),
            entry_type=data.get("entry_type", 0),
            host_name=str(data.get("host_name", "")),
            service_description=str(data.get("service_description", "")),
            entry_time=data.get("entry_time"),
            author=str(data.get("author", "")),
            comment_data=str(data.get("comment_data", "")),
            start_time=data.get("start_time"),
            end_time=data.get("end_time"),
            fixed=bool(data.get("fixed", True)),
            duration=data.get("duration", 0),
            triggered_by=data.get("triggered_by", 0),
            is_in_effect=bool(data.get("is_in_effect", False)),
            raw_data=data
        )


@dataclass
class Stats:
    """Statistics container for dashboard display."""
    hosts_up: int = 0
    hosts_down: int = 0
    hosts_unreachable: int = 0
    services_ok: int = 0
    services_warning: int = 0
    services_critical: int = 0
    services_unknown: int = 0
    total_comments: int = 0
    total_downtimes: int = 0

    @property
    def total_hosts(self) -> int:
        return self.hosts_up + self.hosts_down + self.hosts_unreachable

    @property
    def total_services(self) -> int:
        return self.services_ok + self.services_warning + self.services_critical + self.services_unknown

    @property
    def hosts_with_problems(self) -> int:
        return self.hosts_down + self.hosts_unreachable

    @property
    def services_with_problems(self) -> int:
        return self.services_warning + self.services_critical + self.services_unknown
