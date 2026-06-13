"""Tests for the grocery aggregator module."""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.models import Meal, Ingredient
from src.grocery_aggregator import aggregate_groceries, _categorize_ingredient


def _make_ingredient(name, qty="1", unit="cup", price=10.0, subs=None):
    """Helper to create test ingredients."""
    return Ingredient(
        name=name,
        quantity=qty,
        unit=unit,
        estimated_price_inr=price,
        substitutions=subs or [],
    )


def _make_meal(meal_type, dish_name, ingredients):
    """Helper to create test meals."""
    return Meal(
        meal_type=meal_type,
        dish_name=dish_name,
        cuisine="Indian",
        prep_time_minutes=20,
        ingredients=ingredients,
        instructions=["Step 1", "Step 2"],
    )


class TestCategorization:
    """Test ingredient category assignment."""

    def test_produce(self):
        assert _categorize_ingredient("onion") == "produce"
        assert _categorize_ingredient("Fresh Tomatoes") == "produce"

    def test_dairy(self):
        assert _categorize_ingredient("paneer") == "dairy"
        assert _categorize_ingredient("Full Cream Milk") == "dairy"

    def test_protein(self):
        assert _categorize_ingredient("chicken breast") == "protein"
        assert _categorize_ingredient("Toor Dal") == "protein"

    def test_grain(self):
        assert _categorize_ingredient("basmati rice") == "grain"
        assert _categorize_ingredient("Wheat Flour") == "grain"

    def test_spice(self):
        assert _categorize_ingredient("turmeric") == "spice"
        assert _categorize_ingredient("Garam Masala") == "spice"

    def test_unknown_defaults_to_other(self):
        assert _categorize_ingredient("unicorn tears") == "other"


class TestAggregation:
    """Test ingredient deduplication and aggregation."""

    def test_deduplication_merges_same_ingredient(self):
        """Same ingredient in two meals should merge into one entry."""
        meals = [
            _make_meal("breakfast", "Poha", [
                _make_ingredient("Onion", "1", "medium", 10),
            ]),
            _make_meal("lunch", "Dal Rice", [
                _make_ingredient("Onion", "2", "medium", 20),
            ]),
        ]
        grocery = aggregate_groceries(meals)
        onion_items = [g for g in grocery if g.name.lower() == "onion"]
        assert len(onion_items) == 1
        assert onion_items[0].estimated_price_inr == 30.0

    def test_different_ingredients_stay_separate(self):
        """Different ingredients should remain as separate entries."""
        meals = [
            _make_meal("breakfast", "Toast", [
                _make_ingredient("Bread", "4", "slices", 15),
                _make_ingredient("Butter", "1", "tbsp", 10),
            ]),
        ]
        grocery = aggregate_groceries(meals)
        assert len(grocery) == 2

    def test_case_insensitive_dedup(self):
        """Deduplication should be case-insensitive."""
        meals = [
            _make_meal("breakfast", "Dish A", [_make_ingredient("RICE", "1", "cup", 20)]),
            _make_meal("lunch", "Dish B", [_make_ingredient("rice", "2", "cups", 40)]),
        ]
        grocery = aggregate_groceries(meals)
        rice_items = [g for g in grocery if "rice" in g.name.lower()]
        assert len(rice_items) == 1
        assert rice_items[0].estimated_price_inr == 60.0

    def test_sorted_by_category(self):
        """Grocery list should be sorted by category."""
        meals = [
            _make_meal("lunch", "Mixed", [
                _make_ingredient("Turmeric", "1", "tsp", 5),      # spice
                _make_ingredient("Chicken", "500", "grams", 200),  # protein
                _make_ingredient("Onion", "2", "medium", 15),      # produce
            ]),
        ]
        grocery = aggregate_groceries(meals)
        categories = [g.category for g in grocery]
        # produce should come before protein, protein before spice
        assert categories.index("produce") < categories.index("protein")
        assert categories.index("protein") < categories.index("spice")

    def test_empty_meals_returns_empty_list(self):
        """No meals should return empty grocery list."""
        assert aggregate_groceries([]) == []
