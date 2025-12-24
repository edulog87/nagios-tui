"""Nagios API client for fetching monitoring data."""
import datetime
import json
import logging
from typing import Any

import httpx

from nagios_tui.config import Config
from nagios_tui.models import (
    Comment,
    Downtime,
    Host,
    HostGroup,
    HostState,
    Service,
    ServiceGroup,
    ServiceState,
    Stats,
)

logger = logging.getLogger("nagios_tui.client")


class NagiosAPIError(Exception):
    """Exception raised for Nagios API errors."""
    pass


class NagiosClient:
    """Async client for the Nagios JSON API."""

    # Common CGI paths to try
    CGI_PATHS = [
        "/cgi-bin/statusjson.cgi",
        "/nagios/cgi-bin/statusjson.cgi",
    ]

    OBJ_PATHS = [
        "/cgi-bin/objectjson.cgi",
        "/nagios/cgi-bin/objectjson.cgi",
    ]

    ARCHIVE_PATHS = [
        "/cgi-bin/archivejson.cgi",
        "/nagios/cgi-bin/archivejson.cgi",
    ]

    CMD_PATHS = [
        "/cgi-bin/cmd.cgi",
        "/nagios/cgi-bin/cmd.cgi",
    ]

    def __init__(self, config: Config):
        """Initialize the Nagios client."""
        self.config = config
        self.base_url = config.nagios_url.rstrip("/")
        self._client: httpx.AsyncClient | None = None
        self._working_cgi_path: str | None = None
        self._working_obj_path: str | None = None
        self._working_archive_path: str | None = None
        self._working_cmd_path: str | None = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create the HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                auth=(self.config.nagios_user, self.config.nagios_password),
                verify=self.config.verify_ssl,
                timeout=self.config.timeout,
            )
        return self._client

    async def close(self) -> None:
        """Close the HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
            self._client = None

    async def _request(
        self, params: dict[str, Any], paths: list[str] | None = None, cgi_type: str = "status"
    ) -> dict[str, Any]:
        """Make a request to the Nagios API, trying multiple paths if needed."""
        client = await self._get_client()

        if cgi_type == "object":
            paths = paths or self.OBJ_PATHS
            working_attr = "_working_obj_path"
        elif cgi_type == "archive":
            paths = paths or self.ARCHIVE_PATHS
            working_attr = "_working_archive_path"
        else:
            paths = paths or self.CGI_PATHS
            working_attr = "_working_cgi_path"

        # If we found a working path before, try it first
        working_path = getattr(self, working_attr)
        if working_path:
            paths = [working_path] + [p for p in paths if p != working_path]

        url = f"{self.base_url}{paths[0]}" # Simplified for log but logic follows
        logger.debug(f"API Request: {cgi_type} | URL: {url} | Params: {params}")

        last_error: Exception | None = None
        for path in paths:
            try:
                full_url = f"{self.base_url}{path}"
                response = await client.get(full_url, params=params)

                if response.status_code == 200:
                    setattr(self, working_attr, path)
                    data = response.json()
                    logger.debug(f"API Response Success from {path}: {json.dumps(data)[:1000]}...")
                    if isinstance(data, dict):
                        return data
                    return {}
                elif response.status_code == 401:
                    raise NagiosAPIError("Authentication failed. Check credentials.")
                elif response.status_code == 403:
                    raise NagiosAPIError("Access forbidden. Check user permissions.")
            except httpx.RequestError as e:
                last_error = e
                continue
            except Exception as e:
                last_error = e
                continue

        raise NagiosAPIError(f"Failed to connect to Nagios {cgi_type} API: {last_error}")

    async def _post_command(self, data: dict[str, Any]) -> bool:
        """Post a command to the Nagios command CGI."""
        client = await self._get_client()
        paths = self.CMD_PATHS

        if self._working_cmd_path:
            paths = [self._working_cmd_path] + [p for p in paths if p != self._working_cmd_path]

        for path in paths:
            try:
                response = await client.post(f"{self.base_url}{path}", data=data)
                if response.status_code == 200:
                    self._working_cmd_path = path
                    return True
            except Exception:
                continue
        return False

    async def get_hosts(self) -> list[Host]:
        """Fetch all hosts from Nagios."""
        params = {"query": "hostlist", "details": "true"}
        response = await self._request(params)

        hosts = []
        hostlist = response.get("data", {}).get("hostlist", {})

        for name, data in hostlist.items():
            if isinstance(data, dict):
                hosts.append(Host.from_api(name, data))

        return hosts

    async def get_services(self, host_name: str | None = None) -> list[Service]:
        """Fetch services from Nagios."""
        params = {"query": "servicelist", "details": "true"}
        if host_name:
            params["hostname"] = host_name

        response = await self._request(params)

        services = []
        servicelist = response.get("data", {}).get("servicelist", {})

        for h_name, host_services in servicelist.items():
            if isinstance(host_services, dict):
                for service_name, data in host_services.items():
                    if isinstance(data, dict):
                        services.append(Service.from_api(h_name, service_name, data))

        return services

    async def get_hostgroups(self) -> list[HostGroup]:
        """Fetch all hostgroups from Nagios using objectjson.cgi."""
        params = {"query": "hostgrouplist", "details": "true"}
        response = await self._request(params, cgi_type="object")

        hostgroups = []
        data_part = response.get("data", {})
        # objectjson.cgi returns 'hostgrouplist'
        hostgrouplist = data_part.get("hostgrouplist", {})

        logger.debug(f"Parsing hostgrouplist. Found {len(hostgrouplist)} entries")

        for name, data in hostgrouplist.items():
            if isinstance(data, dict):
                hostgroups.append(HostGroup.from_api(name, data))

        return hostgroups

    async def get_servicegroups(self) -> list[ServiceGroup]:
        """Fetch all servicegroups from Nagios using objectjson.cgi."""
        params = {"query": "servicegrouplist", "details": "true"}
        response = await self._request(params, cgi_type="object")

        servicegroups = []
        data_part = response.get("data", {})
        servicegrouplist = data_part.get("servicegrouplist", {})

        logger.debug(f"Parsing servicegrouplist. Found {len(servicegrouplist)} entries")

        for name, data in servicegrouplist.items():
            if isinstance(data, dict):
                servicegroups.append(ServiceGroup.from_api(name, data))

        return servicegroups

    async def get_alerts(self, start_time: int, end_time: int, host_name: str | None = None, service_description: str | None = None) -> list[dict[str, Any]]:
        """Fetch alerts/logs from Nagios using archivejson.cgi."""
        params = {
            "query": "alertlist",
            "starttime": str(start_time),
            "endtime": str(end_time)
        }
        if host_name:
            params["hostname"] = host_name
        if service_description:
            params["servicedescription"] = service_description

        response = await self._request(params, cgi_type="archive")
        data = response.get("data", {}).get("alertlist", [])
        if isinstance(data, list):
            return data
        return []

    async def get_notifications(self, start_time: int, end_time: int, host_name: str | None = None, service_description: str | None = None) -> list[dict[str, Any]]:
        """Fetch notifications from Nagios using archivejson.cgi."""
        params = {
            "query": "notificationlist",
            "starttime": str(start_time),
            "endtime": str(end_time)
        }
        if host_name:
            params["hostname"] = host_name
        if service_description:
            params["servicedescription"] = service_description

        response = await self._request(params, cgi_type="archive")
        data = response.get("data", {}).get("notificationlist", [])
        if isinstance(data, list):
            return data
        return []

    async def get_comments(self) -> list[Comment]:
        """Fetch all comments from Nagios."""
        params = {"query": "commentlist"}
        response = await self._request(params)

        comments = []
        data_part = response.get("data", response)
        commentlist = data_part.get("commentlist", {})

        if isinstance(commentlist, dict):
            for comment_id, data in commentlist.items():
                if isinstance(data, dict):
                    comments.append(Comment.from_api(comment_id, data))
        elif isinstance(commentlist, list):
            for i, data in enumerate(commentlist):
                if isinstance(data, dict):
                    cid = str(data.get("comment_id", i))
                    comments.append(Comment.from_api(cid, data))

        return comments

    async def get_downtimes(self) -> list[Downtime]:
        """Fetch all scheduled downtimes from Nagios."""
        params = {"query": "downtimelist"}
        response = await self._request(params)

        downtimes = []
        data_part = response.get("data", response)
        downtimelist = data_part.get("downtimelist", {})

        if isinstance(downtimelist, dict):
            for downtime_id, data in downtimelist.items():
                if isinstance(data, dict):
                    downtimes.append(Downtime.from_api(downtime_id, data))
        elif isinstance(downtimelist, list):
            for i, data in enumerate(downtimelist):
                if isinstance(data, dict):
                    did = str(data.get("downtime_id", i))
                    downtimes.append(Downtime.from_api(did, data))

        return downtimes

    async def get_all_data(self) -> tuple[list[Host], list[Service], Stats]:
        """Fetch all hosts and services, returning computed statistics."""
        hosts = await self.get_hosts()
        services = await self.get_services()

        stats = Stats()

        for host in hosts:
            if host.state == HostState.UP:
                stats.hosts_up += 1
            elif host.state == HostState.DOWN:
                stats.hosts_down += 1
            else:
                stats.hosts_unreachable += 1

        for service in services:
            if service.state == ServiceState.OK:
                stats.services_ok += 1
            elif service.state == ServiceState.WARNING:
                stats.services_warning += 1
            elif service.state == ServiceState.CRITICAL:
                stats.services_critical += 1
            else:
                stats.services_unknown += 1

        return hosts, services, stats

    async def schedule_check(self, host: str, service: str | None = None) -> bool:
        """Schedule an immediate check for a host or service."""
        cmd_type = "7" if service else "96"
        now = datetime.datetime.now()
        data = {
            "cmd_typ": cmd_type,
            "cmd_mod": "2",
            "host": host,
            "start_time": now.strftime("%Y-%m-%d %H:%M:%S"),
            "force_check": "on",
        }
        if service:
            data["service"] = service
        return await self._post_command(data)

    async def acknowledge_problem(
        self, host: str, service: str | None = None, comment: str = "Acknowledged via Nagios TUI"
    ) -> bool:
        """Acknowledge a host or service problem."""
        cmd_type = "34" if service else "33"
        data = {
            "cmd_typ": cmd_type,
            "cmd_mod": "2",
            "host": host,
            "com_author": self.config.nagios_user,
            "com_data": comment,
            "sticky_ack": "on",
            "send_notification": "on",
            "persistent": "on",
        }
        if service:
            data["service"] = service
        return await self._post_command(data)

    async def schedule_downtime(
        self, host: str, service: str | None = None, duration: int = 3600
    ) -> bool:
        """Schedule downtime for a host or service."""
        cmd_type = "56" if service else "55"
        now = datetime.datetime.now()
        end = now + datetime.timedelta(seconds=duration)
        data = {
            "cmd_typ": cmd_type,
            "cmd_mod": "2",
            "host": host,
            "com_author": self.config.nagios_user,
            "com_data": "Scheduled via Nagios TUI",
            "trigger": "0",
            "start_time": now.strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": end.strftime("%Y-%m-%d %H:%M:%S"),
            "fixed": "1",
        }
        if service:
            data["service"] = service
        return await self._post_command(data)

    async def remove_acknowledgement(
        self, host: str, service: str | None = None
    ) -> bool:
        """Remove acknowledgement from a host or service."""
        cmd_type = "52" if service else "51"
        data = {
            "cmd_typ": cmd_type,
            "cmd_mod": "2",
            "host": host,
        }
        if service:
            data["service"] = service
        return await self._post_command(data)
