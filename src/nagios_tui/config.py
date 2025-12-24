"""Configuration management for Nagios TUI."""
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

import yaml


@dataclass
class Config:
    """Application configuration."""
    nagios_url: str
    nagios_user: str
    nagios_password: str
    refresh_interval: int = 30
    auto_refresh: bool = True
    verify_ssl: bool = False
    timeout: float = 30.0
    debug: bool = False

    @staticmethod
    def get_config_path() -> Path:
        """Get the path to the configuration file."""
        return Path.home() / ".nagios-tui" / "config"

    @classmethod
    def load(cls) -> Optional["Config"]:
        """Load configuration from ~/.nagios-tui/config."""
        path = cls.get_config_path()
        if not path.exists():
            return None

        try:
            with open(path) as f:
                data = yaml.safe_load(f)
                if not data:
                    return None
                return cls(**data)
        except Exception:
            return None

    def save(self) -> bool:
        """Save configuration to ~/.nagios-tui/config."""
        path = self.get_config_path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "w") as f:
                yaml.dump(asdict(self), f, default_flow_style=False)
            # Set restrictive permissions
            path.chmod(0o600)
            return True
        except Exception:
            return False

    @classmethod
    def from_env(cls) -> "Config":
        """Load configuration from environment variables (legacy/fallback)."""
        return cls(
            nagios_url=os.getenv("NAGIOS_URL", ""),
            nagios_user=os.getenv("NAGIOS_USER", ""),
            nagios_password=os.getenv("NAGIOS_PASSWORD", ""),
            refresh_interval=int(os.getenv("NAGIOS_REFRESH_INTERVAL", "30")),
            auto_refresh=os.getenv("NAGIOS_AUTO_REFRESH", "true").lower() == "true",
            verify_ssl=os.getenv("NAGIOS_VERIFY_SSL", "false").lower() == "true",
            timeout=float(os.getenv("NAGIOS_TIMEOUT", "30.0")),
        )

    def validate(self) -> bool:
        """Validate the configuration."""
        if not self.nagios_url or not self.nagios_url.startswith("http"):
            return False
        if not self.nagios_user:
            return False
        return bool(self.nagios_password)
