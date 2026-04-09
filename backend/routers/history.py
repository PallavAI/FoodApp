from fastapi import APIRouter
from database import db
from models.schemas import MealHistoryEntry, MealHistoryCreate
from datetime import datetime, timezone

router = APIRouter()


@router.post("/history")
async def save_meal_history(entry: MealHistoryCreate):
    """Save a meal selection to history"""
    existing = await db.meal_history.find_one({
        "user_email": entry.user_email.lower(),
        "date": entry.date,
        "meal_type": entry.meal_type.lower(),
    })

    if existing:
        await db.meal_history.update_one(
            {"_id": existing["_id"]},
            {"$set": {
                "meal_id": entry.meal_id,
                "meal_name": entry.meal_name,
                "meal_image": entry.meal_image,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }},
        )
        return {"message": "History updated", "updated": True}

    history_entry = MealHistoryEntry(
        user_email=entry.user_email.lower(),
        meal_type=entry.meal_type.lower(),
        meal_id=entry.meal_id,
        meal_name=entry.meal_name,
        meal_image=entry.meal_image,
        date=entry.date,
    )

    doc = history_entry.model_dump()
    doc["created_at"] = doc["created_at"].isoformat()

    await db.meal_history.insert_one(doc)
    return {"message": "History saved", "created": True}


@router.get("/history/{user_email}")
async def get_meal_history(user_email: str, limit: int = 30):
    """Get meal history for a user, grouped by date"""
    entries = await db.meal_history.find(
        {"user_email": user_email.lower()}, {"_id": 0}
    ).sort("date", -1).limit(limit * 3).to_list(limit * 3)

    history_by_date = {}
    for entry in entries:
        date = entry["date"]
        if date not in history_by_date:
            history_by_date[date] = []
        history_by_date[date].append(entry)

    result = [
        {"date": date, "meals": meals}
        for date, meals in sorted(history_by_date.items(), reverse=True)
    ][:limit]

    return result
