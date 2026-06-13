"""
History store: SQLite-backed persistence for meal plan history
and user preferences.

Uses parameterized queries throughout to prevent SQL injection.
The database file is created in the project root as meal_history.db.
"""

import json
import os
import sqlite3
from datetime import date, timedelta
from typing import Optional

from src.models import MealPlan, UserPreferences

_DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "meal_history.db")


def _get_connection() -> sqlite3.Connection:
    """Get a SQLite connection with row factory enabled."""
    conn = sqlite3.connect(_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Create the database tables if they don't exist."""
    conn = _get_connection()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS meal_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plan_date TEXT NOT NULL,
                day_type TEXT NOT NULL,
                meals_json TEXT NOT NULL,
                total_cost REAL NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS user_preferences (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_plan_date ON meal_history(plan_date);
        """)
        conn.commit()
    finally:
        conn.close()


def save_plan(plan: MealPlan) -> None:
    """
    Persist a generated meal plan to the database.

    Args:
        plan: Validated MealPlan to save.
    """
    conn = _get_connection()
    try:
        conn.execute(
            "INSERT INTO meal_history (plan_date, day_type, meals_json, total_cost) "
            "VALUES (?, ?, ?, ?)",
            (
                plan.date,
                plan.day_type,
                plan.model_dump_json(),
                plan.total_estimated_cost,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def get_recent_plans(days: int = 14) -> list[dict]:
    """
    Retrieve recent meal plan summaries for originality checking.

    Args:
        days: Number of days to look back. Default 14.

    Returns:
        List of dicts with 'date' and 'dishes' keys.
    """
    cutoff = (date.today() - timedelta(days=days)).isoformat()
    conn = _get_connection()
    try:
        rows = conn.execute(
            "SELECT plan_date, meals_json FROM meal_history "
            "WHERE plan_date >= ? ORDER BY plan_date DESC",
            (cutoff,),
        ).fetchall()

        results = []
        for row in rows:
            plan_data = json.loads(row["meals_json"])
            dishes = [meal["dish_name"] for meal in plan_data.get("meals", [])]
            results.append({"date": row["plan_date"], "dishes": dishes})

        return results
    finally:
        conn.close()


def save_preferences(prefs: UserPreferences) -> None:
    """Save user preferences as key-value pairs."""
    conn = _get_connection()
    try:
        for key, value in prefs.model_dump().items():
            conn.execute(
                "INSERT OR REPLACE INTO user_preferences (key, value) VALUES (?, ?)",
                (key, str(value)),
            )
        conn.commit()
    finally:
        conn.close()


def load_preferences() -> Optional[UserPreferences]:
    """Load user preferences from the database, if they exist."""
    conn = _get_connection()
    try:
        rows = conn.execute("SELECT key, value FROM user_preferences").fetchall()
        if not rows:
            return None

        raw = {row["key"]: row["value"] for row in rows}

        # Type-cast numeric fields
        if "household_size" in raw:
            raw["household_size"] = int(raw["household_size"])
        if "daily_budget_inr" in raw:
            raw["daily_budget_inr"] = float(raw["daily_budget_inr"])

        return UserPreferences(**raw)
    except Exception:
        return None
    finally:
        conn.close()
