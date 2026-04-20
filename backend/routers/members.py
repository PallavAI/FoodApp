from fastapi import APIRouter, HTTPException, Request
from database import db
from utils.helpers import normalize_ingredient, get_ingredient_universe
from datetime import datetime, timezone
import uuid

router = APIRouter()

MAX_DISLIKES_PER_MEMBER = 5


@router.get("/member/by-email/{email}")
async def get_member_by_email(email: str):
    """Get member data by user email."""
    user = await db.users.find_one({"email": email.lower()}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    member = await db.members.find_one({"user_id": user["id"]}, {"_id": 0})
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    member["created_at"] = str(member.get("created_at", ""))
    member["updated_at"] = str(member.get("updated_at", ""))
    return {"success": True, "member": member}


@router.post("/member/{member_id}/profile")
async def save_member_profile(member_id: str, request: Request):
    """Save onboarding profile preferences for a member."""
    body = await request.json()

    member = await db.members.find_one({"id": member_id}, {"_id": 0})
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    update = {"updated_at": datetime.now(timezone.utc)}

    if "dietary_type" in body:
        valid = {"VEGAN", "VEGETARIAN", "EGGETARIAN", "NON_VEG"}
        if body["dietary_type"] in valid:
            update["dietary_type"] = body["dietary_type"]

    # New V2 profile fields
    if "age_group_v2" in body:
        valid = {"under_25", "25_35", "35_45", "45_plus"}
        if body["age_group_v2"] in valid:
            update["age_group_v2"] = body["age_group_v2"]

    if "food_goal" in body:
        valid = {"stay_light", "balanced_homestyle", "mix_healthy_fun", "fitness_focused", "watch_sugar"}
        if body["food_goal"] in valid:
            update["food_goal"] = body["food_goal"]

    if "base_preference" in body:
        valid = {"roti", "rice", "balanced"}
        if body["base_preference"] in valid:
            update["base_preference"] = body["base_preference"]

    if "dinner_style" in body:
        valid = {"light", "balanced", "balanced_indulge", "variety_heavy"}
        if body["dinner_style"] in valid:
            update["dinner_style"] = body["dinner_style"]

    # Keep old fields for backward compat
    if "food_relationship" in body:
        update["food_relationship"] = body["food_relationship"]
    if "preferred_cuisines" in body and isinstance(body["preferred_cuisines"], list):
        update["preferred_cuisines"] = body["preferred_cuisines"][:10]

    update["preferences_completed"] = True

    await db.members.update_one({"id": member_id}, {"$set": update})

    return {"success": True, "message": "Profile saved"}


@router.post("/member/{member_id}/dislikes")
async def add_member_dislike(member_id: str, request: Request):
    """Add an ingredient dislike for a member."""
    body = await request.json()
    raw_ingredient = body.get("ingredient", "")

    if not raw_ingredient or not raw_ingredient.strip():
        return {"success": False, "error": "MISSING_INGREDIENT", "message": "Ingredient is required"}

    member = await db.members.find_one({"id": member_id}, {"_id": 0, "id": 1})
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    ingredient = normalize_ingredient(raw_ingredient)

    universe = await get_ingredient_universe()
    if ingredient not in universe:
        return {
            "success": False,
            "error": "INVALID_INGREDIENT",
            "message": f"'{ingredient}' is not a recognized ingredient",
            "valid_ingredients": sorted(universe),
        }

    existing = await db.member_dislikes.find_one({"member_id": member_id, "ingredient": ingredient})
    if existing:
        return {"success": False, "error": "DUPLICATE_DISLIKE", "message": f"'{ingredient}' is already disliked"}

    current_count = await db.member_dislikes.count_documents({"member_id": member_id})
    if current_count >= MAX_DISLIKES_PER_MEMBER:
        return {
            "success": False,
            "error": "MAX_DISLIKES_EXCEEDED",
            "message": f"Maximum {MAX_DISLIKES_PER_MEMBER} dislikes allowed per member",
        }

    dislike = {
        "id": str(uuid.uuid4()),
        "member_id": member_id,
        "ingredient": ingredient,
        "created_at": datetime.now(timezone.utc),
    }
    await db.member_dislikes.insert_one(dislike)
    del dislike["_id"]

    return {"success": True, "data": {
        "id": dislike["id"],
        "member_id": dislike["member_id"],
        "ingredient": dislike["ingredient"],
        "created_at": str(dislike["created_at"]),
    }}


@router.delete("/member/{member_id}/dislikes/{ingredient}")
async def remove_member_dislike(member_id: str, ingredient: str):
    """Remove an ingredient dislike for a member."""
    member = await db.members.find_one({"id": member_id}, {"_id": 0, "id": 1})
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    normalized = normalize_ingredient(ingredient)

    result = await db.member_dislikes.delete_one({"member_id": member_id, "ingredient": normalized})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail=f"Dislike '{normalized}' not found for this member")

    return {"success": True, "message": f"Removed dislike for '{normalized}'"}


@router.get("/member/{member_id}/dislikes")
async def get_member_dislikes(member_id: str):
    """Get all ingredient dislikes for a member."""
    member = await db.members.find_one({"id": member_id}, {"_id": 0, "id": 1})
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    dislikes = await db.member_dislikes.find(
        {"member_id": member_id}, {"_id": 0}
    ).sort("created_at", 1).to_list(MAX_DISLIKES_PER_MEMBER)

    return {
        "success": True,
        "member_id": member_id,
        "count": len(dislikes),
        "max_allowed": MAX_DISLIKES_PER_MEMBER,
        "dislikes": [{"id": d["id"], "ingredient": d["ingredient"], "created_at": str(d["created_at"])} for d in dislikes],
    }
