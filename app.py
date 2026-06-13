"""
Cooking To-Do List — AI Meal Planner
====================================
A Streamlit-based micro-app that generates personalized daily meal plans
using Gemini AI, with grocery lists, substitutions, and budget feasibility.

Run with: streamlit run app.py
"""

import streamlit as st
from datetime import date, timedelta
from src.models import UserPreferences
from src.day_classifier import classify_day
from src.context_builder import build_context
from src.meal_generator import generate_meal_plan
from src.grocery_aggregator import aggregate_groceries
from src.validators import check_budget_feasibility, check_originality
from src.history_store import init_db, save_plan, get_recent_plans, save_preferences, load_preferences

# ── Page config ──────────────────────────────────────────────
st.set_page_config(
    page_title="Cooking To-Do List",
    page_icon="🍳",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Initialize database ─────────────────────────────────────
init_db()

# ── Sidebar: User Preferences ───────────────────────────────
st.sidebar.title("👤 Your Preferences")
st.sidebar.markdown("Set your cooking profile once — it persists across sessions.")

# Load saved preferences or use defaults
saved_prefs = load_preferences()

dietary = st.sidebar.selectbox(
    "Dietary Restrictions",
    ["none", "vegetarian", "vegan", "eggetarian", "jain", "gluten-free", "lactose-free"],
    index=["none", "vegetarian", "vegan", "eggetarian", "jain", "gluten-free", "lactose-free"].index(
        saved_prefs.dietary_restrictions if saved_prefs else "none"
    ),
    help="Select your primary dietary restriction",
)

cuisine = st.sidebar.text_input(
    "Preferred Cuisines",
    value=saved_prefs.cuisine_preferences if saved_prefs else "Indian, varied",
    help="Comma-separated cuisine preferences, e.g. 'North Indian, South Indian, Continental'",
)

household_size = st.sidebar.slider(
    "Household Size",
    min_value=1,
    max_value=10,
    value=saved_prefs.household_size if saved_prefs else 2,
    help="Number of people to cook for",
)

skill_level = st.sidebar.selectbox(
    "Cooking Skill Level",
    ["beginner", "intermediate", "advanced"],
    index=["beginner", "intermediate", "advanced"].index(
        saved_prefs.skill_level if saved_prefs else "intermediate"
    ),
)

budget = st.sidebar.number_input(
    "Daily Budget (₹)",
    min_value=100,
    max_value=5000,
    value=int(saved_prefs.daily_budget_inr if saved_prefs else 500),
    step=50,
    help="Maximum budget for all meals combined",
)

# Build preferences object
user_prefs = UserPreferences(
    dietary_restrictions=dietary,
    cuisine_preferences=cuisine,
    household_size=household_size,
    skill_level=skill_level,
    daily_budget_inr=float(budget),
)

# Save preferences when changed
if st.sidebar.button("💾 Save Preferences"):
    save_preferences(user_prefs)
    st.sidebar.success("Preferences saved!")

# ── Main Area ────────────────────────────────────────────────
st.title("🍳 Cooking To-Do List")
st.markdown("*AI-powered meal planning — personalized to your day, taste, and budget.*")

# ── Date & Day Type Selection ────────────────────────────────
col_date, col_occasion = st.columns(2)

with col_date:
    target_date = st.date_input(
        "📅 Plan for date",
        value=date.today(),
        min_value=date.today() - timedelta(days=7),
        max_value=date.today() + timedelta(days=30),
    )

with col_occasion:
    occasion = st.text_input(
        "🎉 Special occasion? (optional)",
        placeholder="e.g. anniversary, birthday party, date night",
        help="Leave blank for auto-detection (weekday/weekend/festival)",
    )

# Classify the day
day_context = classify_day(target_date, user_override=occasion if occasion else None)

# Display day classification
day_emoji = {"weekday": "📋", "weekend": "🌤️", "festival": "🎊", "occasion": "🎉"}
st.info(
    f"{day_emoji.get(day_context.day_type, '📋')} **{day_context.label.title()}** "
    f"({day_context.day_type}) — Effort: {day_context.effort_level} | "
    f"Max prep: {day_context.max_prep_minutes} min | "
    f"Style: {day_context.taste_direction}"
)

# ── Generate Button ──────────────────────────────────────────
if st.button("🚀 Generate Meal Plan", type="primary", use_container_width=True):
    with st.spinner("🧑‍🍳 Crafting your perfect meal plan..."):
        try:
            # Step 1: Get recent history for originality
            recent_history = get_recent_plans(days=14)

            # Step 2: Build context prompt
            context_prompt = build_context(day_context, user_prefs, recent_history)

            # Step 3: Generate via Gemini
            meal_plan = generate_meal_plan(
                context_prompt=context_prompt,
                target_date=target_date.isoformat(),
                day_type=day_context.day_type,
                effort_level=day_context.effort_level,
            )

            # Step 4: Deterministic grocery aggregation (override LLM's list)
            meal_plan.grocery_list = aggregate_groceries(meal_plan.meals)
            meal_plan.total_estimated_cost = sum(
                g.estimated_price_inr for g in meal_plan.grocery_list
            )

            # Step 5: Validate budget
            feasible, budget_note = check_budget_feasibility(meal_plan, user_prefs.daily_budget_inr)
            meal_plan.budget_feasible = feasible
            meal_plan.budget_notes = budget_note

            # Step 6: Check originality
            overlap_score, repeated = check_originality(meal_plan, recent_history)

            # Step 7: Save to history
            save_plan(meal_plan)

            # Store in session state for display
            st.session_state["meal_plan"] = meal_plan
            st.session_state["overlap_score"] = overlap_score
            st.session_state["repeated_dishes"] = repeated

        except Exception as e:
            st.error(f"❌ Error generating meal plan: {str(e)}")
            st.stop()

# ── Display Results ──────────────────────────────────────────
if "meal_plan" in st.session_state:
    plan = st.session_state["meal_plan"]

    st.divider()

    # ── Budget & Originality Metrics ─────────────────────────
    met_col1, met_col2, met_col3 = st.columns(3)
    with met_col1:
        st.metric(
            "💰 Total Cost",
            f"₹{plan.total_estimated_cost:.0f}",
            delta=f"₹{user_prefs.daily_budget_inr - plan.total_estimated_cost:.0f} {'saved' if plan.budget_feasible else 'over'}",
            delta_color="normal" if plan.budget_feasible else "inverse",
        )
    with met_col2:
        st.metric(
            "✅ Budget Status",
            "Within Budget" if plan.budget_feasible else "Over Budget",
        )
    with met_col3:
        originality = 1 - st.session_state.get("overlap_score", 0)
        st.metric("🆕 Originality", f"{originality:.0%}")
        if st.session_state.get("repeated_dishes"):
            st.caption(f"Repeated: {', '.join(st.session_state['repeated_dishes'])}")

    if not plan.budget_feasible:
        st.warning(f"💡 {plan.budget_notes}")

    st.divider()

    # ── Meal Cards ───────────────────────────────────────────
    st.subheader("🍽️ Your Meal Plan")
    meal_cols = st.columns(3)
    meal_emojis = {"breakfast": "🌅", "lunch": "☀️", "dinner": "🌙"}

    for col, meal in zip(meal_cols, plan.meals):
        with col:
            emoji = meal_emojis.get(meal.meal_type, "🍽️")
            st.markdown(f"### {emoji} {meal.meal_type.title()}")
            st.markdown(f"**{meal.dish_name}**")
            st.caption(f"{meal.cuisine} · {meal.prep_time_minutes} min")

            # Instructions
            with st.expander("📝 Instructions"):
                for i, step in enumerate(meal.instructions, 1):
                    st.markdown(f"{i}. {step}")

            # Ingredients with substitutions
            with st.expander("🥘 Ingredients & Substitutions"):
                for ing in meal.ingredients:
                    st.markdown(
                        f"**{ing.name}** — {ing.quantity} {ing.unit} "
                        f"(~₹{ing.estimated_price_inr:.0f})"
                    )
                    if ing.substitutions:
                        st.caption(f"  ↳ Swap with: {', '.join(ing.substitutions)}")

    st.divider()

    # ── Grocery List Table ───────────────────────────────────
    st.subheader("🛒 Grocery List")

    # Group by category
    categories = {}
    for item in plan.grocery_list:
        categories.setdefault(item.category.title(), []).append(item)

    for category, items in categories.items():
        st.markdown(f"**{category}**")
        grocery_data = [
            {
                "Item": item.name,
                "Quantity": item.total_quantity,
                "Est. Cost (₹)": f"₹{item.estimated_price_inr:.0f}",
            }
            for item in items
        ]
        st.table(grocery_data)
