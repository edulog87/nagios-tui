"""Tests for the Nagios API client."""
import pytest
import sys
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock

src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

from nagios_tui.config import Config
from nagios_tui.client import NagiosClient, NagiosAPIError
from nagios_tui.models import HostState, ServiceState


@pytest.fixture
def config():
    """Create a test configuration."""
    return Config(
        nagios_url="http://nagios.test.com",
        nagios_user="testuser",
        nagios_password="testpass",
    )


@pytest.fixture
def client(config):
    """Create a test client."""
    return NagiosClient(config)


class TestNagiosClient:
    """Tests for NagiosClient."""

    @pytest.mark.asyncio
    async def test_get_hosts(self, client):
        """Test fetching hosts."""
        mock_response = {
            "data": {
                "hostlist": {
                    "server1": {
                        "status": 2,
                        "plugin_output": "PING OK",
                        "last_check": 1703100000,
                    },
                    "server2": {
                        "status": 4,
                        "plugin_output": "PING FAILED",
                        "last_check": 1703100000,
                    },
                }
            }
        }
        
        with patch.object(client, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            
            hosts = await client.get_hosts()
            
            assert len(hosts) == 2
            assert hosts[0].name == "server1"
            assert hosts[0].state == HostState.UP
            assert hosts[1].name == "server2"
            assert hosts[1].state == HostState.DOWN

    @pytest.mark.asyncio
    async def test_get_services(self, client):
        """Test fetching services."""
        mock_response = {
            "data": {
                "servicelist": {
                    "server1": {
                        "CPU": {
                            "status": 2,
                            "plugin_output": "OK",
                        },
                        "Memory": {
                            "status": 16,
                            "plugin_output": "CRITICAL",
                        },
                    }
                }
            }
        }
        
        with patch.object(client, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            
            services = await client.get_services()
            
            assert len(services) == 2
            # Find CPU service
            cpu = next(s for s in services if s.name == "CPU")
            assert cpu.host_name == "server1"
            assert cpu.state == ServiceState.OK
            # Find Memory service
            memory = next(s for s in services if s.name == "Memory")
            assert memory.state == ServiceState.CRITICAL

    @pytest.mark.asyncio
    async def test_get_hostgroups(self, client):
        """Test fetching hostgroups."""
        mock_response = {
            "data": {
                "hostgrouplist": {
                    "group1": {
                        "alias": "Test Group",
                        "members": ["server1", "server2"]
                    }
                }
            }
        }
        with patch.object(client, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            groups = await client.get_hostgroups()
            assert len(groups) == 1
            assert groups[0].name == "group1"

    @pytest.mark.asyncio
    async def test_get_servicegroups(self, client):
        """Test fetching servicegroups."""
        mock_response = {
            "data": {
                "servicegrouplist": {
                    "group1": {
                        "alias": "Test SG",
                        "members": [["server1", "CPU"]]
                    }
                }
            }
        }
        with patch.object(client, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            groups = await client.get_servicegroups()
            assert len(groups) == 1
            assert groups[0].name == "group1"

    @pytest.mark.asyncio
    async def test_get_comments(self, client):
        """Test fetching comments."""
        mock_response = {
            "data": {
                "commentlist": {
                    "1": {
                        "entry_type": 2,
                        "host_name": "server1",
                        "service_description": "HTTP",
                        "entry_time": 1703100000,
                        "author": "admin",
                        "comment_data": "Acknowledged issue",
                    }
                }
            }
        }
        
        with patch.object(client, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            
            comments = await client.get_comments()
            
            assert len(comments) == 1
            assert comments[0].host_name == "server1"
            assert comments[0].service_description == "HTTP"
            assert comments[0].author == "admin"

    @pytest.mark.asyncio
    async def test_get_downtimes(self, client):
        """Test fetching downtimes."""
        mock_response = {
            "data": {
                "downtimelist": {
                    "1": {
                        "entry_type": 1,
                        "host_name": "server1",
                        "service_description": "",
                        "author": "admin",
                        "comment_data": "Scheduled maintenance",
                        "start_time": 1703100000,
                        "end_time": 1703110000,
                        "is_in_effect": True,
                    }
                }
            }
        }
        
        with patch.object(client, '_request', new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response
            
            downtimes = await client.get_downtimes()
            
            assert len(downtimes) == 1
            assert downtimes[0].host_name == "server1"
            assert downtimes[0].author == "admin"
            assert downtimes[0].is_in_effect == True

    @pytest.mark.asyncio
    async def test_get_all_data(self, client):
        """Test fetching all data with stats."""
        host_response = {
            "data": {
                "hostlist": {
                    "server1": {"status": 2, "plugin_output": "OK"},
                    "server2": {"status": 4, "plugin_output": "DOWN"},
                }
            }
        }
        service_response = {
            "data": {
                "servicelist": {
                    "server1": {
                        "CPU": {"status": 2, "plugin_output": "OK"},
                        "Disk": {"status": 4, "plugin_output": "WARN"},
                        "Memory": {"status": 16, "plugin_output": "CRIT"},
                    }
                }
            }
        }
        
        async def mock_request(params, paths=None):
            if params.get("query") == "hostlist":
                return host_response
            return service_response
        
        with patch.object(client, '_request', side_effect=mock_request):
            hosts, services, stats = await client.get_all_data()
            
            assert len(hosts) == 2
            assert len(services) == 3
            assert stats.hosts_up == 1
            assert stats.hosts_down == 1
            assert stats.services_ok == 1
            assert stats.services_warning == 1
            assert stats.services_critical == 1

    @pytest.mark.asyncio
    async def test_schedule_check(self, client):
        """Test scheduling a check."""
        with patch.object(client, '_post_command', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = True
            
            result = await client.schedule_check("server1")
            
            assert result is True
            mock_post.assert_called_once()
            call_args = mock_post.call_args[0][0]
            assert call_args["host"] == "server1"
            assert call_args["cmd_typ"] == "96"  # Host check

    @pytest.mark.asyncio
    async def test_schedule_service_check(self, client):
        """Test scheduling a service check."""
        with patch.object(client, '_post_command', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = True
            
            result = await client.schedule_check("server1", "CPU")
            
            assert result is True
            call_args = mock_post.call_args[0][0]
            assert call_args["host"] == "server1"
            assert call_args["service"] == "CPU"
            assert call_args["cmd_typ"] == "7"  # Service check

    @pytest.mark.asyncio
    async def test_acknowledge_problem(self, client):
        """Test acknowledging a problem."""
        with patch.object(client, '_post_command', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = True
            
            result = await client.acknowledge_problem("server1", comment="Test ack")
            
            assert result is True
            call_args = mock_post.call_args[0][0]
            assert call_args["host"] == "server1"
            assert call_args["com_data"] == "Test ack"
            assert call_args["cmd_typ"] == "33"  # Host ack

    @pytest.mark.asyncio
    async def test_schedule_downtime(self, client):
        """Test scheduling downtime."""
        with patch.object(client, '_post_command', new_callable=AsyncMock) as mock_post:
            mock_post.return_value = True
            
            result = await client.schedule_downtime("server1", duration=7200)
            
            assert result is True
            call_args = mock_post.call_args[0][0]
            assert call_args["host"] == "server1"
            assert call_args["cmd_typ"] == "55"  # Host downtime

    @pytest.mark.asyncio
    async def test_close(self, client):
        """Test closing the client."""
        # Create a mock client
        mock_http_client = MagicMock()
        mock_http_client.is_closed = False
        mock_http_client.aclose = AsyncMock()
        client._client = mock_http_client
        
        await client.close()
        
        mock_http_client.aclose.assert_called_once()
