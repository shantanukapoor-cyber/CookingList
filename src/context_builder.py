"""
Context builder: assembles the full LLM prompt from day context,
user preferences, and recent meal history.

This is a pure function with no side effects — easy to test and debug.
"""

from src.models import DayContext, UserPreferences


def build_context(
    day_context: DayContext,
    user_prefs: UserPreferences,
    recent_history: list[dict],
) -> str:
    """
    Build the complete prompt string for meal plan generation.

    Args:
        day_context: Classified day with effort/taste constraints.
        user_prefs: User dietary and planning preferences.
        recent_history: List of recent meal plan summaries (last 14 days)
                        for originality enforcement.

    Returns:
        Fully assembled prompt string ready for LLM consumption.
    """
    # Format recent history as a concise list for the LLM
    if recent_history:
        history_lines = []
        for entry in recent_history:
            meals_str = ", ".join(entry.get("dishes", []))
            history_lines.append(f"  - {entry.get('date', 'unknown')}: {meals_str}")
        history_block = "\n".join(history_lines)
    else:
        history_block = "  No recent history — feel free to suggest anything."

    prompt = f"""Generate a complete daily meal plan with the following constraints:

DATE & DAY TYPE:
  - Date: {day_context.label} ({day_context.day_type})
  - Effort level: {day_context.effort_level}
  - Max prep time per meal: {day_context.max_prep_minutes} minutes
  - Taste direction: {day_context.taste_direction}

USER PREFERENCES:
  - Dietary restrictions: {user_prefs.dietary_restrictions}
  - Preferred cuisines: {user_prefs.cuisine_preferences}
  - Household size: {user_prefs.household_size} people
  - Cooking skill level: {user_prefs.skill_level}
  - Daily budget: ₹{user_prefs.daily_budget_inr}

RECENT MEALS (avoid repeating these — generate something original):
{history_block}

REQUIREMENTS:
  1. Generate exactly 3 meals: breakfast, lunch, and dinner.
  2. Each meal must include a dish name, cuisine type, prep time, 
     full ingredient list with quantities and estimated prices in INR, 
     and step-by-step cooking instructions.
  3. Each ingredient must have 2-3 substitution options.
  4. Generate an aggregated grocery list (deduplicated across all meals)
     with category labels (produce, dairy, spice, grain, protein, other).
  5. Calculate the total estimated cost and determine if the plan is 
     within the ₹{user_prefs.daily_budget_inr} budget.
  6. If over budget, provide specific suggestions to reduce cost in budget_notes.
  7. Prep time for each meal must not exceed {day_context.max_prep_minutes} minutes.
  8. Ensure variety — do not repeat dishes from the recent meals list above."""

    return prompt
