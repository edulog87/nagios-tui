"""Tests for configuration."""
import pytest
import os
import sys
from pathlib import Path

src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

from nagios_tui.config import Config


class TestConfig:
    """Tests for Config class."""

    def test_manual_creation(self):
        """Test creating config manually."""
        config = Config(
            nagios_url="http://nagios.example.com",
            nagios_user="admin",
            nagios_password="secret",
        )
        
        assert config.nagios_url == "http://nagios.example.com"
        assert config.nagios_user == "admin"
        assert config.nagios_password == "secret"
        assert config.refresh_interval == 30  # default
        assert config.auto_refresh is True  # default

    def test_validate_valid_config(self):
        """Test validation with valid config."""
        config = Config(
            nagios_url="http://nagios.example.com",
            nagios_user="admin",
            nagios_password="secret",
        )
        assert config.validate() is True

    def test_validate_missing_url(self):
        """Test validation with missing URL."""
        config = Config(
            nagios_url="",
            nagios_user="admin",
            nagios_password="secret",
        )
        assert config.validate() is False

    def test_validate_missing_user(self):
        """Test validation with missing user."""
        config = Config(
            nagios_url="http://nagios.example.com",
            nagios_user="",
            nagios_password="secret",
        )
        assert config.validate() is False

    def test_validate_missing_password(self):
        """Test validation with missing password."""
        config = Config(
            nagios_url="http://nagios.example.com",
            nagios_user="admin",
            nagios_password="",
        )
        assert config.validate() is False

    def test_from_env(self, monkeypatch):
        """Test loading config from environment variables."""
        monkeypatch.setenv("NAGIOS_URL", "http://test.nagios.com")
        monkeypatch.setenv("NAGIOS_USER", "testuser")
        monkeypatch.setenv("NAGIOS_PASSWORD", "testpass")
        monkeypatch.setenv("NAGIOS_REFRESH_INTERVAL", "60")
        monkeypatch.setenv("NAGIOS_AUTO_REFRESH", "false")
        
        config = Config.from_env()
        
        assert config.nagios_url == "http://test.nagios.com"
        assert config.nagios_user == "testuser"
        assert config.nagios_password == "testpass"
        assert config.refresh_interval == 60
        assert config.auto_refresh is False

    def test_default_values(self):
        """Test default configuration values."""
        config = Config(
            nagios_url="http://test.com",
            nagios_user="user",
            nagios_password="pass",
        )
        
        assert config.refresh_interval == 30
        assert config.auto_refresh is True
        assert config.verify_ssl is False
        assert config.timeout == 30.0
