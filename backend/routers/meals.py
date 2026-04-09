from fastapi import APIRouter, HTTPException, Request
from database import db, ROOT_DIR
from models.schemas import (
    Meal, MealCreate, PersonalizedMeal, PersonalizedMealsResponse,
    RecommendationRequest, RecommendationResponse, TodaySuggestions,
)
from utils.helpers import apply_local_image_priority, get_user_preferences
from typing import Optional, List
from datetime import datetime, timezone
import random
import uuid
import os

router = APIRouter()

# Meal categories for soft day hints (new users only)
# These are NOT hardcoded boosts - just gentle suggestions
MEAL_CATEGORIES = {
    "light": [
        "poha", "upma", "idli-chutney-sambar", "vegetable-sandwich", 
        "tomato-cucumber-sandwich", "idli-sambar-coconut-chutney",
        "dalia-upma-tomato-soup", "uttapam", "seviyan"
    ],
    "indulgent": [
        "veg-biryani-raita", "paneer-butter-masala-naan", "pav-bhaji",
        "pav-bhaji-jain-style", "veg-fried-rice-paneer-manchurian-gravy",
        "veggie-pizza-homemade-tawa", "vegetable-noodles-manchurian",
        "veg-manchurian-fried-rice", "masala-dosa-coconut-chutney-sambar",
        "chole-kaddu-sabzi-puri"
    ],
    "comfort": [
        "rajma-rice", "dal-fry-jeera-rice-salad", "kadhi-jeera-rice",
        "moong-dal-khichdi-ghee-curd", "aloo-paratha-dahi", "chole-paratha",
        "palak-paneer-phulka", "dal-tadka-jeera-rice-bhindi-fry"
    ]
}

# Soft day hints for NEW users only (max +2 boost)
SOFT_DAY_HINTS = {
    "monday": "light",
    "tuesday": "light", 
    "wednesday": None,  # Neutral
    "thursday": None,   # Neutral
    "friday": "indulgent",
    "saturday": "indulgent",
    "sunday": "comfort"
}

# Minimum interactions to be considered a "returning user"
MIN_INTERACTIONS_FOR_PERSONALIZATION = 5


def get_recommendation_reason_v2(meal: dict, is_new_user: bool, day_hint: str, behavior_info: dict) -> str:
    """Generate contextual reason for recommendation (V2 model)"""
    cuisine = meal.get("cuisine", "")
    
    # Priority 1: Personal behavior reasons (returning users)
    if behavior_info.get("was_selected"):
        return "You loved this before!"
    if behavior_info.get("was_liked"):
        return "You liked this one!"
    if behavior_info.get("preferred_cuisine"):
        return f"Matches your taste for {cuisine}"
    
    # Priority 2: Freshness reasons
    if behavior_info.get("never_seen"):
        return "Haven't tried this yet"
    if behavior_info.get("not_seen_recently"):
        return "Been a while since you saw this"
    
    # Priority 3: New user day hints
    if is_new_user and day_hint:
        if day_hint == "light":
            return "Light and easy to start"
        elif day_hint == "indulgent":
            return "Treat yourself today!"
        elif day_hint == "comfort":
            return "Comfort food for the soul"
    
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
async def get_all_meals(meal_type: Optional[str] = None):
    """Get all meals, optionally filtered by meal type"""
    if meal_type:
        query = {
            "$or": [
                {"primary_meal_type": meal_type.capitalize()},
                {"secondary_meal_type": meal_type.capitalize()},
            ]
        }
    else:
        query = {}

    meals = await db.meals.find(query, {"_id": 0}).to_list(1000)

    for meal in meals:
        if isinstance(meal.get("created_at"), str):
            meal["created_at"] = datetime.fromisoformat(meal["created_at"])
        apply_local_image_priority(meal)

    return meals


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
    
    # Query meals matching the type
    query = {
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
        user_doc = await db.users.find_one({"email": user_email.lower()}, {"_id": 0, "id": 1})
        if user_doc:
            member_profile = await db.members.find_one(
                {"user_id": user_doc["id"], "preferences_completed": True},
                {"_id": 0, "food_relationship": 1, "preferred_cuisines": 1, "dietary_type": 1}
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
    
    # Get soft day hint for new users
    day_hint = SOFT_DAY_HINTS.get(day_of_week) if not is_returning_user else None
    day_hint_meals = MEAL_CATEGORIES.get(day_hint, []) if day_hint else []
    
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
    
    for meal in meals:
        meal_id = meal.get("meal_id", "")
        base = meal.get("base", "Other")
        cuisine = meal.get("cuisine", "")
        
        total_score = 0
        behavior_info = {}
        
        # ============================================
        # PRIMARY vs SECONDARY MEAL TYPE SCORE
        # ============================================
        # Strongly prefer meals where this IS the primary type
        is_primary = meal.get("primary_meal_type", "").lower() == meal_type.lower()
        if is_primary:
            total_score += 5  # Strong boost for primary match
        else:
            total_score -= 3  # Penalty for secondary-only match
        
        # ============================================
        # BEHAVIOR SCORE (Returning users only)
        # ============================================
        if is_returning_user and user_prefs:
            # Selected before: +5
            if meal_id in user_prefs.selected_meal_ids:
                total_score += 5
                behavior_info["was_selected"] = True
            # Liked before: +3
            elif meal_id in user_prefs.liked_meal_ids:
                total_score += 3
                behavior_info["was_liked"] = True
            
            # Preferred cuisine: +2 (top cuisine only)
            if user_prefs.preferred_cuisines and cuisine == user_prefs.preferred_cuisines[0]:
                total_score += 2
                behavior_info["preferred_cuisine"] = True
            
            # Preferred base: +1 (top base only)
            if user_prefs.preferred_bases and base == user_prefs.preferred_bases[0]:
                total_score += 1
            
            # Skip penalty (progressive)
            skip_count = user_prefs.skip_counts.get(meal_id, 0)
            if skip_count >= 5:
                total_score -= 6
            elif skip_count >= 2:
                total_score -= 4
            elif skip_count >= 1:
                total_score -= 2
        
        # ============================================
        # SOFT DAY HINT (New users only, max +2)
        # ============================================
        if not is_returning_user and meal_id in day_hint_meals:
            total_score += 2
        
        # ============================================
        # FRESHNESS SCORE (All users)
        # ============================================
        # Never seen by user: +3
        if user_email and meal_id not in user_seen_meals:
            total_score += 3
            behavior_info["never_seen"] = True
        # Not seen in 7+ days: +2
        elif meal_id in user_seen_meals and user_seen_meals[meal_id] >= 7:
            total_score += 2
            behavior_info["not_seen_recently"] = True
        
        # Freshness based on eating history
        if meal_id in recent_meals:
            days_ago = recent_meals[meal_id]
            if days_ago == 0:
                total_score -= 10  # Eaten today
            elif days_ago <= 2:
                total_score -= 5   # Eaten 1-2 days ago
            elif days_ago <= 4:
                total_score -= 2   # Eaten 3-4 days ago
            # 5+ days ago: +1 bonus
            elif days_ago >= 5:
                total_score += 1
        
        # Generate reason
        reason = get_recommendation_reason_v2(meal, not is_returning_user, day_hint, behavior_info)
        
        # ============================================
        # PROFILE PREFERENCE BOOST (Gentle nudge, +1/+2)
        # ============================================
        if member_profile:
            # Food relationship boost
            fr = member_profile.get("food_relationship", "")
            if fr == "keeping_it_light" and meal.get("calories", 0) > 0 and meal.get("calories", 999) <= 320:
                total_score += 1  # Gentle boost for lighter meals
            elif fr == "watching_sugar" and meal.get("diabetic_score", 3) >= 4:
                total_score += 2  # Slightly stronger for health-conscious
            elif fr == "food_is_joy" and meal.get("complexity", "") == "Medium":
                total_score += 1  # Richer dishes tend to be medium complexity
            
            # Preferred cuisines boost
            pref_cuisines = member_profile.get("preferred_cuisines", [])
            if pref_cuisines and cuisine.lower().replace(" ", "_") in pref_cuisines:
                total_score += 1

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
    # Goal: At least one of each base type (Rice, Roti, Other) in top 5
    # Remaining slots filled by highest score
    # ============================================
    final_top_5 = []
    used_bases = set()
    remaining = scored_meals.copy()
    
    # First pass: Get one of each base type from top scorers
    for base_type in ["Rice", "Roti", "Other"]:
        for i, m in enumerate(remaining):
            if m["base"] == base_type:
                final_top_5.append(remaining.pop(i))
                used_bases.add(base_type)
                break
    
    # Second pass: Fill remaining slots (up to 5) with highest scorers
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
        "poha": {"calories": 280, "protein": 6, "diabetic_score": 3},
        "upma": {"calories": 260, "protein": 7, "diabetic_score": 3},
        "idli-chutney-sambar": {"calories": 230, "protein": 8, "diabetic_score": 4},
        "vegetable-sandwich": {"calories": 310, "protein": 9, "diabetic_score": 3},
        "oats-upma": {"calories": 260, "protein": 7, "diabetic_score": 3},
        "aloo-paratha-dahi": {"calories": 420, "protein": 10, "diabetic_score": 2},
        "tomato-cucumber-sandwich": {"calories": 290, "protein": 8, "diabetic_score": 3},
        "avocado-toast": {"calories": 300, "protein": 7, "diabetic_score": 4},
        "paneer-parantha": {"calories": 400, "protein": 14, "diabetic_score": 3},
        "seviyan": {"calories": 220, "protein": 5, "diabetic_score": 3},
        "uttapam": {"calories": 250, "protein": 7, "diabetic_score": 4},
        "bread-pizza": {"calories": 320, "protein": 10, "diabetic_score": 2},
        "masala-dosa-coconut-chutney-sambar": {"calories": 350, "protein": 9, "diabetic_score": 3},
        "kadhi-jeera-rice": {"calories": 350, "protein": 10, "diabetic_score": 3},
        "rajma-rice": {"calories": 420, "protein": 14, "diabetic_score": 2},
        "chole-plain-rice": {"calories": 410, "protein": 12, "diabetic_score": 2},
        "dal-tadka-jeera-rice-bhindi-fry": {"calories": 420, "protein": 14, "diabetic_score": 3},
        "palak-paneer-phulka": {"calories": 380, "protein": 15, "diabetic_score": 4},
        "paneer-bhurji-paratha": {"calories": 430, "protein": 16, "diabetic_score": 3},
        "pav-bhaji-jain-style": {"calories": 400, "protein": 9, "diabetic_score": 2},
        "veg-biryani-raita": {"calories": 430, "protein": 10, "diabetic_score": 2},
        "aloo-gobi-paratha": {"calories": 390, "protein": 9, "diabetic_score": 3},
        "veg-fried-rice-paneer-manchurian-gravy": {"calories": 450, "protein": 14, "diabetic_score": 2},
        "mix-veg-curry-paratha": {"calories": 400, "protein": 10, "diabetic_score": 3},
        "tawa-pulao-curd": {"calories": 380, "protein": 8, "diabetic_score": 2},
        "chole-kaddu-sabzi-puri": {"calories": 480, "protein": 12, "diabetic_score": 1},
        "lauki-kofta-curry-jeera-rice": {"calories": 410, "protein": 11, "diabetic_score": 3},
        "vegetable-noodles-manchurian": {"calories": 400, "protein": 8, "diabetic_score": 2},
        "dum-aloo-jeera-rice": {"calories": 400, "protein": 8, "diabetic_score": 2},
        "dal-fry-jeera-rice-salad": {"calories": 380, "protein": 13, "diabetic_score": 3},
        "pav-bhaji": {"calories": 400, "protein": 9, "diabetic_score": 2},
        "vegetable-pulao-boondi-raita": {"calories": 370, "protein": 8, "diabetic_score": 2},
        "veg-roll-paneer-mix-veg-green-chutney": {"calories": 360, "protein": 12, "diabetic_score": 3},
        "moong-dal-khichdi-ghee-curd": {"calories": 340, "protein": 12, "diabetic_score": 4},
        "aloo-paratha-sabzi": {"calories": 400, "protein": 9, "diabetic_score": 2},
        "chole-paratha": {"calories": 420, "protein": 13, "diabetic_score": 2},
        "paneer-butter-masala-naan": {"calories": 500, "protein": 16, "diabetic_score": 2},
        "veg-manchurian-fried-rice": {"calories": 430, "protein": 9, "diabetic_score": 2},
        "masala-paratha-dahi-pickle": {"calories": 370, "protein": 9, "diabetic_score": 3},
        "ghiya-tomato-curry-rice": {"calories": 360, "protein": 8, "diabetic_score": 3},
        "lauki-chana-dal-phulka": {"calories": 340, "protein": 13, "diabetic_score": 4},
        "dalia-upma-tomato-soup": {"calories": 280, "protein": 9, "diabetic_score": 5},
        "aloo-parantha": {"calories": 380, "protein": 8, "diabetic_score": 2},
        "cheese-corn-toast-tomato-soup": {"calories": 340, "protein": 11, "diabetic_score": 3},
        "idli-sambar-coconut-chutney": {"calories": 250, "protein": 9, "diabetic_score": 4},
        "paneer-tikka-wrap": {"calories": 380, "protein": 15, "diabetic_score": 3},
        "veggie-pizza-homemade-tawa": {"calories": 380, "protein": 12, "diabetic_score": 2},
        "healthy-veggie-burger": {"calories": 350, "protein": 10, "diabetic_score": 3},
        "veggie-burger-potato-wedges": {"calories": 420, "protein": 9, "diabetic_score": 2},
        "jeera-rice-aloo-tamatar": {"calories": 380, "protein": 7, "diabetic_score": 2},
        "veg-pulao-boondi-raita": {"calories": 370, "protein": 8, "diabetic_score": 2},
    }

    # Patch existing meals missing nutrition
    patched = 0
    for meal_id, data in nutrition_data.items():
        result = await db.meals.update_one(
            {"meal_id": meal_id, "calories": {"$exists": False}},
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
