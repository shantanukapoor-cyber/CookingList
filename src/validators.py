"""
Validators: budget feasibility check and originality scoring.

These are deterministic checks that run AFTER LLM generation
to validate and annotate the meal plan.
"""

from src.models import MealPlan


def check_budget_feasibility(
    plan: MealPlan,
    budget_cap: float,
) -> tuple[bool, str]:
    """
    Check if the meal plan's total cost fits within the budget.

    Args:
        plan: Generated MealPlan with cost estimates.
        budget_cap: User's daily budget in INR.

    Returns:
        Tuple of (is_feasible: bool, explanation: str).
    """
    total = plan.total_estimated_cost

    if total <= budget_cap:
        savings = budget_cap - total
        return True, (
            f"Plan is within budget. "
            f"Estimated cost: ₹{total:.0f} / ₹{budget_cap:.0f} "
            f"(₹{savings:.0f} under budget)."
        )

    overage = total - budget_cap
    # Identify the most expensive meal for actionable advice
    most_expensive = max(
        plan.meals,
        key=lambda m: sum(i.estimated_price_inr for i in m.ingredients),
    )
    expensive_cost = sum(i.estimated_price_inr for i in most_expensive.ingredients)

    return False, (
        f"Plan exceeds budget by ₹{overage:.0f}. "
        f"Estimated cost: ₹{total:.0f} / ₹{budget_cap:.0f}. "
        f"Consider simplifying {most_expensive.meal_type} "
        f"({most_expensive.dish_name}: ₹{expensive_cost:.0f}) "
        f"or using cheaper substitutions."
    )


def check_originality(
    plan: MealPlan,
    recent_history: list[dict],
) -> tuple[float, list[str]]:
    """
    Score how original the generated plan is relative to recent history.

    Uses simple dish name overlap as a heuristic.
    Score: 0.0 = completely original, 1.0 = fully duplicated.

    Args:
        plan: Generated MealPlan to check.
        recent_history: List of dicts with 'dishes' key (list of dish names).

    Returns:
        Tuple of (overlap_score: float, repeated_dishes: list[str]).
    """
    if not recent_history:
        return 0.0, []

    # Collect all recent dish names (lowercased for comparison)
    recent_dishes = set()
    for entry in recent_history:
        for dish in entry.get("dishes", []):
            recent_dishes.add(dish.lower().strip())

    # Check current plan's dishes against history
    current_dishes = [meal.dish_name.lower().strip() for meal in plan.meals]
    repeated = [
        dish for dish in current_dishes if dish in recent_dishes
    ]

    overlap_score = len(repeated) / len(current_dishes) if current_dishes else 0.0

    return overlap_score, [d.title() for d in repeated]
