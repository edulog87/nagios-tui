"""Logging configuration for Nagios TUI."""
import datetime
import logging
import logging.handlers
from pathlib import Path
from typing import Any

from nagios_tui.config import Config

logger = logging.getLogger("nagios_tui")

def format_relative_time(timestamp: Any) -> str:
    """Format a timestamp as relative time."""
    try:
        if not timestamp:
            return "Never"
        ts_float = float(timestamp)
        if ts_float == 0:
            return "Never"
        if ts_float > 2000000000:
            ts_float = ts_float / 1000
        dt = datetime.datetime.fromtimestamp(ts_float)
        now = datetime.datetime.now()
        diff = now - dt
        seconds = diff.total_seconds()
        if seconds < 0:
            return "Future"
        if seconds < 60:
            return f"{int(seconds)}s ago"
        if seconds < 3600:
            return f"{int(seconds // 60)}m ago"
        if seconds < 86400:
            return f"{int(seconds // 3600)}h ago"
        return f"{int(seconds // 86400)}d ago"
    except (ValueError, TypeError, OSError):
        return str(timestamp) if timestamp else "N/A"

def format_datetime(timestamp: Any) -> str:
    """Format a timestamp as a date/time string."""
    try:
        if not timestamp:
            return "Never"
        ts_float = float(timestamp)
        if ts_float == 0:
            return "Never"
        if ts_float > 2000000000:
            ts_float = ts_float / 1000
        dt = datetime.datetime.fromtimestamp(ts_float)
        return dt.strftime("%Y-%m-%d %H:%M")
    except (ValueError, TypeError, OSError):
        return "N/A"

def format_duration(seconds: int) -> str:
    """Format a duration in seconds into a human-readable string."""
    if seconds < 0:
        return "N/A"
    if seconds == 0:
        return "0s"

    days = seconds // 86400
    seconds %= 86400
    hours = seconds // 3600
    seconds %= 3600
    minutes = seconds // 60
    seconds %= 60

    parts = []
    if days > 0:
        parts.append(f"{days}d")
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    if seconds > 0 or not parts:
        parts.append(f"{seconds}s")

    return " ".join(parts[:2])

def truncate_string(s: str, max_length: int, suffix: str = "...") -> str:
    """Truncate a string to a maximum length."""
    if len(s) <= max_length:
        return s
    return s[:max_length - len(suffix)] + suffix

def setup_logging(config: Config | None) -> None:
    """Setup logging based on configuration."""
    if not config or not config.debug:
        logger.addHandler(logging.NullHandler())
        return

    log_path = Path("/tmp/nagios-tui.log")

    # Create handler with 50MB rotation
    handler = logging.handlers.RotatingFileHandler(
        log_path,
        maxBytes=50 * 1024 * 1024,
        backupCount=2
    )

    # ISO8601 formatter
    formatter = logging.Formatter(
        fmt='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
        datefmt='%Y-%m-%dT%H:%M:%S%z'
    )
    handler.setFormatter(formatter)

    logger.setLevel(logging.DEBUG)
    logger.addHandler(handler)

    # Also capture httpx logs if debug is on
    httpx_logger = logging.getLogger("httpx")
    httpx_logger.setLevel(logging.DEBUG)
    httpx_logger.addHandler(handler)

    logger.debug("Logging initialized in DEBUG mode")
