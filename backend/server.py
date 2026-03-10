from fastapi import FastAPI, APIRouter, HTTPException
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone
import random

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Mount static files for serving images
static_dir = ROOT_DIR / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Import FileResponse for serving images
from fastapi.responses import FileResponse

# Image serving endpoint (since /static doesn't route through ingress)
@api_router.get("/images/{image_name}")
async def serve_image(image_name: str):
    """Serve meal images from the static folder"""
    image_path = ROOT_DIR / "static" / "images" / image_name
    if image_path.exists():
        return FileResponse(
            path=str(image_path),
            media_type="image/jpeg",
            headers={"Cache-Control": "public, max-age=86400"}
        )
    raise HTTPException(status_code=404, detail="Image not found")

# Define Models - Updated to match CSV schema
class Meal(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    meal_id: str  # Slug identifier
    meal_name: str
    components: str
    canonical_ingredients: str
    prep_time_min: int
    complexity: str  # Easy, Medium
    jain_safe: bool = True
    primary_meal_type: str  # Breakfast, Lunch, Dinner
    secondary_meal_type: Optional[str] = None
    cuisine: str
    base: str  # Rice, Roti, Other
    notes: str
    image_url: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# User Model
class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    name: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserLogin(BaseModel):
    email: str
    name: str


class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    is_new: bool = False


# Meal History Model
class MealHistoryEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_email: str
    meal_type: str  # breakfast, lunch, dinner
    meal_id: str
    meal_name: str
    meal_image: str
    date: str  # YYYY-MM-DD format
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MealHistoryCreate(BaseModel):
    user_email: str
    meal_type: str
    meal_id: str
    meal_name: str
    meal_image: str
    date: str


class DayHistory(BaseModel):
    date: str
    meals: List[MealHistoryEntry]


# User Action Model - For Personalization Engine
class UserAction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_email: str
    action_type: str  # like, skip, select
    meal_id: str
    meal_name: str
    meal_type: str  # breakfast, lunch, dinner
    cuisine: str
    base: str
    complexity: str
    day_of_week: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserActionCreate(BaseModel):
    user_email: str
    action_type: str  # like, skip, select
    meal_id: str
    meal_name: str
    meal_type: str
    cuisine: str
    base: str
    complexity: str


# User Preferences - Computed from actions
class UserPreferences(BaseModel):
    preferred_cuisines: List[str] = []
    preferred_bases: List[str] = []
    preferred_complexity: List[str] = []
    liked_meal_ids: List[str] = []
    skipped_meal_ids: List[str] = []
    total_actions: int = 0

class MealCreate(BaseModel):
    meal_id: str
    meal_name: str
    components: str
    canonical_ingredients: str
    prep_time_min: int
    complexity: str
    jain_safe: bool = True
    primary_meal_type: str
    secondary_meal_type: Optional[str] = None
    cuisine: str
    base: str
    notes: str
    image_url: str

class RecommendationRequest(BaseModel):
    meal_type: str  # breakfast, lunch, dinner
    day_of_week: Optional[str] = None
    user_email: Optional[str] = None  # For personalization

class RecommendationResponse(BaseModel):
    meal: Meal
    reason: str

class TodaySuggestions(BaseModel):
    breakfast: Optional[Meal] = None
    lunch: Optional[Meal] = None
    dinner: Optional[Meal] = None
    day_of_week: str


# Personalized Meal Response
class PersonalizedMeal(BaseModel):
    meal: Meal
    score: int
    reason: str
    is_personalized: bool = False
    is_new_dish: bool = False  # Added in last 14 days
    is_exploration: bool = False  # Exploration slot dish


class PersonalizedMealsResponse(BaseModel):
    meals: List[PersonalizedMeal]
    user_has_history: bool
    day_of_week: str
    has_new_dishes: bool = False  # Whether any new dishes exist


# User Seen Meals - Track what user has been shown
class UserSeenMeal(BaseModel):
    user_email: str
    meal_id: str
    times_shown: int = 1
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# ============================================
# ML FOUNDATION - DATA MODELS
# ============================================

class RecommendationSource(BaseModel):
    """Tracks which system made the recommendation"""
    source: str = "rules"  # "rules" or "ml"
    model_version: Optional[str] = None
    confidence: float = 1.0  # 0-1, how confident the system is


class UserTestGroup(BaseModel):
    """A/B test group assignment for users"""
    user_email: str
    group: str = "control"  # "control" (rules) or "experiment" (ml)
    assigned_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    

class RecommendationLog(BaseModel):
    """Log each recommendation for ML training and A/B analysis"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_email: str
    meal_id: str
    meal_type: str
    source: str  # "rules" or "ml"
    score: float
    confidence: float
    position: int  # Position shown (1, 2, 3...)
    outcome: Optional[str] = None  # "liked", "skipped", "selected", None (not interacted)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MLConfig(BaseModel):
    """ML system configuration"""
    ml_enabled: bool = False
    min_user_actions_for_ml: int = 15  # User needs this many actions for ML
    min_total_users_for_ml: int = 500  # System needs this many users for ML
    ml_confidence_threshold: float = 0.7  # Only use ML if confidence > this
    experiment_percentage: float = 0.1  # 10% of users in experiment group


class UserTasteProfile(BaseModel):
    """User's taste profile for ML (computed from actions)"""
    user_email: str
    # Cuisine preferences (0-1 scores)
    cuisine_scores: dict = {}
    # Base preferences (0-1 scores)  
    base_scores: dict = {}
    # Complexity preferences (0-1 scores)
    complexity_scores: dict = {}
    # Time-based patterns
    weekday_preferences: dict = {}  # {monday: {cuisine: score}}
    # Meal-specific scores (for collaborative filtering)
    meal_scores: dict = {}  # {meal_id: score}
    # Metadata
    total_actions: int = 0
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MealPopularity(BaseModel):
    """Global meal popularity stats for cold-start"""
    meal_id: str
    times_shown: int = 0
    times_liked: int = 0
    times_selected: int = 0
    times_skipped: int = 0
    like_rate: float = 0.0  # liked / shown
    select_rate: float = 0.0  # selected / shown
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# Default ML configuration
ML_CONFIG = MLConfig()


# ============================================
# DAY-OF-WEEK RECOMMENDATION LOGIC
# ============================================

# Day vibes and preferences
DAY_CONFIG = {
    "monday": {
        "vibe": "Fresh start, simple",
        "prefer_complexity": ["Easy"],
        "prefer_base": ["Rice", "Other"],
        "avoid_base": [],
        "weight_simple": 3,
        "weight_elaborate": 0
    },
    "tuesday": {
        "vibe": "Easy, no-fuss",
        "prefer_complexity": ["Easy"],
        "prefer_base": ["Rice", "Roti", "Other"],
        "avoid_base": [],
        "weight_simple": 2,
        "weight_elaborate": 0
    },
    "wednesday": {
        "vibe": "Mid-week balanced",
        "prefer_complexity": ["Easy", "Medium"],
        "prefer_base": ["Rice", "Roti", "Other"],
        "avoid_base": [],
        "weight_simple": 2,
        "weight_elaborate": 1
    },
    "thursday": {
        "vibe": "Slight variety",
        "prefer_complexity": ["Easy", "Medium"],
        "prefer_base": ["Rice", "Roti", "Other"],
        "avoid_base": [],
        "weight_simple": 1,
        "weight_elaborate": 2
    },
    "friday": {
        "vibe": "Fun & rewarding",
        "prefer_complexity": ["Easy", "Medium"],
        "prefer_base": ["Rice", "Other"],
        "avoid_base": [],
        "weight_simple": 0,
        "weight_elaborate": 3
    },
    "saturday": {
        "vibe": "Relaxed, elaborate",
        "prefer_complexity": ["Easy", "Medium"],
        "prefer_base": ["Rice", "Roti", "Other"],
        "avoid_base": [],
        "weight_simple": 0,
        "weight_elaborate": 3
    },
    "sunday": {
        "vibe": "Comfort, family",
        "prefer_complexity": ["Easy", "Medium"],
        "prefer_base": ["Rice", "Roti", "Other"],
        "avoid_base": [],
        "weight_simple": 1,
        "weight_elaborate": 2
    }
}

# Fun/elaborate meals for Friday-Sunday
FUN_MEALS = [
    "veg-fried-rice-paneer-manchurian-gravy",
    "veg-biryani-raita",
    "pav-bhaji",
    "pav-bhaji-jain-style",
    "paneer-butter-masala-naan",
    "veggie-pizza-homemade-tawa",
    "vegetable-noodles-manchurian",
    "veg-manchurian-fried-rice",
    "masala-dosa-coconut-chutney-sambar",
    "chole-kaddu-sabzi-puri"
]

# Simple meals for Monday-Tuesday
SIMPLE_MEALS = [
    "poha",
    "upma",
    "dal-tadka-jeera-rice-bhindi-fry",
    "jeera-rice-aloo-tamatar",
    "khichdi",
    "dal-fry-jeera-rice-salad",
    "roti-sabzi",
    "tomato-cucumber-sandwich",
    "vegetable-sandwich"
]


def get_recommendation_reason(meal: dict, day_of_week: str, meal_type: str) -> str:
    """Generate a contextual reason for the recommendation"""
    meal_id = meal.get("meal_id", "")
    complexity = meal.get("complexity", "Easy")
    base = meal.get("base", "Other")
    notes = meal.get("notes", "")
    
    reasons = []
    
    # Day-specific reasons
    if day_of_week == "monday":
        if complexity == "Easy":
            reasons.append("Easy start to the week")
        if meal_id in SIMPLE_MEALS:
            reasons.append("Light and energizing for Monday")
    
    elif day_of_week == "tuesday":
        if complexity == "Easy":
            reasons.append("Quick and no-fuss")
        reasons.append("Simple comfort for Tuesday")
    
    elif day_of_week == "wednesday":
        reasons.append("Mid-week balance")
        if base == "Rice":
            reasons.append("Satisfying rice meal")
    
    elif day_of_week == "thursday":
        reasons.append("A little variety today")
        if complexity == "Medium":
            reasons.append("Worth the extra effort")
    
    elif day_of_week == "friday":
        if meal_id in FUN_MEALS:
            reasons.append("Friday treat!")
        reasons.append("You've earned something special")
        if "indo" in meal.get("cuisine", "").lower() or "chinese" in notes.lower():
            reasons.append("Fun Friday vibes")
    
    elif day_of_week == "saturday":
        if complexity == "Medium":
            reasons.append("Weekend indulgence")
        reasons.append("Relaxed Saturday cooking")
        if meal_id in FUN_MEALS:
            reasons.append("Restaurant-style at home")
    
    elif day_of_week == "sunday":
        if meal_type == "breakfast" and complexity == "Medium":
            reasons.append("Leisurely Sunday breakfast")
        if meal_type == "dinner" and meal_id in ["moong-dal-khichdi-ghee-curd", "dal-fry-jeera-rice-salad"]:
            reasons.append("Soothing end to the weekend")
        reasons.append("Comfort food for Sunday")
    
    # Meal-type specific
    if meal_type == "breakfast" and complexity == "Easy":
        reasons.append("Quick morning fuel")
    elif meal_type == "lunch" and base == "Rice":
        reasons.append("Filling afternoon meal")
    elif meal_type == "dinner" and complexity == "Easy":
        reasons.append("Easy on the evening")
    
    # Fallback
    if not reasons:
        if notes:
            reasons.append(notes)
        else:
            reasons = ["A comforting choice", "Simple and satisfying", "Perfect for today"]
    
    return random.choice(reasons)


async def get_recommendation(meal_type: str, day_of_week: str) -> tuple:
    """Get a meal recommendation based on day-of-week logic"""
    
    day_config = DAY_CONFIG.get(day_of_week, DAY_CONFIG["wednesday"])
    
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
    
    # Apply day-based weighting
    weighted_meals = []
    
    for meal in meals:
        weight = 1
        meal_id = meal.get("meal_id", "")
        complexity = meal.get("complexity", "Easy")
        base = meal.get("base", "Other")
        
        # Simple meal bonus for Mon-Tue
        if day_of_week in ["monday", "tuesday"]:
            if meal_id in SIMPLE_MEALS:
                weight += 3
            if complexity == "Easy":
                weight += 2
        
        # Fun meal bonus for Fri-Sat
        if day_of_week in ["friday", "saturday"]:
            if meal_id in FUN_MEALS:
                weight += 4
            if complexity == "Medium":
                weight += 2
        
        # Sunday comfort meals
        if day_of_week == "sunday":
            if meal_type.lower() == "dinner" and complexity == "Easy":
                weight += 2
            if meal_type.lower() == "breakfast" and complexity == "Medium":
                weight += 2
        
        # Base preference bonus
        if base in day_config.get("prefer_base", []):
            weight += 1
        
        # Complexity match
        if complexity in day_config.get("prefer_complexity", ["Easy"]):
            weight += 1
        
        weighted_meals.extend([meal] * weight)
    
    if not weighted_meals:
        weighted_meals = meals
    
    selected_meal = random.choice(weighted_meals)
    reason = get_recommendation_reason(selected_meal, day_of_week, meal_type)
    
    # Handle datetime conversion
    if isinstance(selected_meal.get('created_at'), str):
        selected_meal['created_at'] = datetime.fromisoformat(selected_meal['created_at'])
    
    return selected_meal, reason


# ============================================
# API ROUTES
# ============================================

@api_router.get("/")
async def root():
    return {"message": "Aaj Kya Khayenge - API"}


# ============================================
# AUTH ENDPOINTS
# ============================================

@api_router.post("/auth/login", response_model=UserResponse)
async def login_or_register(user_input: UserLogin):
    """Login existing user or register new user"""
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_input.email.lower()}, {"_id": 0})
    
    if existing_user:
        # User exists - return existing
        return UserResponse(
            id=existing_user["id"],
            email=existing_user["email"],
            name=existing_user["name"],
            is_new=False
        )
    
    # New user - create account
    new_user = User(
        email=user_input.email.lower(),
        name=user_input.name
    )
    
    doc = new_user.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.users.insert_one(doc)
    
    return UserResponse(
        id=new_user.id,
        email=new_user.email,
        name=new_user.name,
        is_new=True
    )


# ============================================
# MEAL HISTORY ENDPOINTS
# ============================================

@api_router.post("/history")
async def save_meal_history(entry: MealHistoryCreate):
    """Save a meal selection to history"""
    # Check if entry already exists for this user, date, and meal_type
    existing = await db.meal_history.find_one({
        "user_email": entry.user_email.lower(),
        "date": entry.date,
        "meal_type": entry.meal_type.lower()
    })
    
    if existing:
        # Update existing entry
        await db.meal_history.update_one(
            {"_id": existing["_id"]},
            {"$set": {
                "meal_id": entry.meal_id,
                "meal_name": entry.meal_name,
                "meal_image": entry.meal_image,
                "created_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        return {"message": "History updated", "updated": True}
    
    # Create new entry
    history_entry = MealHistoryEntry(
        user_email=entry.user_email.lower(),
        meal_type=entry.meal_type.lower(),
        meal_id=entry.meal_id,
        meal_name=entry.meal_name,
        meal_image=entry.meal_image,
        date=entry.date
    )
    
    doc = history_entry.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.meal_history.insert_one(doc)
    return {"message": "History saved", "created": True}


@api_router.get("/history/{user_email}")
async def get_meal_history(user_email: str, limit: int = 30):
    """Get meal history for a user, grouped by date"""
    entries = await db.meal_history.find(
        {"user_email": user_email.lower()},
        {"_id": 0}
    ).sort("date", -1).limit(limit * 3).to_list(limit * 3)  # 3 meals per day max
    
    # Group by date
    history_by_date = {}
    for entry in entries:
        date = entry["date"]
        if date not in history_by_date:
            history_by_date[date] = []
        history_by_date[date].append(entry)
    
    # Convert to list format
    result = [
        {"date": date, "meals": meals}
        for date, meals in sorted(history_by_date.items(), reverse=True)
    ][:limit]
    
    return result


# ============================================
# USER ACTIONS ENDPOINTS (For Personalization)
# ============================================

@api_router.post("/actions")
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
        day_of_week=datetime.now(timezone.utc).strftime("%A").lower()
    )
    
    doc = user_action.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    
    await db.user_actions.insert_one(doc)
    return {"message": "Action saved", "action_type": action.action_type}


class SeenMealsRequest(BaseModel):
    user_email: str
    meal_ids: List[str]


@api_router.post("/seen")
async def track_seen_meals(request: SeenMealsRequest):
    """Track which meals a user has been shown (for discovery/exploration)"""
    user_email = request.user_email.lower()
    now = datetime.now(timezone.utc)
    
    for meal_id in request.meal_ids:
        # Upsert: update if exists, insert if not
        await db.user_seen_meals.update_one(
            {"user_email": user_email, "meal_id": meal_id},
            {
                "$set": {"last_seen": now.isoformat()},
                "$inc": {"times_shown": 1},
                "$setOnInsert": {
                    "first_seen": now.isoformat(),
                    "user_email": user_email,
                    "meal_id": meal_id
                }
            },
            upsert=True
        )
    
    return {"message": f"Tracked {len(request.meal_ids)} meals as seen"}


@api_router.get("/actions/{user_email}/preferences", response_model=UserPreferences)
async def get_user_preferences(user_email: str):
    """Get computed user preferences from their action history"""
    actions = await db.user_actions.find(
        {"user_email": user_email.lower()},
        {"_id": 0}
    ).to_list(1000)
    
    if not actions:
        return UserPreferences()
    
    # Count preferences from actions
    cuisine_scores = {}
    base_scores = {}
    complexity_scores = {}
    liked_meals = set()
    skipped_meals = set()
    
    for action in actions:
        action_type = action.get("action_type", "")
        cuisine = action.get("cuisine", "")
        base = action.get("base", "")
        complexity = action.get("complexity", "")
        meal_id = action.get("meal_id", "")
        
        # Weight: select=3, like=2, skip=-1
        if action_type == "select":
            weight = 3
            liked_meals.add(meal_id)
        elif action_type == "like":
            weight = 2
            liked_meals.add(meal_id)
        elif action_type == "skip":
            weight = -1
            skipped_meals.add(meal_id)
        else:
            weight = 0
        
        if cuisine:
            cuisine_scores[cuisine] = cuisine_scores.get(cuisine, 0) + weight
        if base:
            base_scores[base] = base_scores.get(base, 0) + weight
        if complexity:
            complexity_scores[complexity] = complexity_scores.get(complexity, 0) + weight
    
    # Sort by score and get top preferences
    preferred_cuisines = sorted(cuisine_scores.keys(), key=lambda x: cuisine_scores[x], reverse=True)[:3]
    preferred_bases = sorted(base_scores.keys(), key=lambda x: base_scores[x], reverse=True)[:2]
    preferred_complexity = sorted(complexity_scores.keys(), key=lambda x: complexity_scores[x], reverse=True)[:2]
    
    return UserPreferences(
        preferred_cuisines=preferred_cuisines,
        preferred_bases=preferred_bases,
        preferred_complexity=preferred_complexity,
        liked_meal_ids=list(liked_meals),
        skipped_meal_ids=list(skipped_meals),
        total_actions=len(actions)
    )


# ============================================
# PERSONALIZATION ENGINE
# ============================================

async def get_personalized_score(meal: dict, user_email: str) -> int:
    """
    Calculate personalization score for a meal based on user's history.
    Returns a score that can be added to the day-of-week weight.
    
    Score ranges: -5 to +10
    """
    if not user_email:
        return 0
    
    # Get user preferences
    prefs = await get_user_preferences(user_email)
    
    if prefs.total_actions == 0:
        return 0  # No history, no personalization
    
    score = 0
    meal_id = meal.get("meal_id", "")
    cuisine = meal.get("cuisine", "")
    base = meal.get("base", "")
    complexity = meal.get("complexity", "")
    
    # Previously liked meal - big bonus
    if meal_id in prefs.liked_meal_ids:
        score += 4
    
    # Previously skipped - penalty
    if meal_id in prefs.skipped_meal_ids:
        score -= 3
    
    # Preferred cuisine match
    if cuisine in prefs.preferred_cuisines:
        cuisine_rank = prefs.preferred_cuisines.index(cuisine)
        score += (3 - cuisine_rank)  # Top cuisine = +3, second = +2, third = +1
    
    # Preferred base match
    if base in prefs.preferred_bases:
        base_rank = prefs.preferred_bases.index(base)
        score += (2 - base_rank)  # Top base = +2, second = +1
    
    # Preferred complexity match
    if complexity in prefs.preferred_complexity:
        score += 1
    
    return score


async def get_recommendation_with_personalization(meal_type: str, day_of_week: str, user_email: str = None) -> tuple:
    """
    Get a meal recommendation combining:
    1. Personalization score (user history)
    2. Day-of-week score (existing logic)
    
    Personalization is ADDITIVE to day-of-week, not replacement.
    """
    day_config = DAY_CONFIG.get(day_of_week, DAY_CONFIG["wednesday"])
    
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
    
    # Calculate combined scores for each meal
    scored_meals = []
    
    for meal in meals:
        # Day-of-week score (existing logic)
        day_score = 1
        meal_id = meal.get("meal_id", "")
        complexity = meal.get("complexity", "Easy")
        base = meal.get("base", "Other")
        
        if day_of_week in ["monday", "tuesday"]:
            if meal_id in SIMPLE_MEALS:
                day_score += 3
            if complexity == "Easy":
                day_score += 2
        
        if day_of_week in ["friday", "saturday"]:
            if meal_id in FUN_MEALS:
                day_score += 4
            if complexity == "Medium":
                day_score += 2
        
        if day_of_week == "sunday":
            if meal_type.lower() == "dinner" and complexity == "Easy":
                day_score += 2
            if meal_type.lower() == "breakfast" and complexity == "Medium":
                day_score += 2
        
        if base in day_config.get("prefer_base", []):
            day_score += 1
        
        if complexity in day_config.get("prefer_complexity", ["Easy"]):
            day_score += 1
        
        # Personalization score (NEW)
        personal_score = await get_personalized_score(meal, user_email) if user_email else 0
        
        # Combined score
        total_score = day_score + personal_score
        
        # Ensure minimum score of 1
        total_score = max(1, total_score)
        
        scored_meals.append((meal, total_score, personal_score > 0))
    
    # Create weighted list
    weighted_meals = []
    has_personalization = False
    
    for meal, score, is_personalized in scored_meals:
        weighted_meals.extend([meal] * score)
        if is_personalized:
            has_personalization = True
    
    if not weighted_meals:
        weighted_meals = meals
    
    selected_meal = random.choice(weighted_meals)
    
    # Generate reason
    reason = get_recommendation_reason(selected_meal, day_of_week, meal_type)
    
    # Add personalization hint to reason if applicable
    if has_personalization and user_email:
        prefs = await get_user_preferences(user_email)
        if selected_meal.get("meal_id") in prefs.liked_meal_ids:
            reason = "You loved this before!"
        elif selected_meal.get("cuisine") in prefs.preferred_cuisines[:1]:
            reason = f"Based on your taste for {selected_meal.get('cuisine')} cuisine"
    
    if isinstance(selected_meal.get('created_at'), str):
        selected_meal['created_at'] = datetime.fromisoformat(selected_meal['created_at'])
    
    return selected_meal, reason

@api_router.get("/meals", response_model=List[Meal])
async def get_all_meals(meal_type: Optional[str] = None):
    """Get all meals, optionally filtered by meal type"""
    if meal_type:
        query = {
            "$or": [
                {"primary_meal_type": meal_type.capitalize()},
                {"secondary_meal_type": meal_type.capitalize()}
            ]
        }
    else:
        query = {}
    
    meals = await db.meals.find(query, {"_id": 0}).to_list(1000)
    
    for meal in meals:
        if isinstance(meal.get('created_at'), str):
            meal['created_at'] = datetime.fromisoformat(meal['created_at'])
    
    return meals


@api_router.get("/meals/personalized", response_model=PersonalizedMealsResponse)
async def get_personalized_meals(meal_type: str, user_email: Optional[str] = None):
    """
    Get meals sorted by personalization score.
    Combines Day-of-Week logic + User Preferences + Variety Protection + New Dish Discovery.
    """
    day_of_week = datetime.now(timezone.utc).strftime("%A").lower()
    day_config = DAY_CONFIG.get(day_of_week, DAY_CONFIG["wednesday"])
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    now = datetime.now(timezone.utc)
    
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
    
    # Get user preferences if email provided
    user_prefs = None
    user_has_history = False
    recent_meals = {}  # meal_id -> days_ago
    user_seen_meals = set()  # meal_ids user has seen before
    
    if user_email:
        user_prefs = await get_user_preferences(user_email)
        user_has_history = user_prefs.total_actions > 0
        
        # Get meals user has seen before
        seen_records = await db.user_seen_meals.find(
            {"user_email": user_email.lower()},
            {"_id": 0, "meal_id": 1}
        ).to_list(500)
        user_seen_meals = {r["meal_id"] for r in seen_records}
        
        # Get recent meal history for variety protection (last 7 days)
        recent_history = await db.meal_history.find(
            {"user_email": user_email.lower()},
            {"_id": 0, "meal_id": 1, "date": 1}
        ).sort("date", -1).limit(21).to_list(21)  # 3 meals x 7 days
        
        # Calculate days ago for each meal
        for entry in recent_history:
            meal_id = entry.get("meal_id", "")
            meal_date = entry.get("date", "")
            if meal_id and meal_date:
                try:
                    entry_date = datetime.strptime(meal_date, "%Y-%m-%d")
                    today_date = datetime.strptime(today, "%Y-%m-%d")
                    days_ago = (today_date - entry_date).days
                    # Only track if not already tracked or if this is more recent
                    if meal_id not in recent_meals or days_ago < recent_meals[meal_id]:
                        recent_meals[meal_id] = days_ago
                except (ValueError, TypeError):
                    pass
    
    # Score each meal
    scored_meals = []
    
    for meal in meals:
        meal_id = meal.get("meal_id", "")
        complexity = meal.get("complexity", "Easy")
        base = meal.get("base", "Other")
        cuisine = meal.get("cuisine", "")
        
        # Layer 1: Day-of-Week Score
        day_score = 1  # Base score
        
        # Monday/Tuesday: Boost simple meals
        if day_of_week in ["monday", "tuesday"]:
            if meal_id in SIMPLE_MEALS:
                day_score += 3
            if complexity == "Easy":
                day_score += 2
        
        # Friday/Saturday: Boost fun meals
        if day_of_week in ["friday", "saturday"]:
            if meal_id in FUN_MEALS:
                day_score += 4
            if complexity == "Medium":
                day_score += 2
        
        # Sunday comfort
        if day_of_week == "sunday":
            if meal_type.lower() == "dinner" and complexity == "Easy":
                day_score += 2
            if meal_type.lower() == "breakfast" and complexity == "Medium":
                day_score += 2
        
        # Base/Complexity match
        if base in day_config.get("prefer_base", []):
            day_score += 1
        if complexity in day_config.get("prefer_complexity", ["Easy"]):
            day_score += 1
        
        # Layer 2: Personalization Score
        personal_score = 0
        is_personalized = False
        personal_reason = None
        
        if user_prefs and user_has_history:
            # Previously liked/selected meal - big bonus
            if meal_id in user_prefs.liked_meal_ids:
                personal_score += 4
                is_personalized = True
                personal_reason = "You loved this before!"
            
            # Previously skipped - penalty
            if meal_id in user_prefs.skipped_meal_ids:
                personal_score -= 3
                is_personalized = True
            
            # Preferred cuisine match
            if cuisine in user_prefs.preferred_cuisines:
                cuisine_rank = user_prefs.preferred_cuisines.index(cuisine)
                bonus = 3 - cuisine_rank  # Top = +3, second = +2, third = +1
                personal_score += bonus
                if not personal_reason and bonus >= 2:
                    personal_reason = f"Based on your taste for {cuisine}"
                is_personalized = True
            
            # Preferred base match
            if base in user_prefs.preferred_bases:
                base_rank = user_prefs.preferred_bases.index(base)
                personal_score += (2 - base_rank)
                is_personalized = True
            
            # Preferred complexity match
            if complexity in user_prefs.preferred_complexity:
                personal_score += 1
                is_personalized = True
        
        # Layer 3: Variety Protection Score
        variety_penalty = 0
        variety_reason = None
        
        if meal_id in recent_meals:
            days_ago = recent_meals[meal_id]
            if days_ago == 0:
                # Selected today - strong penalty (avoid same meal twice)
                variety_penalty = -8
                variety_reason = "Had this today"
            elif days_ago <= 2:
                # Selected 1-2 days ago - moderate penalty
                variety_penalty = -4
                variety_reason = "Had this recently"
            elif days_ago <= 4:
                # Selected 3-4 days ago - small penalty
                variety_penalty = -2
            # 5+ days ago - no penalty, enough variety
        
        # Layer 4: New Dish Discovery Score
        discovery_score = 0
        is_new_dish = False
        discovery_reason = None
        
        # Check if dish is new (added in last 14 days)
        created_at = meal.get('created_at')
        if created_at:
            if isinstance(created_at, str):
                try:
                    created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                except (ValueError, TypeError):
                    created_at = None
            
            if created_at:
                days_since_added = (now - created_at).days
                if days_since_added <= 7:
                    discovery_score += 5  # Very new dish - big boost
                    is_new_dish = True
                    discovery_reason = "New this week!"
                elif days_since_added <= 14:
                    discovery_score += 3  # Fairly new dish
                    is_new_dish = True
                    discovery_reason = "Recently added"
        
        # Check if user has never seen this dish
        never_seen = False
        if user_email and meal_id not in user_seen_meals:
            discovery_score += 2  # Boost unseen dishes
            never_seen = True
            if not discovery_reason:
                discovery_reason = "Haven't tried this yet"
        
        # Combined score
        total_score = day_score + personal_score + variety_penalty + discovery_score
        
        # Generate reason (priority: variety warning > personal > new dish > never seen > default)
        if variety_reason and variety_penalty <= -4:
            reason = variety_reason
            is_personalized = True
        elif personal_reason:
            # Personal reasons (liked before, cuisine preference) take priority
            reason = personal_reason
        elif is_new_dish and discovery_reason:
            # New dish reasons
            reason = discovery_reason
            is_personalized = True
        elif never_seen and discovery_reason:
            # "Haven't tried" is lowest priority personalized reason
            reason = discovery_reason
            is_personalized = True
        else:
            reason = get_recommendation_reason(meal, day_of_week, meal_type)
        
        # Handle datetime
        if isinstance(meal.get('created_at'), str):
            meal['created_at'] = datetime.fromisoformat(meal['created_at'])
        
        scored_meals.append(PersonalizedMeal(
            meal=Meal(**meal),
            score=total_score,
            reason=reason,
            is_personalized=is_personalized,
            is_new_dish=is_new_dish,
            is_exploration=never_seen and not is_new_dish
        ))
    
    # Sort by score (highest first), add small randomness for variety
    scored_meals.sort(key=lambda x: (x.score, random.random()), reverse=True)
    
    # Exploration Slot: Ensure at least one new/unseen dish in top 3
    # Find dishes that are new or never seen by user
    exploration_candidates = [m for m in scored_meals[3:] if m.is_new_dish or m.is_exploration]
    
    # If we have exploration candidates and none in top 3, swap one in
    top_3_has_discovery = any(m.is_new_dish or m.is_exploration for m in scored_meals[:3])
    
    if exploration_candidates and not top_3_has_discovery and len(scored_meals) >= 3:
        # Pick a random exploration candidate
        exploration_meal = random.choice(exploration_candidates[:5])  # From top 5 candidates
        exploration_meal.reason = "✨ " + exploration_meal.reason  # Mark as exploration
        
        # Remove from current position and insert at position 3 (slot 3)
        scored_meals.remove(exploration_meal)
        scored_meals.insert(2, exploration_meal)  # Index 2 = 3rd position
    
    # Check if there are any new dishes
    has_new_dishes = any(m.is_new_dish for m in scored_meals)
    
    return PersonalizedMealsResponse(
        meals=scored_meals,
        user_has_history=user_has_history,
        day_of_week=day_of_week,
        has_new_dishes=has_new_dishes
    )


@api_router.get("/meals/{meal_id}", response_model=Meal)
async def get_meal(meal_id: str):
    """Get a specific meal by ID"""
    meal = await db.meals.find_one({"meal_id": meal_id}, {"_id": 0})
    if not meal:
        meal = await db.meals.find_one({"id": meal_id}, {"_id": 0})
    if not meal:
        raise HTTPException(status_code=404, detail="Meal not found")
    
    if isinstance(meal.get('created_at'), str):
        meal['created_at'] = datetime.fromisoformat(meal['created_at'])
    
    return meal

@api_router.post("/meals", response_model=Meal)
async def create_meal(meal_input: MealCreate):
    """Create a new meal"""
    meal_dict = meal_input.model_dump()
    meal_obj = Meal(**meal_dict)
    
    doc = meal_obj.model_dump()
    doc['created_at'] = doc['created_at'].isoformat()
    
    await db.meals.insert_one(doc)
    return meal_obj


@api_router.post("/recommend", response_model=RecommendationResponse)
async def get_meal_recommendation(request: RecommendationRequest):
    """Get a meal recommendation based on meal type, day, and user preferences"""
    day_of_week = request.day_of_week or datetime.now(timezone.utc).strftime("%A").lower()
    
    # Use personalized recommendation if user_email provided
    if request.user_email:
        meal_dict, reason = await get_recommendation_with_personalization(
            request.meal_type, 
            day_of_week, 
            request.user_email
        )
    else:
        meal_dict, reason = await get_recommendation(request.meal_type, day_of_week)
    
    if not meal_dict:
        raise HTTPException(status_code=404, detail="No meals found for recommendation")
    
    return RecommendationResponse(meal=Meal(**meal_dict), reason=reason)

@api_router.get("/today", response_model=TodaySuggestions)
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
        day_of_week=day_of_week.capitalize()
    )


# ============================================
# SEED DATABASE - All 50 Meals
# ============================================

@api_router.post("/seed")
async def seed_database():
    """Seed the database with all meals from CSV"""
    
    # Check if already seeded
    count = await db.meals.count_documents({})
    if count > 0:
        return {"message": f"Database already has {count} meals", "seeded": False}
    
    # All 50 meals with verified images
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
    return {"message": f"Seeded {len(meals)} meals", "seeded": True, "count": len(meals)}


@api_router.post("/fix-images")
async def fix_meal_images():
    """Fix broken image URLs by updating them from the seed data"""
    
    # Map of meal_id to correct image_url (from seed data)
    image_fixes = {
        "poha": "https://images.pexels.com/photos/20408460/pexels-photo-20408460.jpeg",
        "upma": "https://images.pexels.com/photos/20408455/pexels-photo-20408455.jpeg",
        "idli-chutney-sambar": "https://images.unsplash.com/photo-1630383249896-424e482df921?w=800",
        "vegetable-sandwich": "https://images.pexels.com/photos/5713744/pexels-photo-5713744.jpeg",
        "oats-upma": "https://images.pexels.com/photos/20408458/pexels-photo-20408458.jpeg",
        "aloo-paratha-dahi": "https://images.pexels.com/photos/12737919/pexels-photo-12737919.jpeg",
        "tomato-cucumber-sandwich": "https://images.pexels.com/photos/6467/food-vegetables-meal-breakfast.jpg",
        "avocado-toast": "https://images.pexels.com/photos/1351238/pexels-photo-1351238.jpeg",
        "aloo-parantha": "https://images.pexels.com/photos/33428723/pexels-photo-33428723.jpeg",
        "paneer-parantha": "https://images.pexels.com/photos/35079296/pexels-photo-35079296.jpeg",
        "healthy-veggie-burger": "https://images.pexels.com/photos/7809785/pexels-photo-7809785.jpeg",
        "bread-pizza": "https://images.pexels.com/photos/4203044/pexels-photo-4203044.jpeg",
        "uttapam": "https://images.pexels.com/photos/20422130/pexels-photo-20422130.jpeg",
        "seviyan": "https://images.pexels.com/photos/6363501/pexels-photo-6363501.jpeg",
        "jeera-rice-aloo-tamatar": "https://images.pexels.com/photos/28674713/pexels-photo-28674713.jpeg",
        "dal-tadka-jeera-rice-bhindi-fry": "https://images.pexels.com/photos/28674561/pexels-photo-28674561.jpeg",
        "chole-plain-rice": "https://images.pexels.com/photos/9345647/pexels-photo-9345647.jpeg",
        "vegetable-pulao-boondi-raita": "https://images.unsplash.com/photo-1645177628172-a94c1f96e6db?w=800",
        "lauki-chana-dal-phulka": "https://images.pexels.com/photos/28674557/pexels-photo-28674557.jpeg",
        "mix-veg-curry-paratha": "https://images.pexels.com/photos/12737799/pexels-photo-12737799.jpeg",
        "paneer-bhurji-paratha": "https://images.pexels.com/photos/29850004/pexels-photo-29850004.jpeg",
        "ghiya-tomato-curry-rice": "https://images.pexels.com/photos/35041645/pexels-photo-35041645.jpeg",
        "veg-roll-paneer-mix-veg-green-chutney": "https://images.pexels.com/photos/7809785/pexels-photo-7809785.jpeg",
        "idli-sambar-coconut-chutney": "https://images.pexels.com/photos/14831540/pexels-photo-14831540.jpeg",
        "chole-kaddu-sabzi-puri": "https://images.pexels.com/photos/9287035/pexels-photo-9287035.jpeg",
        "pav-bhaji-jain-style": "https://images.unsplash.com/photo-1619193100179-af4cc742ed3e?w=800",
        "veg-fried-rice-paneer-manchurian-gravy": "https://images.pexels.com/photos/29631489/pexels-photo-29631489.jpeg",
        "veggie-burger-potato-wedges": "https://images.pexels.com/photos/7837694/pexels-photo-7837694.jpeg",
        "rajma-rice": "https://images.pexels.com/photos/8992843/pexels-photo-8992843.jpeg",
        "kadhi-jeera-rice": "https://images.pexels.com/photos/35175194/pexels-photo-35175194.jpeg",
        "tawa-pulao-curd": "https://images.pexels.com/photos/34682732/pexels-photo-34682732.jpeg",
        "aloo-gobi-paratha": "https://images.unsplash.com/photo-1642821372787-a18060c5a982?w=800",
        "veg-biryani-raita": "https://images.pexels.com/photos/29631417/pexels-photo-29631417.jpeg",
        "paneer-butter-masala-naan": "https://images.pexels.com/photos/12737799/pexels-photo-12737799.jpeg",
        "veg-pulao-boondi-raita": "https://images.pexels.com/photos/35041654/pexels-photo-35041654.jpeg",
        "dum-aloo-jeera-rice": "https://images.pexels.com/photos/33643298/pexels-photo-33643298.jpeg",
        "moong-dal-khichdi-ghee-curd": "https://images.pexels.com/photos/6363498/pexels-photo-6363498.jpeg",
        "veg-manchurian-fried-rice": "https://images.pexels.com/photos/31783383/pexels-photo-31783383.jpeg",
        "palak-paneer-phulka": "https://images.unsplash.com/photo-1767114915936-745dd372f1d8?w=800",
        "lauki-kofta-curry-jeera-rice": "https://images.pexels.com/photos/26244108/pexels-photo-26244108.jpeg",
        "masala-paratha-dahi-pickle": "https://images.pexels.com/photos/35079296/pexels-photo-35079296.jpeg",
        "aloo-paratha-sabzi": "https://images.pexels.com/photos/12737919/pexels-photo-12737919.jpeg",
        "dalia-upma-tomato-soup": "https://images.pexels.com/photos/20408458/pexels-photo-20408458.jpeg",
        "chole-paratha": "https://images.pexels.com/photos/11818239/pexels-photo-11818239.jpeg",
        "pav-bhaji": "https://images.unsplash.com/photo-1619193099710-e54f2e2f1b28?w=800",
        "dal-fry-jeera-rice-salad": "https://images.pexels.com/photos/4595313/pexels-photo-4595313.jpeg",
        "veggie-pizza-homemade-tawa": "https://images.pexels.com/photos/4203044/pexels-photo-4203044.jpeg",
        "vegetable-noodles-manchurian": "https://images.pexels.com/photos/34170982/pexels-photo-34170982.jpeg",
        "masala-dosa-coconut-chutney-sambar": "https://images.pexels.com/photos/12392915/pexels-photo-12392915.jpeg",
        "set-dosa-vegetable-kurma": "https://images.pexels.com/photos/20422138/pexels-photo-20422138.jpeg",
        "cheese-corn-toast-tomato-soup": "https://images.pexels.com/photos/10893997/pexels-photo-10893997.jpeg",
        "paneer-tikka-wrap": "https://images.pexels.com/photos/7809785/pexels-photo-7809785.jpeg"
    }
    
    updated_count = 0
    not_found = []
    
    for meal_id, new_image_url in image_fixes.items():
        result = await db.meals.update_one(
            {"meal_id": meal_id},
            {"$set": {"image_url": new_image_url}}
        )
        if result.modified_count > 0:
            updated_count += 1
        elif result.matched_count == 0:
            not_found.append(meal_id)
    
    return {
        "message": f"Updated {updated_count} meal images",
        "updated_count": updated_count,
        "not_found_meals": not_found
    }


# ============================================
# ML FOUNDATION ENDPOINTS
# ============================================

@api_router.get("/ml/status")
async def get_ml_status():
    """Get current ML system status and readiness"""
    # Count total users with actions
    users_with_actions = await db.user_actions.distinct("user_email")
    total_users = len(users_with_actions)
    
    # Count total actions
    total_actions = await db.user_actions.count_documents({})
    
    # Get ML config
    config = ML_CONFIG
    
    # Determine if ML is ready
    ml_ready = (
        total_users >= config.min_total_users_for_ml and
        total_actions >= config.min_total_users_for_ml * config.min_user_actions_for_ml
    )
    
    return {
        "ml_enabled": config.ml_enabled,
        "ml_ready": ml_ready,
        "current_engine": "rules",  # Always rules for now
        "stats": {
            "total_users": total_users,
            "total_actions": total_actions,
            "avg_actions_per_user": round(total_actions / max(total_users, 1), 1)
        },
        "thresholds": {
            "min_users_needed": config.min_total_users_for_ml,
            "min_actions_per_user": config.min_user_actions_for_ml,
            "confidence_threshold": config.ml_confidence_threshold
        },
        "progress": {
            "users_progress": f"{total_users}/{config.min_total_users_for_ml}",
            "users_percentage": min(100, round(total_users / config.min_total_users_for_ml * 100, 1))
        }
    }


@api_router.get("/ml/user/{user_email}/profile")
async def get_user_taste_profile(user_email: str):
    """Get or compute a user's taste profile for ML"""
    user_email = user_email.lower()
    
    # Get all user actions
    actions = await db.user_actions.find(
        {"user_email": user_email},
        {"_id": 0}
    ).to_list(1000)
    
    if not actions:
        return {
            "user_email": user_email,
            "has_profile": False,
            "message": "No actions found - profile cannot be computed"
        }
    
    # Compute taste profile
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
        
        # Weight by action type
        if action_type == "select":
            weight = 3.0
        elif action_type == "like":
            weight = 2.0
        elif action_type == "skip":
            weight = -1.0
        else:
            weight = 0
        
        # Accumulate scores
        if cuisine:
            cuisine_scores[cuisine] = cuisine_scores.get(cuisine, 0) + weight
        if base:
            base_scores[base] = base_scores.get(base, 0) + weight
        if complexity:
            complexity_scores[complexity] = complexity_scores.get(complexity, 0) + weight
        if meal_id:
            meal_scores[meal_id] = meal_scores.get(meal_id, 0) + weight
        
        # Track weekday patterns
        if day and cuisine:
            if day not in weekday_patterns:
                weekday_patterns[day] = {}
            weekday_patterns[day][cuisine] = weekday_patterns[day].get(cuisine, 0) + weight
    
    # Normalize scores to 0-1 range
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
            "weekday_patterns": weekday_patterns
        },
        "ml_ready": len(actions) >= ML_CONFIG.min_user_actions_for_ml
    }


@api_router.get("/ml/meals/popularity")
async def get_meal_popularity():
    """Get global meal popularity stats (for cold-start recommendations)"""
    # Aggregate action counts per meal
    pipeline = [
        {
            "$group": {
                "_id": "$meal_id",
                "meal_name": {"$first": "$meal_name"},
                "total_actions": {"$sum": 1},
                "likes": {
                    "$sum": {"$cond": [{"$eq": ["$action_type", "like"]}, 1, 0]}
                },
                "selects": {
                    "$sum": {"$cond": [{"$eq": ["$action_type", "select"]}, 1, 0]}
                },
                "skips": {
                    "$sum": {"$cond": [{"$eq": ["$action_type", "skip"]}, 1, 0]}
                }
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
                "like_rate": {
                    "$cond": [
                        {"$gt": ["$total_actions", 0]},
                        {"$divide": ["$likes", "$total_actions"]},
                        0
                    ]
                },
                "select_rate": {
                    "$cond": [
                        {"$gt": ["$total_actions", 0]},
                        {"$divide": ["$selects", "$total_actions"]},
                        0
                    ]
                },
                "skip_rate": {
                    "$cond": [
                        {"$gt": ["$total_actions", 0]},
                        {"$divide": ["$skips", "$total_actions"]},
                        0
                    ]
                },
                "score": {
                    "$add": [
                        {"$multiply": ["$selects", 3]},
                        {"$multiply": ["$likes", 2]},
                        {"$multiply": ["$skips", -1]}
                    ]
                }
            }
        },
        {"$sort": {"score": -1}}
    ]
    
    results = await db.user_actions.aggregate(pipeline).to_list(100)
    
    return {
        "total_meals_with_data": len(results),
        "top_meals": results[:10],
        "bottom_meals": results[-5:] if len(results) > 5 else [],
        "message": "Use top_meals for cold-start recommendations (new users)"
    }


@api_router.post("/ml/log")
async def log_recommendation(
    user_email: str,
    meal_id: str,
    meal_type: str,
    source: str = "rules",
    score: float = 0,
    confidence: float = 1.0,
    position: int = 1
):
    """Log a recommendation event for A/B testing and ML training"""
    log_entry = RecommendationLog(
        user_email=user_email.lower(),
        meal_id=meal_id,
        meal_type=meal_type,
        source=source,
        score=score,
        confidence=confidence,
        position=position
    )
    
    doc = log_entry.model_dump()
    doc['timestamp'] = doc['timestamp'].isoformat()
    
    await db.recommendation_logs.insert_one(doc)
    return {"message": "Recommendation logged", "id": log_entry.id}


@api_router.post("/ml/log/{log_id}/outcome")
async def update_recommendation_outcome(log_id: str, outcome: str):
    """Update the outcome of a recommendation (liked, skipped, selected)"""
    result = await db.recommendation_logs.update_one(
        {"id": log_id},
        {"$set": {"outcome": outcome}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Log entry not found")
    
    return {"message": "Outcome updated", "outcome": outcome}


@api_router.get("/ml/ab/stats")
async def get_ab_test_stats():
    """Get A/B test statistics comparing rules vs ML recommendations"""
    # Get stats for rules-based recommendations
    rules_pipeline = [
        {"$match": {"source": "rules", "outcome": {"$ne": None}}},
        {
            "$group": {
                "_id": "$outcome",
                "count": {"$sum": 1}
            }
        }
    ]
    
    # Get stats for ML recommendations  
    ml_pipeline = [
        {"$match": {"source": "ml", "outcome": {"$ne": None}}},
        {
            "$group": {
                "_id": "$outcome",
                "count": {"$sum": 1}
            }
        }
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
            "skip_rate": round(outcomes.get("skipped", 0) / total * 100, 1)
        }
    
    rules_rates = calc_rates(rules_stats)
    ml_rates = calc_rates(ml_stats)
    
    # Determine winner
    winner = "insufficient_data"
    if rules_rates["total"] >= 100 and ml_rates["total"] >= 100:
        rules_score = rules_rates["select_rate"] * 2 + rules_rates["like_rate"]
        ml_score = ml_rates["select_rate"] * 2 + ml_rates["like_rate"]
        winner = "ml" if ml_score > rules_score * 1.1 else "rules"  # ML needs to be 10% better
    
    return {
        "rules_engine": rules_rates,
        "ml_engine": ml_rates,
        "winner": winner,
        "recommendation": "Switch to ML" if winner == "ml" else "Keep using rules",
        "note": "ML needs to outperform rules by 10% to be recommended"
    }


@api_router.get("/ml/export/training-data")
async def export_training_data(limit: int = 10000):
    """Export anonymized training data for ML model training"""
    # Get all user actions (anonymized)
    actions = await db.user_actions.find(
        {},
        {"_id": 0, "user_email": 1, "meal_id": 1, "action_type": 1, 
         "cuisine": 1, "base": 1, "complexity": 1, "day_of_week": 1}
    ).limit(limit).to_list(limit)
    
    # Create user ID mapping (anonymize emails)
    email_to_id = {}
    for action in actions:
        email = action.get("user_email", "")
        if email not in email_to_id:
            email_to_id[email] = f"user_{len(email_to_id) + 1}"
        action["user_id"] = email_to_id[email]
        del action["user_email"]
    
    # Get unique meals and users
    unique_meals = list(set(a["meal_id"] for a in actions))
    unique_users = list(email_to_id.values())
    
    return {
        "total_interactions": len(actions),
        "unique_users": len(unique_users),
        "unique_meals": len(unique_meals),
        "interactions": actions,
        "format": "Ready for collaborative filtering (user_id, meal_id, action_type)"
    }


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
