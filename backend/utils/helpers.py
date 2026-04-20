from pathlib import Path
from typing import Optional
from datetime import datetime, timezone
import re
from database import db, ROOT_DIR
from models.schemas import UserPreferences


async def get_member_by_user_id(user_id: str) -> Optional[dict]:
    member = await db.members.find_one({"user_id": user_id}, {"_id": 0})
    return member


def normalize_ingredient(raw: str) -> str:
    s = raw.strip().lower()
    s = re.sub(r'\s+', ' ', s)
    s = s.replace(' ', '_')
    return s


async def get_ingredient_universe() -> set:
    ingredients = set()
    async for meal in db.meals.find({"canonical_ingredients_array": {"$exists": True}}, {"_id": 0, "canonical_ingredients_array": 1}):
        for ing in meal.get("canonical_ingredients_array", []):
            ingredients.add(ing)
    return ingredients


def get_local_image_url(meal_id: str) -> Optional[str]:
    images_dir = ROOT_DIR / "static" / "images"
    for ext in ['.jpg', '.jpeg', '.png']:
        image_path = images_dir / f"{meal_id}{ext}"
        if image_path.exists():
            return f"/api/images/{meal_id}{ext}"
    return None


def apply_local_image_priority(meal: dict) -> dict:
    meal_id = meal.get("meal_id")
    if meal_id:
        local_url = get_local_image_url(meal_id)
        if local_url:
            meal["image_url"] = local_url
    return meal


async def get_user_preferences(user_email: str) -> UserPreferences:
    """Get computed user preferences from their action history."""
    actions = await db.user_actions.find(
        {"user_email": user_email.lower()}, {"_id": 0}
    ).to_list(1000)

    if not actions:
        return UserPreferences()

    cuisine_scores = {}
    base_scores = {}
    complexity_scores = {}
    liked_meals = set()
    selected_meals = set()
    skipped_meals = set()
    skip_counts = {}  # Hard skips (old "skip" actions)
    not_today_counts = {}  # Soft "not today" passes

    # Calculate 30-day cutoff for not_today
    from datetime import timedelta
    thirty_days_ago = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()

    for action in actions:
        action_type = action.get("action_type", "")
        cuisine = action.get("cuisine", "")
        base = action.get("base", "")
        complexity = action.get("complexity", "")
        meal_id = action.get("meal_id", "")
        timestamp = action.get("timestamp", "")

        if action_type == "select":
            weight = 3
            selected_meals.add(meal_id)
            liked_meals.add(meal_id)
            # Reset not_today count if user selects (eats) it
            not_today_counts.pop(meal_id, None)
        elif action_type == "like":
            weight = 2
            liked_meals.add(meal_id)
        elif action_type == "skip":
            weight = -1
            skipped_meals.add(meal_id)
            skip_counts[meal_id] = skip_counts.get(meal_id, 0) + 1
        elif action_type == "not_today":
            weight = 0
            # Only count not_today within last 30 days
            if timestamp >= thirty_days_ago:
                not_today_counts[meal_id] = not_today_counts.get(meal_id, 0) + 1
        else:
            weight = 0

        if cuisine:
            cuisine_scores[cuisine] = cuisine_scores.get(cuisine, 0) + weight
        if base:
            base_scores[base] = base_scores.get(base, 0) + weight
        if complexity:
            complexity_scores[complexity] = complexity_scores.get(complexity, 0) + weight

    preferred_cuisines = sorted(cuisine_scores.keys(), key=lambda x: cuisine_scores[x], reverse=True)[:3]
    preferred_bases = sorted(base_scores.keys(), key=lambda x: base_scores[x], reverse=True)[:2]
    preferred_complexity = sorted(complexity_scores.keys(), key=lambda x: complexity_scores[x], reverse=True)[:2]

    return UserPreferences(
        preferred_cuisines=preferred_cuisines,
        preferred_bases=preferred_bases,
        preferred_complexity=preferred_complexity,
        liked_meal_ids=list(liked_meals),
        selected_meal_ids=list(selected_meals),
        skipped_meal_ids=list(skipped_meals),
        skip_counts=skip_counts,
        not_today_counts=not_today_counts,
        total_actions=len(actions),
    )
