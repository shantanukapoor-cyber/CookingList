"""Tests for the validators module."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.models import MealPlan, Meal, Ingredient, GroceryItem
from src.validators import check_budget_feasibility, check_originality


def _make_plan(total_cost, dish_names=None):
    """Helper to create a test MealPlan."""
    dish_names = dish_names or ["Poha", "Dal Rice", "Roti Sabzi"]
    meals = []
    per_meal_cost = total_cost / 3

    for i, (mtype, dname) in enumerate(
        zip(["breakfast", "lunch", "dinner"], dish_names)
    ):
        meals.append(Meal(
            meal_type=mtype,
            dish_name=dname,
            cuisine="Indian",
            prep_time_minutes=20,
            ingredients=[
                Ingredient(
                    name=f"Ingredient {i}",
                    quantity="1",
                    unit="cup",
                    estimated_price_inr=per_meal_cost,
                    substitutions=["alt1", "alt2"],
                )
            ],
            instructions=["Cook it"],
        ))

    return MealPlan(
        date="2026-06-15",
        day_type="weekday",
        effort_level="low",
        meals=meals,
        grocery_list=[],
        total_estimated_cost=total_cost,
        budget_feasible=True,
        budget_notes="",
    )


class TestBudgetFeasibility:
    """Test budget checking logic."""

    def test_under_budget(self):
        plan = _make_plan(total_cost=300)
        feasible, notes = check_budget_feasibility(plan, budget_cap=500)
        assert feasible is True
        assert "within budget" in notes.lower()

    def test_exactly_at_budget(self):
        plan = _make_plan(total_cost=500)
        feasible, notes = check_budget_feasibility(plan, budget_cap=500)
        assert feasible is True

    def test_over_budget(self):
        plan = _make_plan(total_cost=800)
        feasible, notes = check_budget_feasibility(plan, budget_cap=500)
        assert feasible is False
        assert "exceeds" in notes.lower()

    def test_over_budget_identifies_expensive_meal(self):
        plan = _make_plan(total_cost=900)
        feasible, notes = check_budget_feasibility(plan, budget_cap=500)
        assert feasible is False
        assert "simplifying" in notes.lower() or "Consider" in notes


class TestOriginality:
    """Test originality scoring against recent history."""

    def test_no_history_returns_zero(self):
        plan = _make_plan(300)
        score, repeated = check_originality(plan, [])
        assert score == 0.0
        assert repeated == []

    def test_fully_original(self):
        plan = _make_plan(300, ["Dosa", "Biryani", "Pasta"])
        history = [{"date": "2026-06-14", "dishes": ["Poha", "Dal Rice", "Roti"]}]
        score, repeated = check_originality(plan, history)
        assert score == 0.0
        assert repeated == []

    def test_one_repeat(self):
        plan = _make_plan(300, ["Poha", "Biryani", "Pasta"])
        history = [{"date": "2026-06-14", "dishes": ["Poha", "Dal Rice", "Roti"]}]
        score, repeated = check_originality(plan, history)
        assert score == 1 / 3
        assert "Poha" in repeated

    def test_all_repeated(self):
        plan = _make_plan(300, ["Poha", "Dal Rice", "Roti Sabzi"])
        history = [
            {"date": "2026-06-14", "dishes": ["Poha", "Dal Rice", "Roti Sabzi"]}
        ]
        score, repeated = check_originality(plan, history)
        assert score == 1.0
        assert len(repeated) == 3

    def test_case_insensitive(self):
        plan = _make_plan(300, ["POHA", "biryani", "Pasta"])
        history = [{"date": "2026-06-14", "dishes": ["poha", "BIRYANI", "pasta"]}]
        score, repeated = check_originality(plan, history)
        assert score == 1.0
