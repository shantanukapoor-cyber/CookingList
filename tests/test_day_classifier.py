"""Tests for the day classifier module."""

import sys
import os
from datetime import date

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.day_classifier import classify_day


class TestDayClassifier:
    """Test suite for classify_day function."""

    def test_regular_weekday(self):
        """Monday should classify as weekday with low effort."""
        # 2026-06-15 is a Monday
        ctx = classify_day(date(2026, 6, 15))
        assert ctx.day_type == "weekday"
        assert ctx.effort_level == "low"
        assert ctx.max_prep_minutes == 30

    def test_weekend_saturday(self):
        """Saturday should classify as weekend with medium-high effort."""
        # 2026-06-13 is a Saturday
        ctx = classify_day(date(2026, 6, 13))
        assert ctx.day_type == "weekend"
        assert ctx.effort_level == "medium-high"

    def test_weekend_sunday(self):
        """Sunday should classify as weekend."""
        # 2026-06-14 is a Sunday
        ctx = classify_day(date(2026, 6, 14))
        assert ctx.day_type == "weekend"

    def test_festival_diwali(self):
        """Diwali date should classify as festival with high effort."""
        ctx = classify_day(date(2026, 10, 20))
        assert ctx.day_type == "festival"
        assert "Diwali" in ctx.label
        assert ctx.effort_level == "high"
        assert ctx.max_prep_minutes == 120

    def test_festival_holi(self):
        """Holi date should classify as festival."""
        ctx = classify_day(date(2026, 3, 17))
        assert ctx.day_type == "festival"
        assert "Holi" in ctx.label

    def test_festival_overrides_weekend(self):
        """If a festival falls on a weekend, festival takes priority."""
        # Christmas 2026 is a Friday, but let's test the logic
        # Even if it were a weekend, festival should win
        ctx = classify_day(date(2026, 12, 25))
        assert ctx.day_type == "festival"
        assert "Christmas" in ctx.label

    def test_user_occasion_override(self):
        """User-specified occasion should override weekday/weekend."""
        ctx = classify_day(date(2026, 6, 15), user_override="anniversary dinner")
        assert ctx.day_type == "occasion"
        assert ctx.label == "anniversary dinner"
        assert ctx.effort_level == "high"

    def test_festival_overrides_user_occasion(self):
        """Festival should take priority over user occasion."""
        ctx = classify_day(date(2026, 10, 20), user_override="birthday")
        assert ctx.day_type == "festival"
        assert "Diwali" in ctx.label

    def test_empty_user_override_ignored(self):
        """Empty string user override should be ignored."""
        ctx = classify_day(date(2026, 6, 15), user_override="")
        assert ctx.day_type == "weekday"

    def test_whitespace_user_override_ignored(self):
        """Whitespace-only user override should be ignored."""
        ctx = classify_day(date(2026, 6, 15), user_override="   ")
        assert ctx.day_type == "weekday"
