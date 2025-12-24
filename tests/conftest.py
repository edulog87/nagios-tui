"""Test configuration and fixtures."""
import pytest
from unittest.mock import AsyncMock, MagicMock
import sys
from pathlib import Path

# Add src to path for testing
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))


@pytest.fixture
def mock_config():
    """Create a mock configuration."""
    from nagios_tui.config import Config
    return Config(
        nagios_url="http://nagios.example.com",
        nagios_user="testuser",
        nagios_password="testpass",
        refresh_interval=30,
        auto_refresh=True,
        verify_ssl=False,
        timeout=30.0,
    )


@pytest.fixture
def mock_host_data():
    """Sample host data from API."""
    return {
        "data": {
            "hostlist": {
                "server1": {
                    "status": 2,
                    "plugin_output": "PING OK - Packet loss = 0%",
                    "last_check": 1703100000,
                    "next_check": 1703100300,
                    "current_attempt": 1,
                    "max_attempts": 3,
                    "state_type": "HARD",
                    "last_state_change": 1703000000,
                    "problem_has_been_acknowledged": False,
                    "scheduled_downtime_depth": 0,
                    "notifications_enabled": True,
                    "active_checks_enabled": True,
                    "is_flapping": False,
                    "performance_data": "rta=0.5ms;100;500;0",
                },
                "server2": {
                    "status": 4,
                    "plugin_output": "PING CRITICAL - Host unreachable",
                    "last_check": 1703100000,
                    "next_check": 1703100060,
                    "current_attempt": 3,
                    "max_attempts": 3,
                    "state_type": "HARD",
                    "last_state_change": 1703099000,
                    "problem_has_been_acknowledged": True,
                    "scheduled_downtime_depth": 0,
                    "notifications_enabled": True,
                    "active_checks_enabled": True,
                    "is_flapping": False,
                    "performance_data": "",
                },
            }
        }
    }


@pytest.fixture
def mock_service_data():
    """Sample service data from API."""
    return {
        "data": {
            "servicelist": {
                "server1": {
                    "CPU Load": {
                        "status": 2,
                        "plugin_output": "OK - CPU load is 5%",
                        "last_check": 1703100000,
                        "next_check": 1703100300,
                        "current_attempt": 1,
                        "max_attempts": 3,
                        "state_type": "HARD",
                        "problem_has_been_acknowledged": False,
                        "scheduled_downtime_depth": 0,
                        "notifications_enabled": True,
                        "active_checks_enabled": True,
                        "is_flapping": False,
                        "performance_data": "cpu=5%;80;90;0;100",
                    },
                    "Disk Usage": {
                        "status": 4,
                        "plugin_output": "WARNING - Disk usage is 85%",
                        "last_check": 1703100000,
                        "next_check": 1703100300,
                        "current_attempt": 1,
                        "max_attempts": 3,
                        "state_type": "HARD",
                        "problem_has_been_acknowledged": False,
                        "scheduled_downtime_depth": 1,
                        "notifications_enabled": True,
                        "active_checks_enabled": True,
                        "is_flapping": False,
                        "performance_data": "disk=85%;80;90;0;100",
                    },
                },
                "server2": {
                    "HTTP": {
                        "status": 16,
                        "plugin_output": "CRITICAL - Connection refused",
                        "last_check": 1703100000,
                        "next_check": 1703100060,
                        "current_attempt": 3,
                        "max_attempts": 3,
                        "state_type": "HARD",
                        "problem_has_been_acknowledged": False,
                        "scheduled_downtime_depth": 0,
                        "notifications_enabled": True,
                        "active_checks_enabled": True,
                        "is_flapping": False,
                        "performance_data": "",
                    },
                },
            }
        }
    }


@pytest.fixture
def mock_hostgroup_data():
    """Sample hostgroup data from API."""
    return {
        "data": {
            "hostgrouplist": {
                "linux-servers": {
                    "alias": "Linux Servers",
                    "members": ["server1", "server2"],
                },
                "web-servers": {
                    "alias": "Web Servers",
                    "members": ["server1"],
                },
            }
        }
    }


@pytest.fixture
def mock_servicegroup_data():
    """Sample servicegroup data from API."""
    return {
        "data": {
            "servicegrouplist": {
                "disk-checks": {
                    "alias": "Disk Checks",
                    "members": [
                        {"host_name": "server1", "service_description": "Disk Usage"},
                    ],
                },
                "http-checks": {
                    "alias": "HTTP Checks",
                    "members": [
                        {"host_name": "server2", "service_description": "HTTP"},
                    ],
                },
            }
        }
    }


@pytest.fixture
def mock_nagios_client(
    mock_config,
    mock_host_data,
    mock_service_data,
    mock_hostgroup_data,
    mock_servicegroup_data,
):
    """Create a mock Nagios client."""
    from nagios_tui.client import NagiosClient
    
    client = NagiosClient(mock_config)
    client._request = AsyncMock()
    client._post_command = AsyncMock(return_value=True)
    
    # Setup request responses
    async def mock_request(params, paths=None):
        query = params.get("query", "")
        if query == "hostlist":
            return mock_host_data
        elif query == "servicelist":
            return mock_service_data
        elif query == "hostgrouplist":
            return mock_hostgroup_data
        elif query == "servicegrouplist":
            return mock_servicegroup_data
        return {}
    
    client._request = mock_request
    return client
