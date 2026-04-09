from fastapi import APIRouter, HTTPException
from database import db
from models.schemas import ML_CONFIG, RecommendationLog
from datetime import datetime, timezone

router = APIRouter()


@router.get("/ml/status")
async def get_ml_status():
    """Get current ML system status and readiness"""
    users_with_actions = await db.user_actions.distinct("user_email")
    total_users = len(users_with_actions)

    total_actions = await db.user_actions.count_documents({})

    config = ML_CONFIG

    ml_ready = (
        total_users >= config.min_total_users_for_ml
        and total_actions >= config.min_total_users_for_ml * config.min_user_actions_for_ml
    )

    return {
        "ml_enabled": config.ml_enabled,
        "ml_ready": ml_ready,
        "current_engine": "rules",
        "stats": {
            "total_users": total_users,
            "total_actions": total_actions,
            "avg_actions_per_user": round(total_actions / max(total_users, 1), 1),
        },
        "thresholds": {
            "min_users_needed": config.min_total_users_for_ml,
            "min_actions_per_user": config.min_user_actions_for_ml,
            "confidence_threshold": config.ml_confidence_threshold,
        },
        "progress": {
            "users_progress": f"{total_users}/{config.min_total_users_for_ml}",
            "users_percentage": min(100, round(total_users / config.min_total_users_for_ml * 100, 1)),
        },
    }


@router.get("/ml/user/{user_email}/profile")
async def get_user_taste_profile(user_email: str):
    """Get or compute a user's taste profile for ML"""
    user_email = user_email.lower()

    actions = await db.user_actions.find(
        {"user_email": user_email}, {"_id": 0}
    ).to_list(1000)

    if not actions:
        return {
            "user_email": user_email,
            "has_profile": False,
            "message": "No actions found - profile cannot be computed",
        }

    cuisine_scores = {}
    base_scores = {}
    complexity_scores = {}
    meal_scores = {}
    weekday_patterns = {}

    for action in actions:
        action_type = action.get("action_type", "")
        cuisine = action.get("cuisine", "")
        base = action.get("base", "")
        complexity = action.get("complexity", "")
        meal_id = action.get("meal_id", "")
        day = action.get("day_of_week", "")

        if action_type == "select":
            weight = 3.0
        elif action_type == "like":
            weight = 2.0
        elif action_type == "skip":
            weight = -1.0
        else:
            weight = 0

        if cuisine:
            cuisine_scores[cuisine] = cuisine_scores.get(cuisine, 0) + weight
        if base:
            base_scores[base] = base_scores.get(base, 0) + weight
        if complexity:
            complexity_scores[complexity] = complexity_scores.get(complexity, 0) + weight
        if meal_id:
            meal_scores[meal_id] = meal_scores.get(meal_id, 0) + weight

        if day and cuisine:
            if day not in weekday_patterns:
                weekday_patterns[day] = {}
            weekday_patterns[day][cuisine] = weekday_patterns[day].get(cuisine, 0) + weight

    def normalize(scores):
        if not scores:
            return {}
        max_score = max(abs(v) for v in scores.values()) or 1
        return {k: round((v / max_score + 1) / 2, 3) for k, v in scores.items()}

    return {
        "user_email": user_email,
        "has_profile": True,
        "total_actions": len(actions),
        "profile": {
            "cuisine_preferences": normalize(cuisine_scores),
            "base_preferences": normalize(base_scores),
            "complexity_preferences": normalize(complexity_scores),
            "top_meals": dict(sorted(meal_scores.items(), key=lambda x: x[1], reverse=True)[:10]),
            "bottom_meals": dict(sorted(meal_scores.items(), key=lambda x: x[1])[:5]),
            "weekday_patterns": weekday_patterns,
        },
        "ml_ready": len(actions) >= ML_CONFIG.min_user_actions_for_ml,
    }


@router.get("/ml/meals/popularity")
async def get_meal_popularity():
    """Get global meal popularity stats (for cold-start recommendations)"""
    pipeline = [
        {
            "$group": {
                "_id": "$meal_id",
                "meal_name": {"$first": "$meal_name"},
                "total_actions": {"$sum": 1},
                "likes": {"$sum": {"$cond": [{"$eq": ["$action_type", "like"]}, 1, 0]}},
                "selects": {"$sum": {"$cond": [{"$eq": ["$action_type", "select"]}, 1, 0]}},
                "skips": {"$sum": {"$cond": [{"$eq": ["$action_type", "skip"]}, 1, 0]}},
            }
        },
        {
            "$project": {
                "meal_id": "$_id",
                "meal_name": 1,
                "total_actions": 1,
                "likes": 1,
                "selects": 1,
                "skips": 1,
                "like_rate": {"$cond": [{"$gt": ["$total_actions", 0]}, {"$divide": ["$likes", "$total_actions"]}, 0]},
                "select_rate": {"$cond": [{"$gt": ["$total_actions", 0]}, {"$divide": ["$selects", "$total_actions"]}, 0]},
                "skip_rate": {"$cond": [{"$gt": ["$total_actions", 0]}, {"$divide": ["$skips", "$total_actions"]}, 0]},
                "score": {"$add": [{"$multiply": ["$selects", 3]}, {"$multiply": ["$likes", 2]}, {"$multiply": ["$skips", -1]}]},
            }
        },
        {"$sort": {"score": -1}},
    ]

    results = await db.user_actions.aggregate(pipeline).to_list(100)

    return {
        "total_meals_with_data": len(results),
        "top_meals": results[:10],
        "bottom_meals": results[-5:] if len(results) > 5 else [],
        "message": "Use top_meals for cold-start recommendations (new users)",
    }


@router.post("/ml/log")
async def log_recommendation(
    user_email: str,
    meal_id: str,
    meal_type: str,
    source: str = "rules",
    score: float = 0,
    confidence: float = 1.0,
    position: int = 1,
):
    """Log a recommendation event for A/B testing and ML training"""
    log_entry = RecommendationLog(
        user_email=user_email.lower(),
        meal_id=meal_id,
        meal_type=meal_type,
        source=source,
        score=score,
        confidence=confidence,
        position=position,
    )

    doc = log_entry.model_dump()
    doc["timestamp"] = doc["timestamp"].isoformat()

    await db.recommendation_logs.insert_one(doc)
    return {"message": "Recommendation logged", "id": log_entry.id}


@router.post("/ml/log/{log_id}/outcome")
async def update_recommendation_outcome(log_id: str, outcome: str):
    """Update the outcome of a recommendation (liked, skipped, selected)"""
    result = await db.recommendation_logs.update_one(
        {"id": log_id}, {"$set": {"outcome": outcome}}
    )

    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Log entry not found")

    return {"message": "Outcome updated", "outcome": outcome}


@router.get("/ml/ab/stats")
async def get_ab_test_stats():
    """Get A/B test statistics comparing rules vs ML recommendations"""
    rules_pipeline = [
        {"$match": {"source": "rules", "outcome": {"$ne": None}}},
        {"$group": {"_id": "$outcome", "count": {"$sum": 1}}},
    ]

    ml_pipeline = [
        {"$match": {"source": "ml", "outcome": {"$ne": None}}},
        {"$group": {"_id": "$outcome", "count": {"$sum": 1}}},
    ]

    rules_stats = await db.recommendation_logs.aggregate(rules_pipeline).to_list(10)
    ml_stats = await db.recommendation_logs.aggregate(ml_pipeline).to_list(10)

    def calc_rates(stats):
        total = sum(s["count"] for s in stats)
        if total == 0:
            return {"total": 0, "like_rate": 0, "select_rate": 0, "skip_rate": 0}

        outcomes = {s["_id"]: s["count"] for s in stats}
        return {
            "total": total,
            "like_rate": round(outcomes.get("liked", 0) / total * 100, 1),
            "select_rate": round(outcomes.get("selected", 0) / total * 100, 1),
            "skip_rate": round(outcomes.get("skipped", 0) / total * 100, 1),
        }

    rules_rates = calc_rates(rules_stats)
    ml_rates = calc_rates(ml_stats)

    winner = "insufficient_data"
    if rules_rates["total"] >= 100 and ml_rates["total"] >= 100:
        rules_score = rules_rates["select_rate"] * 2 + rules_rates["like_rate"]
        ml_score = ml_rates["select_rate"] * 2 + ml_rates["like_rate"]
        winner = "ml" if ml_score > rules_score * 1.1 else "rules"

    return {
        "rules_engine": rules_rates,
        "ml_engine": ml_rates,
        "winner": winner,
        "recommendation": "Switch to ML" if winner == "ml" else "Keep using rules",
        "note": "ML needs to outperform rules by 10% to be recommended",
    }


@router.get("/ml/export/training-data")
async def export_training_data(limit: int = 10000):
    """Export anonymized training data for ML model training"""
    actions = await db.user_actions.find(
        {},
        {"_id": 0, "user_email": 1, "meal_id": 1, "action_type": 1, "cuisine": 1, "base": 1, "complexity": 1, "day_of_week": 1},
    ).limit(limit).to_list(limit)

    email_to_id = {}
    for action in actions:
        email = action.get("user_email", "")
        if email not in email_to_id:
            email_to_id[email] = f"user_{len(email_to_id) + 1}"
        action["user_id"] = email_to_id[email]
        del action["user_email"]

    unique_meals = list(set(a["meal_id"] for a in actions))
    unique_users = list(email_to_id.values())

    return {
        "total_interactions": len(actions),
        "unique_users": len(unique_users),
        "unique_meals": len(unique_meals),
        "interactions": actions,
        "format": "Ready for collaborative filtering (user_id, meal_id, action_type)",
    }
