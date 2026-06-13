"""
Pydantic models defining the data contracts for the entire application.
These schemas are used for:
  - Structured LLM output via Gemini's response_schema
  - Internal data passing between modules
  - Automatic validation of generated meal plans
"""

from __future__ import annotations
from datetime import date
from typing import Literal, Optional
from pydantic import BaseModel, Field


class DayContext(BaseModel):
    """Classification of a target date into a day type with effort/taste constraints."""
    day_type: Literal["weekday", "weekend", "festival", "occasion"]
    label: str = Field(description="Human-readable label, e.g. 'Diwali', 'regular weekday'")
    effort_level: str = Field(description="low / medium-high / high")
    max_prep_minutes: int = Field(description="Max prep time per meal in minutes")
    taste_direction: str = Field(description="Guidance for cuisine/taste style")


class UserPreferences(BaseModel):
    """User profile storing dietary and planning preferences."""
    dietary_restrictions: str = Field(default="none", description="e.g. vegetarian, vegan, jain, gluten-free")
    cuisine_preferences: str = Field(default="Indian, varied", description="Preferred cuisines")
    household_size: int = Field(default=2, ge=1, le=20, description="Number of people to cook for")
    skill_level: Literal["beginner", "intermediate", "advanced"] = Field(default="intermediate")
    daily_budget_inr: float = Field(default=500.0, ge=0, description="Budget cap for the day in INR")


class Ingredient(BaseModel):
    """A single ingredient with quantity, estimated price, and substitution options."""
    name: str = Field(description="Ingredient name")
    quantity: str = Field(description="Amount needed, e.g. '2 cups', '200g'")
    unit: str = Field(description="Unit of measurement, e.g. 'cups', 'grams', 'pieces'")
    estimated_price_inr: float = Field(description="Approximate cost in INR")
    substitutions: list[str] = Field(
        default_factory=list,
        description="2-3 alternative ingredients that can replace this one"
    )


class Meal(BaseModel):
    """A single meal (breakfast, lunch, or dinner) with full recipe details."""
    meal_type: Literal["breakfast", "lunch", "dinner"]
    dish_name: str = Field(description="Name of the dish")
    cuisine: str = Field(description="Cuisine type, e.g. 'North Indian', 'South Indian', 'Continental'")
    prep_time_minutes: int = Field(description="Estimated preparation + cooking time in minutes")
    ingredients: list[Ingredient] = Field(description="List of all ingredients needed")
    instructions: list[str] = Field(description="Step-by-step cooking instructions")


class GroceryItem(BaseModel):
    """An aggregated grocery list entry (post-deduplication across meals)."""
    name: str = Field(description="Ingredient name")
    total_quantity: str = Field(description="Combined quantity across all meals")
    category: str = Field(description="Grocery category: produce, dairy, spice, grain, protein, other")
    estimated_price_inr: float = Field(description="Total estimated cost in INR")


class MealPlan(BaseModel):
    """Complete meal plan for a single day — the primary output of the application."""
    date: str = Field(description="Target date in YYYY-MM-DD format")
    day_type: str = Field(description="Classified day type")
    effort_level: str = Field(description="Effort level for the day")
    meals: list[Meal] = Field(description="Exactly 3 meals: breakfast, lunch, dinner")
    grocery_list: list[GroceryItem] = Field(description="Aggregated grocery shopping list")
    total_estimated_cost: float = Field(description="Sum of all ingredient costs in INR")
    budget_feasible: bool = Field(description="Whether the plan fits within the user's budget")
    budget_notes: str = Field(description="Explanation of budget status, suggestions if over budget")
