"""Tests for data models."""
import pytest
import sys
from pathlib import Path

src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

from nagios_tui.models import (
    Host, Service, HostGroup, ServiceGroup, Stats,
    HostState, ServiceState
)


class TestHostState:
    """Tests for HostState enum."""

    def test_display_names(self):
        """Test display name properties."""
        assert HostState.UP.display_name == "UP"
        assert HostState.DOWN.display_name == "DOWN"
        assert HostState.UNREACHABLE.display_name == "UNREACH"

    def test_styles(self):
        """Test style properties."""
        assert "green" in HostState.UP.style.lower() or "#9ece6a" in HostState.UP.style
        assert "red" in HostState.DOWN.style.lower() or "#f7768e" in HostState.DOWN.style


class TestServiceState:
    """Tests for ServiceState enum."""

    def test_display_names(self):
        """Test display name properties."""
        assert ServiceState.OK.display_name == "OK"
        assert ServiceState.WARNING.display_name == "WARN"
        assert ServiceState.CRITICAL.display_name == "CRIT"
        assert ServiceState.UNKNOWN.display_name == "UNKN"

    def test_styles(self):
        """Test style properties."""
        assert "#9ece6a" in ServiceState.OK.style
        assert "#e0af68" in ServiceState.WARNING.style
        assert "#f7768e" in ServiceState.CRITICAL.style
        assert "#bb9af7" in ServiceState.UNKNOWN.style


class TestHost:
    """Tests for Host model."""

    def test_from_api(self):
        """Test creating Host from API data."""
        data = {
            "status": 2,
            "plugin_output": "PING OK",
            "last_check": 1703100000,
            "current_attempt": 1,
            "max_attempts": 3,
            "problem_has_been_acknowledged": False,
            "scheduled_downtime_depth": 0,
        }
        host = Host.from_api("testhost", data)
        
        assert host.name == "testhost"
        assert host.state == HostState.UP
        assert host.plugin_output == "PING OK"
        assert host.current_attempt == 1
        assert host.max_attempts == 3
        assert not host.is_acknowledged
        assert not host.in_downtime

    def test_badges_acknowledged(self):
        """Test badges for acknowledged host."""
        data = {
            "status": 4,
            "plugin_output": "DOWN",
            "problem_has_been_acknowledged": True,
            "scheduled_downtime_depth": 0,
        }
        host = Host.from_api("testhost", data)
        
        assert "ACK" in host.badges
        assert "DT" not in host.badges

    def test_badges_downtime(self):
        """Test badges for host in downtime."""
        data = {
            "status": 2,
            "plugin_output": "OK",
            "problem_has_been_acknowledged": False,
            "scheduled_downtime_depth": 1,
        }
        host = Host.from_api("testhost", data)
        
        assert "DT" in host.badges
        assert "ACK" not in host.badges


class TestService:
    """Tests for Service model."""

    def test_from_api(self):
        """Test creating Service from API data."""
        data = {
            "status": 16,
            "plugin_output": "CRITICAL - Service down",
            "last_check": 1703100000,
            "current_attempt": 3,
            "max_attempts": 3,
            "problem_has_been_acknowledged": True,
            "scheduled_downtime_depth": 1,
        }
        service = Service.from_api("testhost", "HTTP", data)
        
        assert service.host_name == "testhost"
        assert service.name == "HTTP"
        assert service.state == ServiceState.CRITICAL
        assert service.plugin_output == "CRITICAL - Service down"
        assert service.is_acknowledged
        assert service.in_downtime

    def test_key_property(self):
        """Test the key property."""
        data = {"status": 2, "plugin_output": "OK"}
        service = Service.from_api("myhost", "myservice", data)
        
        assert service.key == "myhost::myservice"

    def test_badges_both(self):
        """Test badges when both acknowledged and in downtime."""
        data = {
            "status": 16,
            "plugin_output": "CRIT",
            "problem_has_been_acknowledged": True,
            "scheduled_downtime_depth": 2,
        }
        service = Service.from_api("host", "svc", data)
        
        assert "ACK" in service.badges
        assert "DT" in service.badges


class TestHostGroup:
    """Tests for HostGroup model."""

    def test_from_api(self):
        """Test creating HostGroup from API data."""
        data = {
            "alias": "Linux Servers",
            "members": ["server1", "server2", "server3"],
        }
        group = HostGroup.from_api("linux-servers", data)
        
        assert group.name == "linux-servers"
        assert group.alias == "Linux Servers"
        assert len(group.members) == 3
        assert "server1" in group.members


class TestServiceGroup:
    """Tests for ServiceGroup model."""

    def test_from_api(self):
        """Test creating ServiceGroup from API data."""
        data = {
            "alias": "Web Checks",
            "members": [
                {"host_name": "web1", "service_description": "HTTP"},
                {"host_name": "web2", "service_description": "HTTPS"},
            ],
        }
        group = ServiceGroup.from_api("web-checks", data)
        
        assert group.name == "web-checks"
        assert group.alias == "Web Checks"
        assert len(group.members) == 2


class TestStats:
    """Tests for Stats model."""

    def test_totals(self):
        """Test total calculations."""
        stats = Stats(
            hosts_up=10,
            hosts_down=2,
            hosts_unreachable=1,
            services_ok=100,
            services_warning=5,
            services_critical=3,
            services_unknown=2,
        )
        
        assert stats.total_hosts == 13
        assert stats.total_services == 110
        assert stats.hosts_with_problems == 3
        assert stats.services_with_problems == 10

    def test_defaults(self):
        """Test default values."""
        stats = Stats()
        
        assert stats.hosts_up == 0
        assert stats.total_hosts == 0
        assert stats.services_with_problems == 0
