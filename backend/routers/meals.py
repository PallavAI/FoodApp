from fastapi import APIRouter, HTTPException, Request
from database import db, ROOT_DIR
from models.schemas import (
    Meal, MealCreate, PersonalizedMeal, PersonalizedMealsResponse,
    RecommendationRequest, RecommendationResponse, TodaySuggestions,
)
from utils.helpers import apply_local_image_priority, get_user_preferences
from typing import Optional, List
from datetime import datetime, timezone, timedelta
import random
import uuid
import os

router = APIRouter()

# Soft day hints mapped to meal_nature values
# For NEW users only (max +2 boost)
SOFT_DAY_HINTS = {
    "monday": "Light",
    "tuesday": "Light", 
    "wednesday": None,       # Neutral
    "thursday": None,        # Neutral
    "friday": "Indulgent",
    "saturday": "Indulgent",
    "sunday": "Balanced"     # Comfort → Balanced (home-style meals)
}

# Minimum interactions to be considered a "returning user"
MIN_INTERACTIONS_FOR_PERSONALIZATION = 5


def get_recommendation_reason_v2(meal: dict, is_new_user: bool, day_hint: str, behavior_info: dict) -> str:
    """Generate contextual reason for recommendation (V2 model)"""
    meal_nature = meal.get("meal_nature", "Balanced")
    
    # Priority 1: Personal behavior reasons (returning users)
    if behavior_info.get("was_selected"):
        return "You loved this before!"
    if behavior_info.get("was_liked"):
        return "You liked this one!"
    
    # Priority 2: Profile-matched reasons
    if behavior_info.get("goal_match"):
        if meal_nature == "Light":
            return "Light pick for you"
        elif meal_nature == "Indulgent":
            return "Something indulgent for you"
        elif meal_nature == "Balanced":
            return "Home-style pick for you"
        else:
            return "Matches your goals"
    
    # Priority 3: Freshness
    if behavior_info.get("not_seen_recently"):
        return "Been a while since this one"
    if behavior_info.get("never_seen"):
        return meal.get("notes", "") or "Something new for you"
    
    # Fallback
    return meal.get("notes", "A delicious choice")


# Legacy function for backward compatibility with old endpoints
def get_recommendation_reason(meal: dict, day_of_week: str, meal_type: str) -> str:
    """Legacy reason generator - kept for backward compatibility"""
    notes = meal.get("notes", "")
    if notes:
        return notes
    return "A delicious choice for today"


async def get_recommendation(meal_type: str, day_of_week: str) -> tuple:
    """Legacy recommendation function - simplified for backward compatibility"""
    
    # Query meals matching the type (primary or secondary)
    query = {
        "$or": [
            {"primary_meal_type": meal_type.capitalize()},
            {"secondary_meal_type": meal_type.capitalize()}
        ]
    }
    
    meals = await db.meals.find(query, {"_id": 0}).to_list(100)
    
    if not meals:
        return None, "No meals found"
    
    # Simple random selection for legacy endpoint
    selected_meal = random.choice(meals)
    reason = get_recommendation_reason(selected_meal, day_of_week, meal_type)
    
    # Handle datetime conversion
    if isinstance(selected_meal.get('created_at'), str):
        selected_meal['created_at'] = datetime.fromisoformat(selected_meal['created_at'])
    
    return selected_meal, reason


async def get_personalized_score(meal: dict, user_email: str) -> int:
    """Calculate personalization score for a meal based on user's history."""
    if not user_email:
        return 0

    prefs = await get_user_preferences(user_email)

    if prefs.total_actions == 0:
        return 0

    score = 0
    meal_id = meal.get("meal_id", "")
    cuisine = meal.get("cuisine", "")
    base = meal.get("base", "")
    complexity = meal.get("complexity", "")

    if meal_id in prefs.liked_meal_ids:
        score += 4
    if meal_id in prefs.skipped_meal_ids:
        score -= 3
    if cuisine in prefs.preferred_cuisines:
        cuisine_rank = prefs.preferred_cuisines.index(cuisine)
        score += (3 - cuisine_rank)
    if base in prefs.preferred_bases:
        base_rank = prefs.preferred_bases.index(base)
        score += (2 - base_rank)
    if complexity in prefs.preferred_complexity:
        score += 1

    return score


async def get_recommendation_with_personalization(meal_type: str, day_of_week: str, user_email: str = None) -> tuple:
    """Legacy personalized recommendation function."""
    query = {
        "$or": [
            {"primary_meal_type": meal_type.capitalize()},
            {"secondary_meal_type": meal_type.capitalize()},
        ]
    }

    meals = await db.meals.find(query, {"_id": 0}).to_list(100)

    if not meals:
        return None, "No meals found"

    scored_meals = []
    for meal in meals:
        personal_score = await get_personalized_score(meal, user_email) if user_email else 0
        scored_meals.append((meal, personal_score))

    scored_meals.sort(key=lambda x: x[1], reverse=True)

    top_meals = [m[0] for m in scored_meals[:5]]
    selected_meal = random.choice(top_meals)

    reason = get_recommendation_reason(selected_meal, day_of_week, meal_type)

    if isinstance(selected_meal.get("created_at"), str):
        selected_meal["created_at"] = datetime.fromisoformat(selected_meal["created_at"])

    return selected_meal, reason



@router.get("/meals", response_model=List[Meal])
async def get_all_meals(
    meal_type: Optional[str] = None,
    diet_type: Optional[str] = None,
    gluten_free: Optional[bool] = None,
    search: Optional[str] = None,
    page: int = 1,
    limit: int = 12
):
    """Get meals with pagination, filtering, and search"""
    query = {"is_active": {"$ne": False}}

    if meal_type:
        query["$or"] = [
            {"primary_meal_type": meal_type.capitalize()},
            {"secondary_meal_type": meal_type.capitalize()},
        ]
    if diet_type:
        query["diet_type"] = diet_type
    if gluten_free:
        query["is_gluten_free"] = True
    if search:
        query["meal_name"] = {"$regex": search, "$options": "i"}

    total = await db.meals.count_documents(query)
    skip = (page - 1) * limit

    # Cutoff for "newly added" — meals created in the last 24 hours appear first
    new_cutoff = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat()

    if meal_type:
        pipeline = [
            {"$match": query},
            {"$addFields": {
                "_is_new": {"$cond": [{"$gte": [{"$ifNull": ["$created_at", ""]}, new_cutoff]}, 0, 1]},
                "_sort_primary": {"$cond": [{"$eq": ["$primary_meal_type", meal_type.capitalize()]}, 0, 1]}
            }},
            {"$sort": {"_is_new": 1, "_sort_primary": 1, "meal_name": 1}},
            {"$skip": skip},
            {"$limit": limit},
            {"$project": {"_id": 0, "_sort_primary": 0, "_is_new": 0}},
        ]
        meals = await db.meals.aggregate(pipeline).to_list(limit)
    else:
        pipeline = [
            {"$match": query},
            {"$addFields": {
                "_is_new": {"$cond": [{"$gte": [{"$ifNull": ["$created_at", ""]}, new_cutoff]}, 0, 1]}
            }},
            {"$sort": {"_is_new": 1, "meal_name": 1}},
            {"$skip": skip},
            {"$limit": limit},
            {"$project": {"_id": 0, "_is_new": 0}},
        ]
        meals = await db.meals.aggregate(pipeline).to_list(limit)

    for meal in meals:
        if isinstance(meal.get("created_at"), str):
            meal["created_at"] = datetime.fromisoformat(meal["created_at"])
        apply_local_image_priority(meal)

    return meals


@router.get("/meals/count")
async def get_meals_count(
    meal_type: Optional[str] = None,
    diet_type: Optional[str] = None,
    gluten_free: Optional[bool] = None,
    search: Optional[str] = None
):
    """Get total count for pagination"""
    query = {"is_active": {"$ne": False}}
    if meal_type:
        query["$or"] = [
            {"primary_meal_type": meal_type.capitalize()},
            {"secondary_meal_type": meal_type.capitalize()},
        ]
    if diet_type:
        query["diet_type"] = diet_type
    if gluten_free:
        query["is_gluten_free"] = True
    if search:
        query["meal_name"] = {"$regex": search, "$options": "i"}

    total = await db.meals.count_documents(query)
    return {"total": total}


@router.get("/meals/personalized", response_model=PersonalizedMealsResponse)
async def get_personalized_meals(meal_type: str, user_email: Optional[str] = None, exclude_meal_ids: Optional[str] = None):
    """
    NEW RECOMMENDATION MODEL V2
    ==========================
    Combines: Behavior Score + Freshness Score + Diversity Filter
    + Cross-Day Exclusion: Excludes meals selected/shown on other days
    + Fixation Override: Meals picked 3+ times recently bypass exclusion
    
    For NEW users (< 5 interactions): Soft day hints + Freshness + Diversity
    For RETURNING users (5+ interactions): Pure behavior + Freshness + Diversity
    """
    day_of_week = datetime.now(timezone.utc).strftime("%A").lower()
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    now = datetime.now(timezone.utc)
    
    # Parse excluded meal IDs (from other days' selections/recommendations)
    excluded_ids = set()
    if exclude_meal_ids:
        excluded_ids = set(exclude_meal_ids.split(","))
    
    # Query meals matching the type (only active meals)
    query = {
        "is_active": {"$ne": False},
        "$or": [
            {"primary_meal_type": meal_type.capitalize()},
            {"secondary_meal_type": meal_type.capitalize()}
        ]
    }
    meals = await db.meals.find(query, {"_id": 0}).to_list(100)
    
    if not meals:
        return PersonalizedMealsResponse(meals=[], user_has_history=False, day_of_week=day_of_week, has_new_dishes=False)
    
    # Get user data
    user_prefs = None
    is_returning_user = False
    recent_meals = {}  # meal_id -> days_ago
    user_seen_meals = {}  # meal_id -> last_seen_days_ago
    member_profile = None  # Profile preferences (food_relationship, preferred_cuisines)
    
    if user_email:
        user_prefs = await get_user_preferences(user_email)
        is_returning_user = user_prefs.total_actions >= MIN_INTERACTIONS_FOR_PERSONALIZATION
        
        # Fetch member profile for preference boost
        user_doc = await db.users.find_one({"email": user_email.lower()})
        if user_doc:
            user_id_str = user_doc.get("id") or str(user_doc.get("_id", ""))
            member_profile = await db.members.find_one(
                {"user_id": user_id_str, "preferences_completed": True},
                {"_id": 0, "food_relationship": 1, "preferred_cuisines": 1, "dietary_type": 1,
                 "age_group_v2": 1, "food_goal": 1, "base_preference": 1, "dinner_style": 1}
            )
        
        # Get meals user has seen before (with timing)
        seen_records = await db.user_seen_meals.find(
            {"user_email": user_email.lower()},
            {"_id": 0, "meal_id": 1, "last_seen": 1}
        ).to_list(500)
        
        for r in seen_records:
            meal_id = r.get("meal_id")
            last_seen = r.get("last_seen")
            if meal_id and last_seen:
                try:
                    if isinstance(last_seen, str):
                        last_seen = datetime.fromisoformat(last_seen.replace('Z', '+00:00'))
                    days_ago = (now - last_seen).days
                    user_seen_meals[meal_id] = days_ago
                except (ValueError, TypeError, AttributeError):
                    user_seen_meals[meal_id] = 0
        
        # Get recent meal history for freshness (last 7 days)
        recent_history = await db.meal_history.find(
            {"user_email": user_email.lower()},
            {"_id": 0, "meal_id": 1, "date": 1}
        ).sort("date", -1).limit(21).to_list(21)
        
        for entry in recent_history:
            meal_id = entry.get("meal_id", "")
            meal_date = entry.get("date", "")
            if meal_id and meal_date:
                try:
                    entry_date = datetime.strptime(meal_date, "%Y-%m-%d")
                    today_date = datetime.strptime(today, "%Y-%m-%d")
                    days_ago = (today_date - entry_date).days
                    if meal_id not in recent_meals or days_ago < recent_meals[meal_id]:
                        recent_meals[meal_id] = days_ago
                except (ValueError, TypeError):
                    pass
    
    # Get soft day hint for new users (now uses meal_nature from DB)
    day_hint = SOFT_DAY_HINTS.get(day_of_week) if not is_returning_user else None
    
    # ============================================
    # STRICT DIET TYPE FILTER (HARD FILTER — NON-NEGOTIABLE)
    # ============================================
    # Vegan → only Vegan
    # Vegetarian → Vegan + Veg
    # Eggetarian → Vegan + Veg + Egg
    # Non-Veg → everything
    if member_profile and member_profile.get("dietary_type"):
        user_diet = member_profile["dietary_type"].upper()
        allowed_diet_types = set()
        if user_diet == "VEGAN":
            allowed_diet_types = {"Vegan"}
        elif user_diet == "VEGETARIAN":
            allowed_diet_types = {"Vegan", "Veg"}
        elif user_diet == "EGGETARIAN":
            allowed_diet_types = {"Vegan", "Veg", "Egg"}
        # NON_VEG or anything else → no filter

        if allowed_diet_types:
            meals = [m for m in meals if m.get("diet_type", "Veg") in allowed_diet_types]

    # ============================================
    # CROSS-DAY EXCLUSION + FIXATION OVERRIDE
    # ============================================
    # Check which excluded meals have been picked 3+ times (fixation = genuine preference)
    fixated_meals = set()
    if excluded_ids and user_email:
        for eid in excluded_ids:
            select_count = await db.user_actions.count_documents({
                "user_email": user_email.lower(),
                "meal_id": eid,
                "action_type": "select"
            })
            if select_count >= 3:
                fixated_meals.add(eid)
    
    # Filter out excluded meals (unless fixated)
    if excluded_ids:
        meals = [m for m in meals if m.get("meal_id", "") not in excluded_ids or m.get("meal_id", "") in fixated_meals]
    
    if not meals:
        return PersonalizedMealsResponse(meals=[], user_has_history=is_returning_user, day_of_week=day_of_week, has_new_dishes=False)
    
    # Score each meal
    scored_meals = []
    
    # Extract profile fields (V2 profiling)
    p_age = member_profile.get("age_group_v2", "") if member_profile else ""
    p_goal = member_profile.get("food_goal", "") if member_profile else ""
    p_base = member_profile.get("base_preference", "balanced") if member_profile else "balanced"
    p_dinner = member_profile.get("dinner_style", "balanced") if member_profile else "balanced"
    is_weekend = day_of_week in ("friday", "saturday", "sunday")
    is_dinner_slot = meal_type.lower() == "dinner"
    
    # Fallback: map old food_relationship to food_goal for backward compat
    if not p_goal and member_profile:
        fr = member_profile.get("food_relationship", "")
        if fr == "keeping_it_light": p_goal = "stay_light"
        elif fr == "watching_sugar": p_goal = "watch_sugar"
        elif fr == "food_is_joy": p_goal = "mix_healthy_fun"
        elif fr == "balanced": p_goal = "balanced_homestyle"

    for meal in meals:
        meal_id = meal.get("meal_id", "")
        base = meal.get("base", "Other")
        cuisine = meal.get("cuisine", "")
        meal_nature = meal.get("meal_nature", "Balanced")
        calories = meal.get("calories", 350)
        protein = meal.get("protein", 0)
        
        total_score = 0
        behavior_info = {}
        
        # ============================================
        # TIER 1: FOOD GOAL (strongest signal, -3 to +4)
        # ============================================
        if p_goal == "stay_light":
            if meal_nature == "Light": total_score += 4; behavior_info["goal_match"] = True
            elif meal_nature == "Balanced": total_score += 3; behavior_info["goal_match"] = True
            elif meal_nature == "Indulgent": total_score -= 3
        elif p_goal == "balanced_homestyle":
            if meal_nature == "Balanced": total_score += 3; behavior_info["goal_match"] = True
            elif meal_nature == "Light": total_score += 1
        elif p_goal == "mix_healthy_fun":
            if is_weekend:
                if meal_nature == "Indulgent": total_score += 3; behavior_info["goal_match"] = True
                elif meal_nature == "Balanced": total_score += 1
            else:
                if meal_nature == "Light": total_score += 2
                elif meal_nature == "Balanced": total_score += 2; behavior_info["goal_match"] = True
        elif p_goal == "fitness_focused":
            if protein > 15: total_score += 2; behavior_info["goal_match"] = True
            if meal_nature == "Light": total_score += 2
            elif meal_nature == "Indulgent": total_score -= 2
        elif p_goal == "watch_sugar":
            if meal.get("diabetic_score", 3) >= 4: total_score += 3; behavior_info["goal_match"] = True
            if meal_nature == "Light": total_score += 2
            elif meal_nature == "Indulgent": total_score -= 2

        # ============================================
        # TIER 2: AGE x CALORIE (continuous, -2 to +2)
        # ============================================
        if p_age == "45_plus":
            if calories <= 350: total_score += 2
            elif calories <= 450: total_score += 1
            elif calories <= 550: total_score -= 1
            else: total_score -= 2
        elif p_age == "35_45":
            if calories <= 400: total_score += 1
            elif calories > 500: total_score -= 1
        elif p_age == "25_35":
            if calories > 550: total_score -= 1

        # ============================================
        # TIER 3: BASE PREFERENCE (-1 to +2)
        # ============================================
        if p_base == "roti":
            if base == "Roti": total_score += 2
            elif base == "Rice": total_score -= 1
        elif p_base == "rice":
            if base == "Rice": total_score += 2
            elif base == "Roti": total_score -= 1

        # ============================================
        # TIER 4: DINNER STYLE (dinner slot only, -2 to +3)
        # ============================================
        if is_dinner_slot:
            if p_dinner == "light":
                if meal_nature == "Light": total_score += 3
                elif meal_nature == "Indulgent": total_score -= 2
            elif p_dinner == "balanced":
                if meal_nature == "Balanced": total_score += 2
            elif p_dinner == "balanced_indulge":
                if meal_nature == "Balanced": total_score += 1
                elif meal_nature == "Indulgent" and is_weekend: total_score += 2
            elif p_dinner == "variety_heavy":
                if meal_nature == "Indulgent": total_score += 2

        # ============================================
        # TIER 5: PRIMARY vs SECONDARY (+2 / 0)
        # ============================================
        is_primary = meal.get("primary_meal_type", "").lower() == meal_type.lower()
        if is_primary:
            total_score += 2

        # ============================================
        # TIER 6: FRESHNESS (-10 to +3)
        # ============================================
        if user_email and meal_id not in user_seen_meals:
            total_score += 3
            behavior_info["never_seen"] = True
        elif meal_id in user_seen_meals and user_seen_meals[meal_id] >= 7:
            total_score += 2
            behavior_info["not_seen_recently"] = True

        if meal_id in recent_meals:
            days_ago = recent_meals[meal_id]
            if days_ago == 0: total_score -= 10
            elif days_ago <= 2: total_score -= 5
            elif days_ago <= 4: total_score -= 2
            elif days_ago >= 5: total_score += 1

        # ============================================
        # TIER 7: BEHAVIOR (returning users, 5+ interactions)
        # ============================================
        if is_returning_user and user_prefs:
            if meal_id in user_prefs.selected_meal_ids:
                total_score += 5
                behavior_info["was_selected"] = True
            elif meal_id in user_prefs.liked_meal_ids:
                total_score += 3
                behavior_info["was_liked"] = True
            if user_prefs.preferred_bases and base == user_prefs.preferred_bases[0]:
                total_score += 1
            # Hard skip penalty (old skip actions)
            skip_count = user_prefs.skip_counts.get(meal_id, 0)
            if skip_count >= 5: total_score -= 6
            elif skip_count >= 2: total_score -= 4
            elif skip_count >= 1: total_score -= 2

        # "Not today" 5+ times in a month = user dislikes this dish
        if user_prefs:
            nt_count = user_prefs.not_today_counts.get(meal_id, 0)
            if nt_count >= 5: total_score -= 5
            elif nt_count >= 3: total_score -= 2

        # Generate reason
        reason = get_recommendation_reason_v2(meal, not is_returning_user, day_hint, behavior_info)

        # Handle datetime
        if isinstance(meal.get('created_at'), str):
            meal['created_at'] = datetime.fromisoformat(meal['created_at'])
        
        # Apply local image priority
        apply_local_image_priority(meal)
        
        scored_meals.append({
            "meal": meal,
            "score": total_score,
            "reason": reason,
            "base": base,
            "cuisine": cuisine,
            "is_personalized": is_returning_user and bool(behavior_info),
            "behavior_info": behavior_info
        })
    
    # Sort by score (highest first), with randomness for tie-breaking
    scored_meals.sort(key=lambda x: (x["score"], random.random()), reverse=True)
    
    # ============================================
    # DIVERSITY FILTER: Ensure variety in top 5
    # Only force a base type if its best meal scores within 5 points of the top scorer
    # Otherwise, just fill by score — don't sacrifice relevance for variety
    # ============================================
    top_score = scored_meals[0]["score"] if scored_meals else 0
    min_diversity_score = top_score - 5  # Don't force meals scoring much lower
    
    final_top_5 = []
    used_bases = set()
    remaining = scored_meals.copy()
    
    # First pass: Get one of each base type IF it scores well enough
    for base_type in ["Rice", "Roti", "Other"]:
        for i, m in enumerate(remaining):
            if m["base"] == base_type and m["score"] >= min_diversity_score:
                final_top_5.append(remaining.pop(i))
                used_bases.add(base_type)
                break
    
    # Second pass: Fill remaining slots (up to 5) with highest scorers
    # When base_preference is "balanced", enforce stricter base diversity
    if p_base == "balanced" and len(final_top_5) < 5 and remaining:
        # Count bases in current top 5
        from collections import Counter
        base_counts = Counter(m["base"] for m in final_top_5)
        
        while len(final_top_5) < 5 and remaining:
            # Pick the base type with fewest meals in top 5
            min_base_count = min(base_counts.get("Rice", 0), base_counts.get("Roti", 0))
            underrepresented = [b for b in ["Rice", "Roti"] if base_counts.get(b, 0) == min_base_count]
            
            # Try to find a meal from underrepresented base
            found = False
            for i, m in enumerate(remaining):
                if m["base"] in underrepresented and m["score"] >= min_diversity_score:
                    picked = remaining.pop(i)
                    final_top_5.append(picked)
                    base_counts[picked["base"]] = base_counts.get(picked["base"], 0) + 1
                    found = True
                    break
            
            if not found:
                # No underrepresented option, just take highest scorer
                picked = remaining.pop(0)
                final_top_5.append(picked)
                base_counts[picked["base"]] = base_counts.get(picked["base"], 0) + 1
    else:
        while len(final_top_5) < 5 and remaining:
            final_top_5.append(remaining.pop(0))
    
    # Sort final_top_5 by score (highest first) to maintain score ordering
    final_top_5.sort(key=lambda x: x["score"], reverse=True)
    
    # Rebuild the full list: diverse top 5 + rest sorted by score
    final_meals = final_top_5 + remaining
    
    # Convert to PersonalizedMeal response
    result_meals = []
    for m in final_meals:
        result_meals.append(PersonalizedMeal(
            meal=Meal(**m["meal"]),
            score=m["score"],
            reason=m["reason"],
            is_personalized=m["is_personalized"],
            is_new_dish=False,
            is_exploration=m["behavior_info"].get("never_seen", False)
        ))
    
    return PersonalizedMealsResponse(
        meals=result_meals,
        user_has_history=is_returning_user,
        day_of_week=day_of_week,
        has_new_dishes=False
    )


@router.get("/meals/{meal_id}", response_model=Meal)
async def get_meal(meal_id: str):
    """Get a specific meal by ID"""
    meal = await db.meals.find_one({"meal_id": meal_id}, {"_id": 0})
    if not meal:
        meal = await db.meals.find_one({"id": meal_id}, {"_id": 0})
    if not meal:
        raise HTTPException(status_code=404, detail="Meal not found")

    if isinstance(meal.get("created_at"), str):
        meal["created_at"] = datetime.fromisoformat(meal["created_at"])

    apply_local_image_priority(meal)
    return meal


@router.post("/meals", response_model=Meal)
async def create_meal(meal_input: MealCreate):
    """Create a new meal"""
    meal_dict = meal_input.model_dump()
    meal_obj = Meal(**meal_dict)

    doc = meal_obj.model_dump()
    doc["created_at"] = doc["created_at"].isoformat()

    await db.meals.insert_one(doc)
    return meal_obj


@router.post("/recommend", response_model=RecommendationResponse)
async def get_meal_recommendation(request: RecommendationRequest):
    """Get a meal recommendation based on meal type, day, and user preferences"""
    day_of_week = request.day_of_week or datetime.now(timezone.utc).strftime("%A").lower()

    if request.user_email:
        meal_dict, reason = await get_recommendation_with_personalization(
            request.meal_type, day_of_week, request.user_email
        )
    else:
        meal_dict, reason = await get_recommendation(request.meal_type, day_of_week)

    if not meal_dict:
        raise HTTPException(status_code=404, detail="No meals found for recommendation")

    return RecommendationResponse(meal=Meal(**meal_dict), reason=reason)


@router.get("/today", response_model=TodaySuggestions)
async def get_today_suggestions():
    """Get meal suggestions for today (breakfast, lunch, dinner)"""
    day_of_week = datetime.now(timezone.utc).strftime("%A").lower()

    breakfast_meal, _ = await get_recommendation("breakfast", day_of_week)
    lunch_meal, _ = await get_recommendation("lunch", day_of_week)
    dinner_meal, _ = await get_recommendation("dinner", day_of_week)

    return TodaySuggestions(
        breakfast=Meal(**breakfast_meal) if breakfast_meal else None,
        lunch=Meal(**lunch_meal) if lunch_meal else None,
        dinner=Meal(**dinner_meal) if dinner_meal else None,
        day_of_week=day_of_week.capitalize(),
    )


@router.post("/seed")
async def seed_database():
    """Seed the database with all meals from CSV"""

    # First, patch any existing meals that are missing nutrition data
    nutrition_data = {
        "aloo-gobi-paratha": {"calories": 390, "protein": 9, "diabetic_score": 3, "ingredients": ["1 medium cauliflower, cut into florets", "2 medium potatoes, diced", "1 onion, 1 tomato", "1 tsp cumin seeds, 1/2 tsp turmeric", "1 tsp garam masala, 1 tsp red chilli powder", "2 cups whole wheat flour for paratha", "Ghee, salt to taste"], "steps": ["Heat oil, add cumin seeds and chopped onion. Cook until golden.", "Add potatoes and cauliflower, turmeric, salt. Cover and cook on low for 12-15 minutes.", "Add tomato, red chilli, garam masala. Cook until dry and vegetables are tender.", "For paratha: Knead dough, roll, apply ghee, fold and roll again. Cook on tawa with ghee.", "Serve aloo gobi with hot parathas."]},
        "aloo-parantha": {"calories": 380, "protein": 8, "diabetic_score": 2, "ingredients": ["2 cups whole wheat flour", "2 large potatoes, boiled and mashed", "2 green chillies, chopped", "1 tsp cumin powder", "1/2 tsp garam masala", "Fresh coriander, chopped", "Ghee for cooking", "Salt to taste"], "steps": ["Knead wheat flour into soft dough with water and salt. Rest 15 minutes.", "Mix mashed potato with all spices, chillies, and coriander.", "Take a dough ball, roll, stuff with potato mix, seal and roll again gently.", "Cook on hot tawa with ghee until golden on both sides.", "Serve hot with butter, pickle, or curd."]},
        "aloo-paratha-dahi": {"calories": 420, "protein": 10, "diabetic_score": 2, "ingredients": ["2 cups whole wheat flour", "2 large potatoes, boiled and mashed", "2 green chillies, finely chopped", "1 tsp cumin powder", "1/2 tsp red chilli powder", "1/2 tsp amchur (dry mango powder)", "Fresh coriander, chopped", "Ghee for cooking", "Salt to taste", "1 cup fresh curd"], "steps": ["Knead wheat flour with water and salt into a soft dough. Rest for 15 minutes.", "Mix mashed potato with green chillies, cumin powder, red chilli, amchur, coriander, and salt.", "Divide dough into balls. Roll one ball, place potato filling in center, seal and roll gently.", "Cook on hot tawa with ghee on both sides until golden brown spots appear.", "Repeat for remaining parathas.", "Serve hot with fresh curd and pickle."]},
        "aloo-paratha-sabzi": {"calories": 400, "protein": 9, "diabetic_score": 2, "ingredients": ["2 cups whole wheat flour", "3 potatoes, boiled and mashed", "For stuffing: green chillies, cumin, amchur, coriander", "For sabzi: 2 potatoes cubed, turmeric, red chilli, cumin seeds", "Ghee for cooking", "Salt to taste"], "steps": ["Make aloo paratha: Stuff rolled dough with spiced mashed potato. Roll and cook with ghee.", "For aloo sabzi: Heat oil, add cumin seeds and cubed potatoes.", "Add turmeric, red chilli, salt. Cook covered until potatoes are soft.", "Add amchur or lemon juice at the end.", "Serve parathas with dry aloo sabzi."]},
        "avocado-toast": {"calories": 300, "protein": 7, "diabetic_score": 4, "ingredients": ["2 slices whole grain bread", "1 ripe avocado", "1/2 lemon, juiced", "1 small tomato, diced", "Salt, pepper, red chilli flakes to taste", "Optional: pumpkin seeds or sesame seeds"], "steps": ["Toast the bread slices until golden and crispy.", "Mash avocado with lemon juice, salt, and pepper.", "Spread mashed avocado generously on toast.", "Top with diced tomato and sprinkle chilli flakes and seeds.", "Serve immediately."]},
        "bread-pizza": {"calories": 320, "protein": 10, "diabetic_score": 2, "ingredients": ["4 bread slices", "3 tbsp pizza sauce or tomato ketchup", "1/2 cup grated mozzarella cheese", "1 small capsicum, diced", "1 small onion, diced", "1 small tomato, diced", "Oregano, chilli flakes", "1 tbsp butter"], "steps": ["Apply butter on one side of bread, pizza sauce on the other.", "Top the sauce side with diced vegetables and grated cheese.", "Sprinkle oregano and chilli flakes.", "Place on tawa, cover with lid and cook on low heat for 5 minutes until cheese melts.", "Alternatively, bake in oven at 180\u00b0C for 8-10 minutes.", "Serve hot."]},
        "cheese-corn-toast-tomato-soup": {"calories": 340, "protein": 11, "diabetic_score": 3, "ingredients": ["4 bread slices", "1/2 cup sweet corn kernels", "1/2 cup grated cheese", "1 small capsicum, diced fine", "For soup: 4 tomatoes, 1 onion, 2 garlic cloves", "1 tbsp butter", "Salt, pepper, oregano"], "steps": ["Mix corn, cheese, capsicum, salt, pepper. Spread on bread slices.", "Toast on tawa or in oven until cheese melts and bread is crispy.", "For soup: Boil tomatoes, onion, garlic until soft. Blend smooth. Strain.", "Heat butter, add tomato mixture, salt, pepper. Simmer 5 minutes.", "Sprinkle oregano on toast.", "Serve cheese corn toast with hot tomato soup."]},
        "chole-kaddu-sabzi-puri": {"calories": 480, "protein": 12, "diabetic_score": 1, "ingredients": ["1 cup chickpeas, soaked overnight", "200g kaddu (pumpkin), diced", "1 cup whole wheat flour for puri", "2 onions, 2 tomatoes", "2 tbsp chole masala", "1/2 tsp turmeric, jaggery", "Oil for deep frying puris", "Salt to taste"], "steps": ["Pressure cook chickpeas (5-6 whistles). Make chole curry with onion-tomato masala.", "For kaddu sabzi: Cook diced pumpkin with turmeric, salt, and a pinch of jaggery until soft and slightly sweet.", "For puri: Knead wheat flour with salt and oil into stiff dough. Roll small circles.", "Deep fry puris in hot oil until puffed and golden.", "Serve chole, kaddu sabzi, and hot puris together."]},
        "chole-paratha": {"calories": 420, "protein": 13, "diabetic_score": 2, "ingredients": ["1 cup chickpeas, soaked overnight", "2 onions, 2 tomatoes", "2 tbsp chole masala, 1 tsp ginger-garlic paste", "2 cups whole wheat flour for paratha", "Ghee for cooking", "Salt, coriander, lemon"], "steps": ["Pressure cook chickpeas (5-6 whistles).", "Make masala: Cook onions, add tomatoes and spices. Add chickpeas and water.", "Simmer 15-20 minutes until thick.", "Make parathas with ghee on tawa.", "Serve chole with hot parathas, onion rings, and lemon."]},
        "chole-plain-rice": {"calories": 410, "protein": 12, "diabetic_score": 2, "ingredients": ["1 cup kabuli chana (chickpeas), soaked overnight", "1 cup basmati rice", "2 onions, 2 tomatoes, 1 tbsp ginger-garlic paste", "2 tbsp chole masala", "1 tsp cumin seeds", "1 bay leaf, 2 cardamom", "2 tbsp oil", "1 tea bag (for dark color)", "Salt to taste"], "steps": ["Pressure cook soaked chickpeas with tea bag and salt (5-6 whistles). Drain, discard tea bag.", "Cook plain basmati rice separately.", "Heat oil, add cumin, bay leaf, cardamom. Add onion, cook until golden.", "Add ginger-garlic paste, cook 1 minute. Add tomatoes, cook until mushy.", "Add chole masala, turmeric, red chilli powder. Add cooked chickpeas and 1 cup water.", "Simmer for 15-20 minutes until gravy thickens. Serve with rice."]},
        "dal-fry-jeera-rice-salad": {"calories": 380, "protein": 13, "diabetic_score": 3, "ingredients": ["1/2 cup toor dal", "1 cup basmati rice, cumin, ghee", "1 onion, 2 tomatoes, ginger-garlic paste", "1/2 tsp turmeric, 1 tsp red chilli", "For tadka: ghee, cumin, garlic, dry red chilli, hing", "For salad: cucumber, tomato, onion, lemon, salt"], "steps": ["Pressure cook dal with turmeric and salt. Mash well.", "Make tadka: Heat ghee, add cumin, garlic, dry chilli, hing. Add onion, tomato. Cook and pour over dal.", "Simmer dal for 10 minutes.", "Cook jeera rice with ghee and cumin.", "Make fresh salad: Slice cucumber, tomato, onion. Add salt and lemon juice.", "Serve dal fry with jeera rice and salad."]},
        "dal-tadka-jeera-rice-bhindi-fry": {"calories": 420, "protein": 14, "diabetic_score": 3, "ingredients": ["1/2 cup toor dal", "1 cup basmati rice, 1 tsp cumin seeds, 1 tbsp ghee", "200g bhindi (okra), chopped", "1 onion, 2 tomatoes, 1 tsp ginger-garlic paste", "1/2 tsp turmeric, 1 tsp red chilli powder", "For tadka: ghee, cumin, garlic, dry red chilli, hing", "Salt to taste", "Fresh coriander"], "steps": ["Pressure cook dal with turmeric and salt (3 whistles). Mash well.", "For tadka: Heat ghee, add cumin, garlic, dry red chilli, hing. Pour over dal, simmer 5 minutes.", "Cook jeera rice: Heat ghee, add cumin, then rice and water. Cook until fluffy.", "For bhindi fry: Heat oil, add chopped bhindi. Cook on high without stirring for 5 minutes until crispy.", "Add salt, red chilli powder, amchur. Toss and cook 2 more minutes.", "Serve dal tadka and bhindi fry with jeera rice."]},
        "dalia-upma-tomato-soup": {"calories": 280, "protein": 9, "diabetic_score": 5, "ingredients": ["1 cup broken wheat (dalia)", "1 onion, 1 carrot, 1/4 cup peas", "1 tsp mustard seeds, curry leaves", "For soup: 4 tomatoes, 1 onion, garlic, basil", "1 tbsp butter", "Salt, pepper to taste"], "steps": ["Dry roast dalia for 3-4 minutes. Set aside.", "Heat oil, add mustard seeds, curry leaves, onion, vegetables. Saute.", "Add 2.5 cups water and salt. When it boils, add dalia. Cook covered on low for 12-15 minutes.", "For soup: Boil tomatoes and onion. Blend smooth. Strain.", "Heat butter, add tomato mixture, salt, pepper. Simmer 5 minutes.", "Serve dalia upma alongside hot tomato soup."]},
        "dum-aloo-jeera-rice": {"calories": 400, "protein": 8, "diabetic_score": 2, "ingredients": ["8-10 baby potatoes, boiled and peeled", "1 cup curd, 2 onions, 2 tomatoes", "1 tsp ginger-garlic paste", "1 tsp garam masala, 1/2 tsp turmeric, 1 tsp red chilli", "1 cup basmati rice, 1 tsp cumin, 1 tbsp ghee", "2 tbsp oil", "Salt to taste"], "steps": ["Prick boiled potatoes with fork. Shallow fry until golden. Set aside.", "In same oil, add cumin, onion paste, ginger-garlic. Cook until golden.", "Add tomato puree, spices. Cook until oil separates.", "Add whisked curd slowly, stir. Add fried potatoes and 1 cup water.", "Cover and simmer on low heat (dum) for 15-20 minutes.", "Cook jeera rice. Serve dum aloo with rice."]},
        "ghiya-tomato-curry-rice": {"calories": 360, "protein": 8, "diabetic_score": 3, "ingredients": ["1 medium ghiya (bottle gourd), peeled and diced", "2 tomatoes, pureed", "1 tsp ginger-garlic paste", "1/2 tsp turmeric, 1 tsp red chilli powder", "1 tsp cumin seeds", "1 cup basmati rice", "2 tbsp oil", "Salt to taste"], "steps": ["Heat oil, add cumin seeds and ginger-garlic paste.", "Add tomato puree, turmeric, and red chilli powder. Cook until oil separates.", "Add diced ghiya, salt, and 1/2 cup water. Cover and cook until soft (10-12 minutes).", "Cook basmati rice separately.", "Serve ghiya tomato curry with steamed rice."]},
        "healthy-veggie-burger": {"calories": 350, "protein": 10, "diabetic_score": 3, "ingredients": ["2 burger buns", "2 medium potatoes, boiled and mashed", "1/4 cup green peas, mashed", "1/4 cup breadcrumbs", "1 tsp ginger-garlic paste", "1 tsp garam masala", "Lettuce, tomato, onion slices", "2 tbsp mayonnaise or green chutney", "Oil for shallow frying", "Salt to taste"], "steps": ["Mix mashed potato, peas, breadcrumbs, ginger-garlic paste, garam masala, and salt.", "Shape into round patties. Shallow fry until golden and crispy on both sides.", "Slice buns, toast lightly on tawa.", "Spread mayo or green chutney on buns.", "Place patty, add lettuce, tomato, and onion slices.", "Close bun and serve with ketchup."]},
        "idli-chutney-sambar": {"calories": 230, "protein": 8, "diabetic_score": 4, "ingredients": ["2 cups idli batter (rice + urad dal)", "For Coconut Chutney: 1/2 cup grated coconut, 2 green chillies, 1 tbsp roasted chana dal, salt", "For Sambar: 1/2 cup toor dal, 1 drumstick, 1 small onion, 1 tomato", "1 tbsp sambar powder", "1 tsp mustard seeds, curry leaves", "Small lemon-sized tamarind", "Salt to taste"], "steps": ["Grease idli mould, pour batter into each cavity. Steam for 10-12 minutes until done.", "For chutney: Blend coconut, green chillies, roasted chana dal with little water. Temper with mustard seeds and curry leaves.", "For sambar: Pressure cook toor dal (3 whistles). Soak tamarind in warm water, extract juice.", "Cook chopped vegetables in tamarind water with sambar powder and salt.", "Add cooked dal, simmer for 10 minutes. Temper with mustard seeds, curry leaves, and dry red chilli.", "Serve 3-4 idlis with coconut chutney and hot sambar."]},
        "idli-sambar-coconut-chutney": {"calories": 250, "protein": 9, "diabetic_score": 4, "ingredients": ["2 cups idli batter", "For Sambar: 1/2 cup toor dal, mixed vegetables, 1 tbsp sambar powder, tamarind", "For Chutney: 1/2 cup grated coconut, 2 green chillies, 1 tbsp chana dal", "Mustard seeds, curry leaves for tempering", "Salt to taste"], "steps": ["Steam idli batter in greased moulds for 10-12 minutes.", "Cook toor dal in pressure cooker. Prepare tamarind extract.", "Cook vegetables in tamarind water with sambar powder. Add dal, simmer.", "Temper with mustard seeds, curry leaves, dry red chilli.", "Blend coconut chutney ingredients with water. Temper with mustard seeds.", "Serve 4 idlis with sambar and coconut chutney."]},
        "jeera-rice-aloo-tamatar": {"calories": 380, "protein": 7, "diabetic_score": 2, "ingredients": ["1 cup basmati rice", "1 tsp cumin seeds (jeera)", "1 tbsp ghee", "2 medium potatoes, cubed", "2 tomatoes, pureed", "1 tsp ginger-garlic paste", "1/2 tsp turmeric, 1 tsp red chilli powder", "1 tsp cumin-coriander powder", "Salt to taste", "Fresh coriander for garnish"], "steps": ["Wash and soak rice for 20 minutes. Heat ghee, add cumin seeds. Add rice, stir, add 2 cups water and salt. Cook until done.", "For aloo tamatar: Heat oil, add cumin seeds and ginger-garlic paste.", "Add tomato puree, turmeric, red chilli, and cumin-coriander powder. Cook until oil separates.", "Add potato cubes and 1/2 cup water. Cover and cook until potatoes are soft (10-12 minutes).", "Garnish with fresh coriander.", "Serve jeera rice with aloo tamatar curry."]},
        "kadhi-jeera-rice": {"calories": 350, "protein": 10, "diabetic_score": 3, "ingredients": ["1 cup curd (yogurt)", "2 tbsp besan (gram flour)", "1 cup basmati rice, 1 tsp cumin seeds, 1 tbsp ghee", "For pakodi: 1/2 cup besan, 1 onion chopped, salt", "1/2 tsp turmeric, 1/2 tsp red chilli", "For tadka: ghee, cumin, mustard, curry leaves, dry red chilli, hing", "Salt to taste"], "steps": ["Whisk curd with besan, turmeric, salt, and 3 cups water until smooth.", "Boil this mixture on medium heat, stirring continuously to prevent lumps. Simmer 20 minutes.", "For pakodi: Mix besan, onion, salt. Drop small spoonfuls into hot oil, fry until golden. Add to kadhi.", "For tadka: Heat ghee, add all tempering ingredients. Pour over kadhi.", "Cook jeera rice: Heat ghee, add cumin seeds, then rice and water.", "Serve hot kadhi over jeera rice."]},
        "lauki-chana-dal-phulka": {"calories": 340, "protein": 13, "diabetic_score": 4, "ingredients": ["1/2 cup chana dal", "1 medium lauki (bottle gourd), peeled and diced", "1 onion, 1 tomato, 1 tsp ginger-garlic paste", "1/2 tsp turmeric, 1 tsp red chilli powder", "1 tsp cumin seeds", "2 cups whole wheat flour for phulka", "Salt to taste", "Fresh coriander, ghee"], "steps": ["Pressure cook chana dal and lauki together with turmeric and salt (3 whistles).", "Heat oil, add cumin seeds, onion, and ginger-garlic paste. Cook until golden.", "Add tomato, red chilli powder. Cook until soft.", "Add cooked dal-lauki mixture, simmer for 10 minutes.", "For phulka: Knead flour into soft dough. Roll thin circles, cook on tawa, puff on direct flame.", "Serve hot dal with phulka and a touch of ghee."]},
        "lauki-kofta-curry-jeera-rice": {"calories": 410, "protein": 11, "diabetic_score": 3, "ingredients": ["1 medium lauki, grated", "1/2 cup besan, 1 tsp cornflour", "1 onion, 2 tomatoes for gravy", "1 tsp ginger-garlic paste", "1 tsp garam masala, 1/2 tsp turmeric", "1 cup basmati rice, 1 tsp cumin, ghee", "Oil for frying koftas", "Salt to taste"], "steps": ["Squeeze water from grated lauki. Mix with besan, cornflour, salt, spices. Shape into small balls.", "Deep fry kofta balls until golden. Set aside.", "For gravy: Blend onion-tomato. Cook in oil with spices until thick.", "Add water to adjust consistency. Simmer for 10 minutes.", "Add koftas to gravy just before serving (they get soggy if left long).", "Cook jeera rice. Serve kofta curry with rice."]},
        "masala-dosa-coconut-chutney-sambar": {"calories": 350, "protein": 9, "diabetic_score": 3, "ingredients": ["2 cups dosa batter", "For potato masala: 3 potatoes, 1 onion, mustard seeds, turmeric, curry leaves", "For chutney: 1/2 cup coconut, 2 green chillies, chana dal", "For sambar: toor dal, mixed vegetables, sambar powder, tamarind", "Oil for dosa", "Salt to taste"], "steps": ["Potato masala: Boil and mash potatoes. Temper mustard seeds, curry leaves, onion. Add potato, turmeric, salt.", "Heat tawa, spread dosa batter thin. Drizzle oil, cook until crispy.", "Place potato masala on dosa, fold.", "Make coconut chutney and sambar as usual (see idli recipe).", "Serve crispy masala dosa with chutney and sambar."]},
        "masala-paratha-dahi-pickle": {"calories": 370, "protein": 9, "diabetic_score": 3, "ingredients": ["2 cups whole wheat flour", "1 tsp red chilli powder, 1 tsp cumin powder", "1/2 tsp ajwain (carom seeds)", "Fresh coriander, green chillies", "Ghee for cooking", "1 cup fresh curd", "Pickle (mango/lime)", "Salt to taste"], "steps": ["Mix flour with all spices, chopped coriander, green chillies, and salt.", "Knead into soft dough with water. Rest for 15 minutes.", "Roll into circles, cook on hot tawa with ghee until golden on both sides.", "Serve with fresh curd and pickle."]},
        "mix-veg-curry-paratha": {"calories": 400, "protein": 10, "diabetic_score": 3, "ingredients": ["1 cup mixed vegetables (potato, peas, carrot, beans), diced", "1 onion, 1 tomato", "1 tsp ginger-garlic paste", "1/2 tsp turmeric, 1 tsp red chilli, 1 tsp garam masala", "2 cups whole wheat flour", "Ghee for cooking paratha", "Salt to taste", "Fresh coriander"], "steps": ["Heat oil, add cumin, onion, ginger-garlic paste. Cook until golden.", "Add tomato and spices, cook until oil separates.", "Add diced vegetables and 1/2 cup water. Cover and cook until vegetables are tender.", "Garnish with coriander.", "For paratha: Knead dough, roll, apply ghee, fold, roll again. Cook with ghee on tawa.", "Serve hot curry with layered paratha."]},
        "moong-dal-khichdi-ghee-curd": {"calories": 340, "protein": 12, "diabetic_score": 4, "ingredients": ["1/2 cup rice", "1/2 cup moong dal (split green gram)", "1/2 tsp turmeric", "1 tsp cumin seeds", "2 tbsp ghee", "1 cup fresh curd", "Salt to taste", "Pickle for serving"], "steps": ["Wash rice and moong dal together. Soak for 15 minutes.", "Pressure cook with turmeric, salt, and 3 cups water (3 whistles).", "Heat ghee, add cumin seeds. Pour this tadka over the khichdi.", "Mix well \u2014 consistency should be soft and mushy.", "Serve hot with generous ghee on top, curd on the side, and pickle."]},
        "palak-paneer-phulka": {"calories": 380, "protein": 15, "diabetic_score": 4, "ingredients": ["250g paneer, cubed", "2 large bunches spinach (palak), blanched", "1 onion, 2 green chillies, 1 tsp ginger-garlic paste", "1/2 tsp cumin seeds, 1/2 tsp garam masala", "2 tbsp cream or butter", "2 cups whole wheat flour for phulka", "Salt to taste"], "steps": ["Blanch spinach in boiling water for 2 minutes. Transfer to ice water. Blend into smooth paste.", "Heat butter, add cumin, onion, ginger-garlic paste. Cook until soft.", "Add spinach puree, garam masala, salt. Cook for 5 minutes.", "Add paneer cubes and cream. Simmer 3-4 minutes.", "Make phulka: Roll thin rotis, cook on tawa, puff on direct flame.", "Serve palak paneer with hot phulka."]},
        "paneer-bhurji-paratha": {"calories": 430, "protein": 16, "diabetic_score": 3, "ingredients": ["200g paneer, crumbled", "1 onion, finely chopped", "1 tomato, chopped", "2 green chillies, chopped", "1/2 tsp turmeric, 1 tsp cumin powder", "2 cups whole wheat flour for paratha", "Ghee, butter", "Salt to taste", "Fresh coriander"], "steps": ["Heat butter, add cumin seeds and green chillies.", "Add onion, cook until soft. Add tomato, cook until mushy.", "Add turmeric, cumin powder, salt. Add crumbled paneer.", "Cook for 3-4 minutes on medium heat. Garnish with coriander.", "Make parathas: Knead dough, roll and cook with ghee on tawa.", "Serve paneer bhurji with hot parathas."]},
        "paneer-butter-masala-naan": {"calories": 500, "protein": 16, "diabetic_score": 2, "ingredients": ["250g paneer, cubed", "2 onions, 2 tomatoes, 10 cashews", "1 tbsp ginger-garlic paste", "3 tbsp butter, 2 tbsp cream", "1 tsp garam masala, 1 tsp red chilli powder", "1 tsp kasuri methi", "For naan: 2 cups maida, 1/2 cup curd, 1 tsp sugar, 1/2 tsp baking soda", "Salt to taste"], "steps": ["Saute onions, tomatoes, cashews in butter. Cool and blend into smooth paste.", "Heat butter, add ginger-garlic paste. Add the blended paste, cook until oil separates.", "Add red chilli, garam masala, salt. Add 1/2 cup water, simmer.", "Add paneer cubes, cream, kasuri methi. Cook 5 minutes.", "For naan: Knead maida with curd, sugar, baking soda, salt. Rest 2 hours. Roll and cook on tawa or tandoor.", "Serve paneer butter masala with hot buttered naan."]},
        "paneer-parantha": {"calories": 400, "protein": 14, "diabetic_score": 3, "ingredients": ["2 cups whole wheat flour", "200g paneer, grated", "1 green chilli, chopped", "1/2 tsp cumin powder", "1/4 tsp garam masala", "Fresh coriander, chopped", "Ghee for cooking", "Salt to taste"], "steps": ["Knead flour with water and salt into soft dough. Rest 15 minutes.", "Mix grated paneer with spices, chilli, coriander, and salt.", "Roll dough ball, place paneer filling, seal edges and roll gently.", "Cook on hot tawa with ghee until golden brown on both sides.", "Serve hot with curd or pickle."]},
        "paneer-tikka-wrap": {"calories": 380, "protein": 15, "diabetic_score": 3, "ingredients": ["200g paneer, cubed", "2 tortillas or large rotis", "1/4 cup curd, 1 tsp tikka masala", "1 capsicum, 1 onion, cut into chunks", "2 tbsp mint chutney", "Lettuce leaves", "Lemon juice, chaat masala", "Salt to taste"], "steps": ["Marinate paneer and vegetables in curd, tikka masala, salt, lemon for 30 minutes.", "Cook marinated paneer and vegetables on tawa or grill until charred.", "Warm tortillas on tawa.", "Spread mint chutney on tortilla, add lettuce leaves.", "Place grilled paneer tikka and vegetables.", "Sprinkle chaat masala, roll tight. Cut in half and serve."]},
        "pav-bhaji": {"calories": 400, "protein": 9, "diabetic_score": 2, "ingredients": ["4 pav buns", "3 potatoes, 1 cup cauliflower, 1/2 cup peas", "2 onions, 3 tomatoes, 1 capsicum", "3 tbsp pav bhaji masala", "3 tbsp butter", "Lemon, chopped onion, coriander for garnish"], "steps": ["Boil potatoes, cauliflower, and peas. Mash well.", "Heat butter, add chopped onion and capsicum. Cook until soft.", "Add tomatoes and pav bhaji masala. Cook until mushy.", "Add mashed vegetables, water. Mash and simmer for 15 minutes.", "Toast pav with butter on tawa.", "Serve bhaji with butter, lemon, onion, and coriander alongside toasted pav."]},
        "pav-bhaji-jain-style": {"calories": 400, "protein": 9, "diabetic_score": 2, "ingredients": ["4 pav buns", "3 medium potatoes, boiled and mashed", "1/2 cup green peas", "1 capsicum, finely chopped", "2 tomatoes, pureed", "3 tbsp pav bhaji masala", "3 tbsp butter", "Salt, lemon juice to taste", "Chopped onion and coriander for garnish"], "steps": ["Boil and mash potatoes. Boil peas separately.", "Heat butter, add capsicum and cook for 2 minutes.", "Add tomato puree and pav bhaji masala. Cook until oil separates.", "Add mashed potato and peas. Mix well, add water to desired consistency.", "Mash everything together, simmer for 10 minutes. Add lemon juice.", "Toast pav buns with butter on tawa. Serve bhaji garnished with onion, coriander, and lemon."]},
        "poha": {"calories": 280, "protein": 6, "diabetic_score": 3, "ingredients": ["2 cups thick poha (flattened rice)", "1 medium onion, chopped", "1 medium potato, diced small", "2 green chillies, chopped", "10-12 curry leaves", "1 tsp mustard seeds", "1/2 tsp turmeric powder", "2 tbsp peanuts", "2 tbsp oil", "Salt to taste", "1 tbsp lemon juice", "Fresh coriander for garnish"], "steps": ["Wash poha in water, drain and set aside for 5 minutes. Add turmeric and salt, mix gently.", "Heat oil in a pan, add mustard seeds. When they splutter, add peanuts and fry until golden.", "Add curry leaves, green chillies, and chopped onion. Saute until onion turns translucent.", "Add diced potato, cover and cook on low heat for 5-7 minutes until potato is soft.", "Add the soaked poha, mix gently without breaking. Cook for 2-3 minutes on low heat.", "Squeeze lemon juice, garnish with fresh coriander. Serve hot."]},
        "rajma-rice": {"calories": 420, "protein": 14, "diabetic_score": 2, "ingredients": ["1 cup rajma (kidney beans), soaked overnight", "1 cup basmati rice", "2 onions, 2 tomatoes", "1 tbsp ginger-garlic paste", "2 tsp rajma masala or garam masala", "1 tsp cumin seeds", "2 tbsp oil", "Salt to taste", "Fresh coriander, butter"], "steps": ["Pressure cook soaked rajma with salt (6-7 whistles until very soft).", "Heat oil, add cumin, onions. Cook until golden. Add ginger-garlic paste.", "Add tomatoes, cook until mushy. Add rajma masala, turmeric, red chilli.", "Add cooked rajma with its water. Simmer for 20 minutes until gravy is thick and creamy.", "Cook basmati rice separately.", "Serve rajma topped with butter and coriander alongside rice."]},
        "seviyan": {"calories": 220, "protein": 5, "diabetic_score": 3, "ingredients": ["1.5 cups thin vermicelli (seviyan)", "1 small onion, sliced", "1 small carrot, diced", "1/4 cup green peas", "1/4 cup peanuts", "1 tsp mustard seeds", "8-10 curry leaves", "2 green chillies", "2 tbsp oil", "2 cups water", "Salt and lemon juice to taste"], "steps": ["Dry roast vermicelli on low heat for 2-3 minutes until light golden. Set aside.", "Heat oil, add mustard seeds. When they splutter, add peanuts, curry leaves, and green chillies.", "Add onion, saute until soft. Add carrot and peas, cook for 2 minutes.", "Add water and salt, bring to a boil.", "Add roasted vermicelli, stir gently. Cover and cook on low for 3-4 minutes until water is absorbed.", "Add lemon juice, fluff with fork and serve hot."]},
        "tawa-pulao-curd": {"calories": 380, "protein": 8, "diabetic_score": 2, "ingredients": ["2 cups cooked basmati rice", "1 onion, 1 capsicum, 1 tomato, chopped", "1/4 cup peas", "2 tbsp pav bhaji masala", "2 tbsp butter", "1 tbsp lemon juice", "1 cup fresh curd", "Salt to taste", "Fresh coriander"], "steps": ["Heat butter on tawa, add chopped onion and capsicum. Saute on high heat.", "Add peas and tomato, cook for 2 minutes.", "Add pav bhaji masala and salt. Mix well.", "Add cooked rice, toss everything together on high heat for 3-4 minutes.", "Add lemon juice, garnish with coriander.", "Serve tawa pulao hot with a bowl of fresh curd."]},
        "tomato-cucumber-sandwich": {"calories": 290, "protein": 8, "diabetic_score": 3, "ingredients": ["4 slices bread", "1 large tomato, sliced", "1 cucumber, sliced", "2 cheese slices", "1 tbsp butter", "Salt, pepper, oregano to taste"], "steps": ["Butter the bread slices on one side.", "Layer tomato slices, cucumber slices, and cheese on the bread.", "Sprinkle salt, pepper, and oregano.", "Close with second slice, toast on tawa or sandwich maker until cheese melts.", "Cut and serve hot."]},
        "upma": {"calories": 260, "protein": 7, "diabetic_score": 3, "ingredients": ["1 cup semolina (rava/suji)", "1 medium onion, chopped", "1 small carrot, diced", "1/4 cup green peas", "2 green chillies, chopped", "1 tsp mustard seeds", "1 tsp urad dal", "8-10 curry leaves", "2 tbsp oil or ghee", "2.5 cups water", "Salt to taste", "1 tbsp lemon juice"], "steps": ["Dry roast semolina on low heat for 3-4 minutes until slightly golden and fragrant. Set aside.", "Heat oil, add mustard seeds and urad dal. When they splutter, add curry leaves and green chillies.", "Add onion, saute until translucent. Add carrot and peas, cook for 2 minutes.", "Add water and salt, bring to a boil.", "Lower the flame and slowly add roasted semolina while stirring continuously to avoid lumps.", "Cover and cook on low heat for 2-3 minutes. Add lemon juice, mix and serve hot."]},
        "uttapam": {"calories": 250, "protein": 7, "diabetic_score": 4, "ingredients": ["2 cups dosa batter", "1 small onion, finely chopped", "1 small tomato, finely chopped", "2 green chillies, chopped", "1/4 cup capsicum, diced", "Fresh coriander, chopped", "Oil for cooking", "Salt to taste", "Coconut chutney for serving"], "steps": ["Add salt to dosa batter and mix well. Batter should be thick (thicker than dosa batter).", "Heat tawa, spread batter in a thick circle (not thin like dosa).", "Immediately top with onion, tomato, capsicum, chillies, and coriander. Press gently.", "Drizzle oil around edges, cover and cook on medium heat for 3-4 minutes.", "Flip carefully, cook other side for 2 minutes.", "Serve hot with coconut chutney."]},
        "veg-biryani-raita": {"calories": 430, "protein": 10, "diabetic_score": 2, "ingredients": ["1 cup basmati rice, soaked", "1 cup mixed vegetables (beans, carrot, peas, potato)", "1 large onion, sliced and fried golden", "1 cup curd, 1 tsp biryani masala", "Whole spices: bay leaf, cinnamon, cardamom, star anise", "Saffron soaked in warm milk", "Ghee, mint, coriander leaves", "For raita: curd, cucumber, cumin powder"], "steps": ["Marinate vegetables in curd, biryani masala, salt for 15 minutes.", "Par-boil rice with whole spices until 70% done. Drain.", "In heavy pot, layer: ghee \u2192 fried onions \u2192 marinated vegetables \u2192 rice \u2192 saffron milk \u2192 mint \u2192 coriander.", "Seal with tight lid (use dough if needed). Cook on very low heat for 20-25 minutes (dum).", "For raita: Mix curd with grated cucumber, cumin powder, salt.", "Open biryani, gently mix. Serve with raita."]},
        "veg-fried-rice-paneer-manchurian-gravy": {"calories": 450, "protein": 14, "diabetic_score": 2, "ingredients": ["1 cup basmati rice, cooked and cooled", "200g paneer, cubed", "1 cup mixed vegetables, diced fine", "2 tbsp soy sauce, 1 tbsp chilli sauce", "1 tbsp cornflour", "2 tbsp maida (for manchurian batter)", "Spring onions, garlic, ginger", "2 tbsp oil", "Salt and pepper to taste"], "steps": ["Fried rice: Heat oil, add chopped garlic and vegetables. Stir-fry on high heat 2-3 minutes.", "Add cold cooked rice, soy sauce, salt, pepper. Toss well on high flame. Garnish with spring onions.", "Manchurian balls: Mix paneer with cornflour, maida, salt. Shape into balls, deep fry until golden.", "For gravy: Saute ginger-garlic, add soy sauce, chilli sauce, 1 cup water, cornflour slurry.", "Add fried paneer balls to gravy, simmer 2 minutes.", "Serve fried rice with paneer manchurian gravy."]},
        "veg-manchurian-fried-rice": {"calories": 430, "protein": 9, "diabetic_score": 2, "ingredients": ["1 cup basmati rice, cooked and cooled", "1 cup mixed vegetables (cabbage, carrot, beans), grated", "3 tbsp cornflour, 2 tbsp maida", "2 tbsp soy sauce, 1 tbsp chilli sauce", "Spring onions, garlic, ginger", "Oil for frying", "Salt and pepper"], "steps": ["Manchurian: Mix grated vegetables with cornflour, maida, salt. Shape into balls, deep fry.", "For gravy: Saute ginger-garlic, add sauces, water, cornflour slurry. Simmer.", "Add fried balls to gravy just before serving.", "Fried rice: Heat oil, add garlic and chopped vegetables. Stir-fry on high heat.", "Add cold rice, soy sauce, salt, pepper. Toss well.", "Serve fried rice with manchurian gravy."]},
        "veg-pulao-boondi-raita": {"calories": 370, "protein": 8, "diabetic_score": 2, "ingredients": ["1 cup basmati rice", "1 cup mixed vegetables", "1 onion, whole spices", "1 tbsp ghee", "For raita: 1 cup curd, 2 tbsp boondi, cumin, salt"], "steps": ["Heat ghee, add whole spices and sliced onion. Cook until golden.", "Add vegetables, saute 2 minutes. Add soaked rice and water.", "Cook on low heat until rice is done.", "Soak boondi, squeeze, mix with curd and cumin.", "Serve pulao with boondi raita."]},
        "veg-roll-paneer-mix-veg-green-chutney": {"calories": 360, "protein": 12, "diabetic_score": 3, "ingredients": ["2 large rotis or tortillas", "150g paneer, cut into strips", "1/2 cup mixed vegetables (capsicum, onion, cabbage), sliced", "1 tsp pav bhaji masala", "2 tbsp green chutney (mint-coriander)", "1 tbsp oil or butter", "Salt and chaat masala to taste"], "steps": ["Heat oil, saute paneer strips until lightly golden. Season with salt and pav bhaji masala. Set aside.", "In same pan, stir-fry sliced vegetables for 2-3 minutes. Keep slightly crunchy.", "Warm rotis on tawa.", "Spread green chutney on roti, layer with paneer and vegetables.", "Sprinkle chaat masala, roll tightly and wrap in foil.", "Cut in half and serve."]},
        "vegetable-noodles-manchurian": {"calories": 400, "protein": 8, "diabetic_score": 2, "ingredients": ["200g noodles (hakka noodles)", "1 cup mixed vegetables, grated (for manchurian)", "1 cup vegetables, julienned (for noodles)", "3 tbsp cornflour, 2 tbsp maida", "2 tbsp soy sauce, 1 tbsp chilli sauce, 1 tbsp vinegar", "Garlic, ginger, spring onions", "Oil for frying"], "steps": ["Boil noodles, drain, toss with oil. Set aside.", "Manchurian: Mix grated vegetables with cornflour, maida. Shape balls, deep fry.", "Make sauce: Saute ginger-garlic, add sauces, water, cornflour slurry.", "Add fried balls to sauce.", "Noodles: Heat oil, add garlic, julienned vegetables. Add noodles and soy sauce. Toss on high heat.", "Serve noodles with manchurian."]},
        "vegetable-pulao-boondi-raita": {"calories": 370, "protein": 8, "diabetic_score": 2, "ingredients": ["1 cup basmati rice, soaked", "1 carrot, 1/4 cup peas, 1/4 cup beans, diced", "1 onion, sliced", "Whole spices: bay leaf, cinnamon, cardamom, cloves", "1 tsp ginger-garlic paste", "2 tbsp ghee", "For raita: 1 cup curd, 2 tbsp boondi, cumin powder, salt"], "steps": ["Heat ghee, add whole spices. Add sliced onion, cook until golden.", "Add ginger-garlic paste, then all vegetables. Saute 2 minutes.", "Add soaked rice, stir gently. Add 2 cups water and salt.", "Cover and cook on low heat until rice is done (12-15 minutes).", "For raita: Soak boondi in water for 5 minutes, squeeze. Mix with curd, cumin powder, and salt.", "Fluff pulao with fork, serve with boondi raita."]},
        "vegetable-sandwich": {"calories": 310, "protein": 9, "diabetic_score": 3, "ingredients": ["4 slices bread (brown/white)", "1 medium potato, boiled and mashed", "1 small onion, sliced thin", "1 tomato, sliced", "1 cucumber, sliced", "2 tbsp green chutney (mint-coriander)", "1 tbsp butter", "Salt, pepper, chaat masala to taste"], "steps": ["Apply butter on one side and green chutney on the other side of each bread slice.", "Layer mashed potato, onion rings, tomato slices, and cucumber slices.", "Sprinkle salt, pepper, and chaat masala.", "Cover with second bread slice, press gently.", "Toast on a sandwich maker or tawa until golden and crispy on both sides.", "Cut diagonally and serve hot with ketchup."]},
        "veggie-burger-potato-wedges": {"calories": 420, "protein": 9, "diabetic_score": 2, "ingredients": ["2 burger buns", "2 potatoes (1 for patty, 1 for wedges)", "1/4 cup breadcrumbs, 1/4 cup mixed vegetables", "Lettuce, tomato, onion slices", "2 tbsp mayo or chutney", "1 tsp pav bhaji masala", "Oil for frying", "Salt, pepper, paprika"], "steps": ["Wedges: Cut potato into wedges, toss with oil, salt, pepper, paprika. Bake at 200\u00b0C for 25 minutes or fry.", "Patty: Mix mashed potato with veggies, breadcrumbs, masala. Shape and shallow fry until crispy.", "Toast buns with butter.", "Assemble: bun + mayo + lettuce + patty + tomato + onion + bun.", "Serve with crispy potato wedges and ketchup."]},
        "veggie-pizza-homemade-tawa": {"calories": 380, "protein": 12, "diabetic_score": 2, "ingredients": ["For dough: 1 cup maida, 1/2 cup wheat flour, 1 tsp yeast, 1 tsp sugar", "3 tbsp pizza sauce", "1 cup grated mozzarella", "1 capsicum, 1 onion, 1 tomato, olives", "Oregano, chilli flakes", "1 tbsp olive oil"], "steps": ["Dissolve yeast and sugar in warm water. Mix with flour, salt, oil. Knead soft dough. Rest 1 hour.", "Roll dough into circle. Place on heated tawa.", "Cook base on low heat for 3-4 minutes. Flip.", "Spread pizza sauce, add vegetables and cheese.", "Cover tawa with lid, cook on very low heat for 8-10 minutes until cheese melts.", "Sprinkle oregano and chilli flakes. Slice and serve."]},
    }

    # Patch existing meals missing nutrition or ingredients
    patched = 0
    for meal_id, data in nutrition_data.items():
        result = await db.meals.update_one(
            {"meal_id": meal_id, "$or": [{"calories": {"$exists": False}}, {"ingredients": {"$exists": False}}]},
            {"$set": data}
        )
        if result.modified_count > 0:
            patched += 1
    # Also patch meals where calories is 0
    for meal_id, data in nutrition_data.items():
        result = await db.meals.update_one(
            {"meal_id": meal_id, "calories": 0},
            {"$set": data}
        )
        if result.modified_count > 0:
            patched += 1

    count = await db.meals.count_documents({})
    if count > 0:
        return {"message": f"Database already has {count} meals. Patched {patched} with nutrition data.", "seeded": False, "patched": patched}

    meals = [
        # ===== BREAKFAST (13 meals) =====
        {
            "id": str(uuid.uuid4()),
            "meal_id": "poha",
            "meal_name": "Poha",
            "components": "Flattened rice + vegetables",
            "canonical_ingredients": "flattened|rice|vegetables",
            "prep_time_min": 20,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Breakfast",
            "secondary_meal_type": None,
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Quick, light, comforting breakfast",
            "image_url": "https://images.pexels.com/photos/20408460/pexels-photo-20408460.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "upma",
            "meal_name": "Upma",
            "components": "Semolina + veggies + tadka",
            "canonical_ingredients": "semolina|veggies|tadka",
            "prep_time_min": 20,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Breakfast",
            "secondary_meal_type": "Lunch",
            "cuisine": "South Indian",
            "base": "Other",
            "notes": "Savory, homely start to the day",
            "image_url": "https://images.pexels.com/photos/20408455/pexels-photo-20408455.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "idli-chutney-sambar",
            "meal_name": "Idli + Chutney + Sambar",
            "components": "Steamed cakes + sides",
            "canonical_ingredients": "steamed|cakes|sides",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Breakfast",
            "secondary_meal_type": "Dinner",
            "cuisine": "South Indian",
            "base": "Other",
            "notes": "Classic South Indian breakfast",
            "image_url": "https://images.unsplash.com/photo-1630383249896-424e482df921?w=800",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "vegetable-sandwich",
            "meal_name": "Vegetable Sandwich",
            "components": "Bread + veggie filling",
            "canonical_ingredients": "bread|veggie|filling",
            "prep_time_min": 15,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Breakfast",
            "secondary_meal_type": None,
            "cuisine": "Indian",
            "base": "Other",
            "notes": "Easy and portable breakfast",
            "image_url": "https://images.pexels.com/photos/5713744/pexels-photo-5713744.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "oats-upma",
            "meal_name": "Oats Upma",
            "components": "Oats + veggies + spices",
            "canonical_ingredients": "oats|veggies|spices",
            "prep_time_min": 20,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Breakfast",
            "secondary_meal_type": None,
            "cuisine": "South Indian",
            "base": "Other",
            "notes": "Healthy twist, fiber-rich",
            "image_url": "https://images.pexels.com/photos/20408458/pexels-photo-20408458.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "aloo-paratha-dahi",
            "meal_name": "Aloo Paratha + Dahi",
            "components": "Stuffed paratha + curd",
            "canonical_ingredients": "stuffed|roti|curd",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Breakfast",
            "secondary_meal_type": "Dinner",
            "cuisine": "North Indian",
            "base": "Roti",
            "notes": "Weekend-style breakfast treat",
            "image_url": "https://images.pexels.com/photos/12737919/pexels-photo-12737919.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "tomato-cucumber-sandwich",
            "meal_name": "Tomato Cucumber Sandwich",
            "components": "Bread + Cucumber + Tomato + Cheese + Butter",
            "canonical_ingredients": "Bread|Cucumber|Tomato|Cheese|Butter",
            "prep_time_min": 10,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Breakfast",
            "secondary_meal_type": None,
            "cuisine": "Indian",
            "base": "Other",
            "notes": "No cooking; just chopping/spread",
            "image_url": "https://images.pexels.com/photos/6467/food-vegetables-meal-breakfast.jpg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "avocado-toast",
            "meal_name": "Avocado Toast",
            "components": "Guacamole + Baked Bread",
            "canonical_ingredients": "Avocado|Veggies|Bread",
            "prep_time_min": 10,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Breakfast",
            "secondary_meal_type": None,
            "cuisine": "Indian",
            "base": "Other",
            "notes": "Simple prep; depends on avocado ripeness",
            "image_url": "https://images.pexels.com/photos/1351238/pexels-photo-1351238.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "aloo-parantha",
            "meal_name": "Aloo Parantha",
            "components": "Aloo mashed into Paratha",
            "canonical_ingredients": "Aloo|Bread",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Breakfast",
            "secondary_meal_type": "Lunch",
            "cuisine": "Indian",
            "base": "Roti",
            "notes": "Boil/fill/roll; can pre-boil potatoes",
            "image_url": "https://images.pexels.com/photos/33428723/pexels-photo-33428723.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "paneer-parantha",
            "meal_name": "Paneer Parantha",
            "components": "Paneer mashed into Paratha",
            "canonical_ingredients": "Paneer|Bread",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Breakfast",
            "secondary_meal_type": "Lunch",
            "cuisine": "Indian",
            "base": "Roti",
            "notes": "Similar to aloo; easy if paneer grated",
            "image_url": "https://images.pexels.com/photos/35079296/pexels-photo-35079296.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "healthy-veggie-burger",
            "meal_name": "Healthy Veggie Burger",
            "components": "Veggie Burger + Aloo Tikki",
            "canonical_ingredients": "Burger|Vegetable|Cheese|Aloo Tikki",
            "prep_time_min": 30,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Breakfast",
            "secondary_meal_type": "Lunch",
            "cuisine": "Indian",
            "base": "Other",
            "notes": "Tikki + assemble; can be prepped earlier",
            "image_url": "https://images.pexels.com/photos/7809785/pexels-photo-7809785.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "bread-pizza",
            "meal_name": "Bread Pizza",
            "components": "Veg Pizza with bread as base",
            "canonical_ingredients": "Bread|Cheese|Veggies",
            "prep_time_min": 15,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Breakfast",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Other",
            "notes": "Toast base + toppings + melt cheese",
            "image_url": "https://images.pexels.com/photos/4203044/pexels-photo-4203044.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "uttapam",
            "meal_name": "Uttapam",
            "components": "Rice Batter + Veggies + Coconut chutney",
            "canonical_ingredients": "Rice Batter|Veggies|Coconut",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Breakfast",
            "secondary_meal_type": "Dinner",
            "cuisine": "South Indian",
            "base": "Other",
            "notes": "Batter ready; each takes time to cook",
            "image_url": "https://images.pexels.com/photos/20422130/pexels-photo-20422130.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "seviyan",
            "meal_name": "Seviyan",
            "components": "Seviyan + Veggies",
            "canonical_ingredients": "Veggies|Seviyan",
            "prep_time_min": 20,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Breakfast",
            "secondary_meal_type": None,
            "cuisine": "Indian",
            "base": "Other",
            "notes": "Boil + roast; easy once soaked",
            "image_url": "https://images.pexels.com/photos/6363501/pexels-photo-6363501.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        
        # ===== LUNCH (19 meals) =====
        {
            "id": str(uuid.uuid4()),
            "meal_id": "jeera-rice-aloo-tamatar",
            "meal_name": "Jeera Rice + Aloo Tamatar",
            "components": "Rice + light gravy sabzi",
            "canonical_ingredients": "rice|light|gravy|sabzi",
            "prep_time_min": 30,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Everyday simple combo",
            "image_url": "https://images.pexels.com/photos/28674713/pexels-photo-28674713.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "dal-tadka-jeera-rice-bhindi-fry",
            "meal_name": "Dal Tadka + Jeera Rice + Bhindi Fry",
            "components": "Dal + dry sabzi + rice",
            "canonical_ingredients": "lentils|dry|sabzi|rice",
            "prep_time_min": 35,
            "complexity": "Medium",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Balanced and filling",
            "image_url": "https://images.pexels.com/photos/28674561/pexels-photo-28674561.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "chole-plain-rice",
            "meal_name": "Chole + Plain Rice",
            "components": "Curry + rice",
            "canonical_ingredients": "curry|rice",
            "prep_time_min": 30,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Punjabi comfort combo",
            "image_url": "https://images.pexels.com/photos/9345647/pexels-photo-9345647.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "vegetable-pulao-boondi-raita",
            "meal_name": "Vegetable Pulao + Boondi Raita",
            "components": "One-pot + side",
            "canonical_ingredients": "one|pot|side",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Light and cooling",
            "image_url": "https://images.unsplash.com/photo-1645177628172-a94c1f96e6db?w=800",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "lauki-chana-dal-phulka",
            "meal_name": "Lauki Chana Dal + Phulka",
            "components": "Curry + roti",
            "canonical_ingredients": "curry|roti",
            "prep_time_min": 30,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "North Indian",
            "base": "Roti",
            "notes": "Light, healthy tiffin",
            "image_url": "https://images.pexels.com/photos/28674557/pexels-photo-28674557.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "mix-veg-curry-paratha",
            "meal_name": "Mix Veg Curry + Paratha",
            "components": "Gravy + bread",
            "canonical_ingredients": "gravy|bread",
            "prep_time_min": 30,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Roti",
            "notes": "Versatile and satisfying",
            "image_url": "https://images.pexels.com/photos/12737799/pexels-photo-12737799.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "paneer-bhurji-paratha",
            "meal_name": "Paneer Bhurji + Paratha",
            "components": "Dry sabzi + bread",
            "canonical_ingredients": "dry|sabzi|bread",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Roti",
            "notes": "Protein-rich combo",
            "image_url": "https://images.pexels.com/photos/29850004/pexels-photo-29850004.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "ghiya-tomato-curry-rice",
            "meal_name": "Ghiya Tomato Curry + Rice",
            "components": "Mild gravy + rice",
            "canonical_ingredients": "mild|gravy|rice",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Comfort food",
            "image_url": "https://images.pexels.com/photos/35041645/pexels-photo-35041645.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "veg-roll-paneer-mix-veg-green-chutney",
            "meal_name": "Veg Roll (Paneer/Mix Veg) + Green Chutney",
            "components": "Wrap meal",
            "canonical_ingredients": "wrap|meal",
            "prep_time_min": 20,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Breakfast",
            "cuisine": "Indian",
            "base": "Other",
            "notes": "Easy to pack and eat",
            "image_url": "https://images.pexels.com/photos/7809785/pexels-photo-7809785.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "idli-sambar-coconut-chutney",
            "meal_name": "Idli + Sambar + Coconut Chutney",
            "components": "South Indian set",
            "canonical_ingredients": "south|indian|set",
            "prep_time_min": 30,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "South Indian",
            "base": "Other",
            "notes": "Light, healthy lunch",
            "image_url": "https://images.pexels.com/photos/14831540/pexels-photo-14831540.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "chole-kaddu-sabzi-puri",
            "meal_name": "Chole + Kaddu Sabzi + Puri",
            "components": "Festive combo",
            "canonical_ingredients": "festive|combo",
            "prep_time_min": 35,
            "complexity": "Medium",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Other",
            "notes": "Great Friday/Sunday lunch",
            "image_url": "https://images.pexels.com/photos/9287035/pexels-photo-9287035.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "pav-bhaji-jain-style",
            "meal_name": "Pav Bhaji (Jain style)",
            "components": "Mashed veg curry + pav",
            "canonical_ingredients": "mashed|vegetable|curry|pav",
            "prep_time_min": 30,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Other",
            "notes": "Fun and filling",
            "image_url": "https://images.unsplash.com/photo-1619193100179-af4cc742ed3e?w=800",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "veg-fried-rice-paneer-manchurian-gravy",
            "meal_name": "Veg Fried Rice + Paneer Manchurian",
            "components": "Indo-Chinese",
            "canonical_ingredients": "indo|chinese",
            "prep_time_min": 30,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Great Friday option",
            "image_url": "https://images.pexels.com/photos/29631489/pexels-photo-29631489.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "veggie-burger-potato-wedges",
            "meal_name": "Veggie Burger + Potato Wedges",
            "components": "Fusion Indian",
            "canonical_ingredients": "fusion|indian",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Breakfast",
            "cuisine": "Indian",
            "base": "Other",
            "notes": "Fun alternate to rolls",
            "image_url": "https://images.pexels.com/photos/7837694/pexels-photo-7837694.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "rajma-rice",
            "meal_name": "Rajma + Rice",
            "components": "Classic North Indian",
            "canonical_ingredients": "classic|north|indian",
            "prep_time_min": 30,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Always comforting",
            "image_url": "https://images.pexels.com/photos/8992843/pexels-photo-8992843.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "kadhi-jeera-rice",
            "meal_name": "Kadhi + Jeera Rice",
            "components": "Light curry combo",
            "canonical_ingredients": "light|curry|combo",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Simple, light, and homely",
            "image_url": "https://images.pexels.com/photos/35175194/pexels-photo-35175194.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "tawa-pulao-curd",
            "meal_name": "Tawa Pulao + Curd",
            "components": "Mumbai street style",
            "canonical_ingredients": "mumbai|street|style",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Flavorful but mild",
            "image_url": "https://images.pexels.com/photos/34682732/pexels-photo-34682732.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "aloo-gobi-paratha",
            "meal_name": "Aloo Gobi + Paratha",
            "components": "Dry sabzi + bread",
            "canonical_ingredients": "dry|sabzi|bread",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Breakfast",
            "cuisine": "Indian",
            "base": "Roti",
            "notes": "Easy to cook and pack",
            "image_url": "https://images.unsplash.com/photo-1642821372787-a18060c5a982?w=800",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "veg-biryani-raita",
            "meal_name": "Veg Biryani + Raita",
            "components": "Mild spiced rice",
            "canonical_ingredients": "mild|spiced|rice",
            "prep_time_min": 30,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Occasional Friday treat",
            "image_url": "https://images.pexels.com/photos/29631417/pexels-photo-29631417.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        
        # ===== DINNER (18 meals) =====
        {
            "id": str(uuid.uuid4()),
            "meal_id": "paneer-butter-masala-naan",
            "meal_name": "Paneer Butter Masala + Naan",
            "components": "Creamy curry + soft bread",
            "canonical_ingredients": "creamy|curry|soft|bread",
            "prep_time_min": 35,
            "complexity": "Medium",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "Indian",
            "base": "Other",
            "notes": "Friday-night comfort, restaurant-style at home",
            "image_url": "https://images.pexels.com/photos/12737799/pexels-photo-12737799.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "veg-pulao-boondi-raita",
            "meal_name": "Veg Pulao + Boondi Raita",
            "components": "Rice + cooling side",
            "canonical_ingredients": "rice|cooling|side",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Aromatic, quick, perfect after long day",
            "image_url": "https://images.pexels.com/photos/35041654/pexels-photo-35041654.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "dum-aloo-jeera-rice",
            "meal_name": "Dum Aloo + Jeera Rice",
            "components": "Gravy + rice",
            "canonical_ingredients": "gravy|rice",
            "prep_time_min": 35,
            "complexity": "Medium",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Warm, rich, fulfilling",
            "image_url": "https://images.pexels.com/photos/33643298/pexels-photo-33643298.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "moong-dal-khichdi-ghee-curd",
            "meal_name": "Moong Dal Khichdi + Ghee + Curd",
            "components": "One-pot + accompaniments",
            "canonical_ingredients": "one|pot|accompaniments",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Soothing and digestion-friendly",
            "image_url": "https://images.pexels.com/photos/6363498/pexels-photo-6363498.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "veg-manchurian-fried-rice",
            "meal_name": "Veg Manchurian + Fried Rice",
            "components": "Indo-Chinese combo",
            "canonical_ingredients": "indo|chinese|combo",
            "prep_time_min": 40,
            "complexity": "Medium",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Great for Saturday-night or craving days",
            "image_url": "https://images.pexels.com/photos/31783383/pexels-photo-31783383.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "palak-paneer-phulka",
            "meal_name": "Palak Paneer + Phulka",
            "components": "Curry + roti",
            "canonical_ingredients": "curry|roti",
            "prep_time_min": 30,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "North Indian",
            "base": "Roti",
            "notes": "Nutrient-rich yet comforting",
            "image_url": "https://images.unsplash.com/photo-1767114915936-745dd372f1d8?w=800",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "lauki-kofta-curry-jeera-rice",
            "meal_name": "Lauki Kofta Curry + Jeera Rice",
            "components": "Curry + rice",
            "canonical_ingredients": "curry|rice",
            "prep_time_min": 40,
            "complexity": "Medium",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Soft koftas make it indulgent yet homely",
            "image_url": "https://images.pexels.com/photos/26244108/pexels-photo-26244108.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "masala-paratha-dahi-pickle",
            "meal_name": "Masala Paratha + Dahi + Pickle",
            "components": "Flatbread combo",
            "canonical_ingredients": "roti|combo",
            "prep_time_min": 20,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "North Indian",
            "base": "Roti",
            "notes": "Quick dinner on lazy evenings",
            "image_url": "https://images.pexels.com/photos/35079296/pexels-photo-35079296.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "aloo-paratha-sabzi",
            "meal_name": "Aloo Paratha + Aloo Sabzi",
            "components": "Gujarati combo",
            "canonical_ingredients": "gujarati|combo",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "Indian",
            "base": "Roti",
            "notes": "Travel-friendly, earthy, satisfying",
            "image_url": "https://images.pexels.com/photos/12737919/pexels-photo-12737919.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "dalia-upma-tomato-soup",
            "meal_name": "Dalia Upma + Tomato Soup",
            "components": "Wholesome grain + soup",
            "canonical_ingredients": "wholesome|grain|soup",
            "prep_time_min": 25,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": None,
            "cuisine": "South Indian",
            "base": "Other",
            "notes": "Light but warm and hearty",
            "image_url": "https://images.pexels.com/photos/20408458/pexels-photo-20408458.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "chole-paratha",
            "meal_name": "Chole + Paratha",
            "components": "Curry + bread",
            "canonical_ingredients": "curry|bread",
            "prep_time_min": 35,
            "complexity": "Medium",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "Indian",
            "base": "Roti",
            "notes": "Weekend-style, heavy but loved",
            "image_url": "https://images.pexels.com/photos/11818239/pexels-photo-11818239.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "pav-bhaji",
            "meal_name": "Pav Bhaji",
            "components": "Mashed curry + pav",
            "canonical_ingredients": "mashed|curry|pav",
            "prep_time_min": 30,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "Indian",
            "base": "Other",
            "notes": "Classic indulgence dinner",
            "image_url": "https://images.unsplash.com/photo-1619193099710-e54f2e2f1b28?w=800",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "dal-fry-jeera-rice-salad",
            "meal_name": "Dal Fry + Jeera Rice + Salad",
            "components": "Dal + rice + crunch",
            "canonical_ingredients": "lentils|rice|crunch",
            "prep_time_min": 30,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "Indian",
            "base": "Rice",
            "notes": "Classic closure meal after busy day",
            "image_url": "https://images.pexels.com/photos/4595313/pexels-photo-4595313.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "veggie-pizza-homemade-tawa",
            "meal_name": "Veggie Pizza (Homemade/Tawa)",
            "components": "Cheesy base + vegetables",
            "canonical_ingredients": "cheesy|base|vegetables",
            "prep_time_min": 35,
            "complexity": "Medium",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "Indian",
            "base": "Other",
            "notes": "Friday-night indulgence, kids and adults love it",
            "image_url": "https://images.pexels.com/photos/4203044/pexels-photo-4203044.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "vegetable-noodles-manchurian",
            "meal_name": "Vegetable Noodles + Manchurian",
            "components": "Indo-Chinese combo",
            "canonical_ingredients": "indo|chinese|combo",
            "prep_time_min": 40,
            "complexity": "Medium",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "Indian",
            "base": "Other",
            "notes": "Restaurant-style, makes dinner lively",
            "image_url": "https://images.pexels.com/photos/34170982/pexels-photo-34170982.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "masala-dosa-coconut-chutney-sambar",
            "meal_name": "Masala Dosa + Coconut Chutney + Sambar",
            "components": "South Indian combo",
            "canonical_ingredients": "south|indian|combo",
            "prep_time_min": 35,
            "complexity": "Medium",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "South Indian",
            "base": "Other",
            "notes": "Change from North Indian dinners, filling yet light",
            "image_url": "https://images.pexels.com/photos/12392915/pexels-photo-12392915.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "set-dosa-vegetable-kurma",
            "meal_name": "Set Dosa + Vegetable Kurma",
            "components": "Soft dosas + curry",
            "canonical_ingredients": "soft|dosas|curry",
            "prep_time_min": 30,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": "Lunch",
            "cuisine": "South Indian",
            "base": "Other",
            "notes": "Soft, wholesome, flavorful",
            "image_url": "https://images.pexels.com/photos/20422138/pexels-photo-20422138.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "meal_id": "cheese-corn-toast-tomato-soup",
            "meal_name": "Cheese Corn Toast + Tomato Soup",
            "components": "Snack-style + soup",
            "canonical_ingredients": "snack|style|soup",
            "prep_time_min": 20,
            "complexity": "Easy",
            "jain_safe": True,
            "primary_meal_type": "Dinner",
            "secondary_meal_type": None,
            "cuisine": "Indian",
            "base": "Other",
            "notes": "Quick dinner, comforting and warm",
            "image_url": "https://images.pexels.com/photos/10893997/pexels-photo-10893997.jpeg",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
    ]

    await db.meals.insert_many(meals)

    # Apply nutrition data to freshly seeded meals
    for meal_id, data in nutrition_data.items():
        await db.meals.update_one({"meal_id": meal_id}, {"$set": data})

    return {"message": f"Seeded {len(meals)} meals with nutrition data", "seeded": True, "count": len(meals)}


@router.post("/fix-images")
async def fix_meal_images(request: Request):
    """Fix image URLs by using locally stored user-uploaded images"""
    import os
    
    # Get the base URL - use the external URL for proper routing
    # The ingress routes /api/* to the backend
    base_url = os.environ.get("EXTERNAL_URL", "")
    if not base_url:
        # Fallback: construct from request but ensure HTTPS and proper path
        base_url = str(request.base_url).rstrip('/')
        # Ensure HTTPS
        if base_url.startswith("http://"):
            base_url = base_url.replace("http://", "https://", 1)
    
    # Get list of available local images
    images_dir = ROOT_DIR / "static" / "images"
    local_images = {}
    if images_dir.exists():
        for img_file in os.listdir(images_dir):
            if img_file.endswith(('.jpg', '.jpeg', '.png')):
                # Create meal_id from filename (remove extension)
                meal_id = os.path.splitext(img_file)[0]
                # Use /api/images/ path for proper ingress routing
                local_images[meal_id] = f"{base_url}/api/images/{img_file}"
    
    updated_count = 0
    updated_meals = []
    no_local_image = []
    
    # Get all meals from database
    meals = await db.meals.find({}, {"meal_id": 1, "meal_name": 1, "image_url": 1, "_id": 0}).to_list(100)
    
    for meal in meals:
        meal_id = meal.get("meal_id")
        if meal_id in local_images:
            # Update to use local image
            result = await db.meals.update_one(
                {"meal_id": meal_id},
                {"$set": {"image_url": local_images[meal_id]}}
            )
            if result.modified_count > 0:
                updated_count += 1
                updated_meals.append(meal.get("meal_name", meal_id))
        else:
            no_local_image.append(meal.get("meal_name", meal_id))
    
    return {
        "message": f"Updated {updated_count} meal images to use local files",
        "updated_count": updated_count,
        "local_images_available": len(local_images),
        "meals_without_local_image": no_local_image,
        "sample_url": list(local_images.values())[0] if local_images else None
    }
