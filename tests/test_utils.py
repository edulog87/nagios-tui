"""Tests for utility functions."""
import pytest
import sys
from pathlib import Path

src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

from nagios_tui.utils import (
    format_relative_time,
    format_duration,
    format_datetime,
    truncate_string,
)
import datetime


class TestFormatRelativeTime:
    """Tests for format_relative_time function."""

    def test_never_for_none(self):
        """Test that None returns 'Never'."""
        assert format_relative_time(None) == "Never"

    def test_never_for_zero(self):
        """Test that 0 returns 'Never'."""
        assert format_relative_time(0) == "Never"

    def test_seconds_ago(self):
        """Test formatting for seconds."""
        now = datetime.datetime.now().timestamp()
        result = format_relative_time(now - 30)
        assert "s ago" in result

    def test_minutes_ago(self):
        """Test formatting for minutes."""
        now = datetime.datetime.now().timestamp()
        result = format_relative_time(now - 300)  # 5 minutes
        assert "m ago" in result

    def test_hours_ago(self):
        """Test formatting for hours."""
        now = datetime.datetime.now().timestamp()
        result = format_relative_time(now - 7200)  # 2 hours
        assert "h ago" in result

    def test_days_ago(self):
        """Test formatting for days."""
        now = datetime.datetime.now().timestamp()
        result = format_relative_time(now - 172800)  # 2 days
        assert "d ago" in result

    def test_millisecond_timestamp(self):
        """Test handling of millisecond timestamps."""
        now = datetime.datetime.now().timestamp()
        ms_timestamp = int((now - 60) * 1000)  # 1 minute ago in ms
        result = format_relative_time(ms_timestamp)
        assert "m ago" in result or "s ago" in result

    def test_invalid_input(self):
        """Test handling of invalid input."""
        result = format_relative_time("invalid")
        assert result == "invalid"


class TestFormatDuration:
    """Tests for format_duration function."""

    def test_seconds(self):
        """Test formatting for seconds."""
        assert format_duration(45) == "45s"

    def test_minutes(self):
        """Test formatting for minutes."""
        result = format_duration(125)  # 2m 5s
        assert "2m" in result
        assert "5s" in result

    def test_hours(self):
        """Test formatting for hours."""
        result = format_duration(3725)  # 1h 2m
        assert "1h" in result
        assert "2m" in result

    def test_days(self):
        """Test formatting for days."""
        result = format_duration(90000)  # 1d 1h
        assert "1d" in result

    def test_zero(self):
        """Test zero duration."""
        assert format_duration(0) == "0s"

    def test_negative(self):
        """Test negative duration."""
        assert format_duration(-10) == "N/A"


class TestFormatDatetime:
    """Tests for format_datetime function."""

    def test_valid_timestamp(self):
        """Test formatting a valid timestamp."""
        # Use a known timestamp
        result = format_datetime(1703100000)
        assert "2023" in result or "2024" in result  # Depends on timezone

    def test_none_returns_never(self):
        """Test that None returns 'Never'."""
        assert format_datetime(None) == "Never"

    def test_zero_returns_never(self):
        """Test that 0 returns 'Never'."""
        assert format_datetime(0) == "Never"


class TestTruncateString:
    """Tests for truncate_string function."""

    def test_short_string_unchanged(self):
        """Test that short strings are not modified."""
        assert truncate_string("hello", 10) == "hello"

    def test_exact_length_unchanged(self):
        """Test that exact length strings are not modified."""
        assert truncate_string("hello", 5) == "hello"

    def test_long_string_truncated(self):
        """Test that long strings are truncated."""
        result = truncate_string("hello world", 8)
        assert len(result) == 8
        assert result.endswith("...")

    def test_custom_suffix(self):
        """Test custom suffix."""
        result = truncate_string("hello world", 9, suffix="~")
        assert result.endswith("~")
        assert len(result) == 9
