"""
Grocery aggregator: deterministic post-processing to deduplicate
and categorize ingredients across all meals.

This runs AFTER LLM generation as a validation/cleanup step.
The LLM also generates a grocery_list, but this module provides
a deterministic, reliable alternative.
"""

from collections import defaultdict
from src.models import Meal, GroceryItem


# Keyword-based category mapping
_CATEGORY_KEYWORDS = {
    "produce": [
        "onion", "tomato", "potato", "garlic", "ginger", "chili", "pepper",
        "carrot", "beans", "peas", "spinach", "coriander", "cilantro", "mint",
        "lemon", "lime", "cucumber", "cabbage", "cauliflower", "broccoli",
        "capsicum", "mushroom", "lettuce", "avocado", "banana", "apple",
        "mango", "coconut", "curry leaves", "drumstick", "okra", "eggplant",
        "brinjal", "beetroot", "radish", "gourd", "pumpkin", "zucchini",
        "spring onion", "green chili", "methi", "palak",
    ],
    "dairy": [
        "milk", "curd", "yogurt", "paneer", "cheese", "butter", "ghee",
        "cream", "buttermilk", "whey", "cottage cheese", "mozzarella",
    ],
    "protein": [
        "chicken", "mutton", "lamb", "fish", "egg", "prawn", "shrimp",
        "tofu", "soya", "dal", "lentil", "chana", "rajma", "moong",
        "masoor", "toor", "urad", "chickpea",
    ],
    "grain": [
        "rice", "wheat", "flour", "atta", "maida", "bread", "roti", "naan",
        "pasta", "noodles", "oats", "semolina", "suji", "rava", "poha",
        "vermicelli", "quinoa", "millet", "bajra", "jowar", "ragi",
        "besan", "cornflour",
    ],
    "spice": [
        "turmeric", "cumin", "coriander powder", "chili powder", "garam masala",
        "mustard seeds", "fennel", "cardamom", "cinnamon", "clove", "bay leaf",
        "asafoetida", "hing", "saffron", "nutmeg", "pepper", "paprika",
        "oregano", "basil", "thyme", "rosemary", "salt", "black pepper",
        "red chili", "kasuri methi", "amchur", "chaat masala",
    ],
}


def _categorize_ingredient(name: str) -> str:
    """Assign a grocery category based on ingredient name keywords."""
    name_lower = name.lower()
    for category, keywords in _CATEGORY_KEYWORDS.items():
        for keyword in keywords:
            if keyword in name_lower:
                return category
    return "other"


def aggregate_groceries(meals: list[Meal]) -> list[GroceryItem]:
    """
    Flatten, deduplicate, and categorize ingredients across all meals.

    Args:
        meals: List of Meal objects (typically 3: breakfast, lunch, dinner).

    Returns:
        Deduplicated list of GroceryItem objects sorted by category.
    """
    # Accumulate by lowercase ingredient name
    aggregated: dict[str, dict] = defaultdict(
        lambda: {"quantities": [], "total_price": 0.0}
    )

    for meal in meals:
        for ing in meal.ingredients:
            key = ing.name.lower().strip()
            aggregated[key]["quantities"].append(f"{ing.quantity} {ing.unit}")
            aggregated[key]["total_price"] += ing.estimated_price_inr

    # Build GroceryItem list
    grocery_list = []
    for name, data in aggregated.items():
        # Combine quantities into a readable string
        if len(data["quantities"]) == 1:
            total_qty = data["quantities"][0]
        else:
            total_qty = " + ".join(data["quantities"])

        grocery_list.append(
            GroceryItem(
                name=name.title(),
                total_quantity=total_qty,
                category=_categorize_ingredient(name),
                estimated_price_inr=round(data["total_price"], 2),
            )
        )

    # Sort by category for organized shopping
    category_order = ["produce", "protein", "dairy", "grain", "spice", "other"]
    grocery_list.sort(key=lambda g: (
        category_order.index(g.category) if g.category in category_order else 99,
        g.name,
    ))

    return grocery_list
