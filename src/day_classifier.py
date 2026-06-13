"""
Day classifier: determines the day type and effort constraints for a given date.

Priority order:
  1. Festival (from festivals.json)
  2. User override (occasion like anniversary, birthday)
  3. Weekend (Saturday/Sunday)
  4. Weekday (default)
"""

import json
import os
from datetime import date
from typing import Optional

from src.models import DayContext

# Resolve paths relative to project root
_CONFIG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "config")


def _load_json(filename: str) -> dict:
    """Load a JSON config file from the config directory."""
    filepath = os.path.join(_CONFIG_DIR, filename)
    with open(filepath, "r") as f:
        return json.load(f)


def classify_day(
    target_date: date,
    user_override: Optional[str] = None
) -> DayContext:
    """
    Classify a date into a day type with effort/taste constraints.

    Args:
        target_date: The date to classify.
        user_override: Optional occasion label (e.g. "anniversary", "birthday party").

    Returns:
        DayContext with day_type, label, effort_level, max_prep_minutes, taste_direction.
    """
    festivals = _load_json("festivals.json")
    effort_map = _load_json("effort_map.json")

    date_str = target_date.isoformat()

    # Priority 1: Check if date is a festival
    if date_str in festivals:
        config = effort_map["festival"]
        return DayContext(
            day_type="festival",
            label=festivals[date_str],
            effort_level=config["effort_level"],
            max_prep_minutes=config["max_prep_minutes"],
            taste_direction=config["taste_direction"],
        )

    # Priority 2: User-specified occasion
    if user_override and user_override.strip():
        config = effort_map["occasion"]
        return DayContext(
            day_type="occasion",
            label=user_override.strip(),
            effort_level=config["effort_level"],
            max_prep_minutes=config["max_prep_minutes"],
            taste_direction=config["taste_direction"],
        )

    # Priority 3: Weekend (Saturday=5, Sunday=6)
    if target_date.weekday() >= 5:
        config = effort_map["weekend"]
        return DayContext(
            day_type="weekend",
            label="weekend",
            effort_level=config["effort_level"],
            max_prep_minutes=config["max_prep_minutes"],
            taste_direction=config["taste_direction"],
        )

    # Priority 4: Regular weekday
    config = effort_map["weekday"]
    return DayContext(
        day_type="weekday",
        label="regular weekday",
        effort_level=config["effort_level"],
        max_prep_minutes=config["max_prep_minutes"],
        taste_direction=config["taste_direction"],
    )
