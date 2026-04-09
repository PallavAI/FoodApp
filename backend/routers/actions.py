from fastapi import APIRouter
from database import db
from models.schemas import UserAction, UserActionCreate, SeenMealsRequest, UserPreferences
from utils.helpers import get_user_preferences
from datetime import datetime, timezone

router = APIRouter()


@router.post("/actions")
async def save_user_action(action: UserActionCreate):
    """Save a user action (like, skip, select) for personalization"""
    user_action = UserAction(
        user_email=action.user_email.lower(),
        action_type=action.action_type.lower(),
        meal_id=action.meal_id,
        meal_name=action.meal_name,
        meal_type=action.meal_type.lower(),
        cuisine=action.cuisine,
        base=action.base,
        complexity=action.complexity,
        day_of_week=datetime.now(timezone.utc).strftime("%A").lower(),
    )

    doc = user_action.model_dump()
    doc["timestamp"] = doc["timestamp"].isoformat()

    await db.user_actions.insert_one(doc)
    return {"message": "Action saved", "action_type": action.action_type}


@router.post("/seen")
async def track_seen_meals(request: SeenMealsRequest):
    """Track which meals a user has been shown"""
    user_email = request.user_email.lower()
    now = datetime.now(timezone.utc)

    for meal_id in request.meal_ids:
        await db.user_seen_meals.update_one(
            {"user_email": user_email, "meal_id": meal_id},
            {
                "$set": {"last_seen": now.isoformat()},
                "$inc": {"times_shown": 1},
                "$setOnInsert": {
                    "first_seen": now.isoformat(),
                    "user_email": user_email,
                    "meal_id": meal_id,
                },
            },
            upsert=True,
        )

    return {"message": f"Tracked {len(request.meal_ids)} meals as seen"}


@router.get("/actions/{user_email}/preferences", response_model=UserPreferences)
async def get_user_preferences_endpoint(user_email: str):
    """Get computed user preferences from their action history"""
    return await get_user_preferences(user_email)
