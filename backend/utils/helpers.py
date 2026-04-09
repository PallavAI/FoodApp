from pathlib import Path
from typing import Optional
import re
from database import db, ROOT_DIR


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
