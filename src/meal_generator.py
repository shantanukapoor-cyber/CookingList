"""
Meal generator: calls Gemini via the google-genai SDK to produce
a structured MealPlan using Pydantic response schemas.

Single LLM call — no generate-check-regenerate loop.
Originality is enforced upfront via the context prompt.
"""

import os
from google import genai
from dotenv import load_dotenv

from src.models import MealPlan

# Load environment variables
load_dotenv()


def _get_client() -> genai.Client:
    """Initialize the Gemini client with the API key from environment."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY not found in environment. "
            "Copy .env.example to .env and add your key."
        )
    return genai.Client(api_key=api_key)


def generate_meal_plan(
    context_prompt: str,
    target_date: str,
    day_type: str,
    effort_level: str,
    model_name: str = "gemini-3.1-flash-lite",
) -> MealPlan:
    """
    Generate a structured meal plan via Gemini.

    Args:
        context_prompt: Fully assembled prompt from context_builder.
        target_date: Date string (YYYY-MM-DD) for the plan.
        day_type: Classified day type.
        effort_level: Effort level string.
        model_name: Gemini model to use. Defaults to gemini-3.1-flash-lite.

    Returns:
        Validated MealPlan Pydantic object.
    """
    client = _get_client()

    response = client.models.generate_content(
        model=model_name,
        contents=context_prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": MealPlan,
        },
    )

    # Parse the structured response into a MealPlan object
    meal_plan = MealPlan.model_validate_json(response.text)

    # Ensure metadata fields are set correctly
    meal_plan.date = target_date
    meal_plan.day_type = day_type
    meal_plan.effort_level = effort_level

    return meal_plan
