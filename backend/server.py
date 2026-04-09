from fastapi import FastAPI, APIRouter, HTTPException, Request, UploadFile, File, Form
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
import hashlib
import secrets
import re

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Admin credentials (hashed password)
ADMIN_EMAIL = "pallav.modi@gmail.com"
ADMIN_PASSWORD_HASH = hashlib.sha256("Khuma83@".encode()).hexdigest()
admin_tokens = {}  # Simple in-memory token storage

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



# Helper: Get member by user_id
async def get_member_by_user_id(user_id: str) -> Optional[dict]:
    """Fetch the member document linked to a user_id. Returns None if not found."""
    member = await db.members.find_one({"user_id": user_id}, {"_id": 0})
    return member


# Helper: Normalize ingredient string
def normalize_ingredient(raw: str) -> str:
    """Trim, lowercase, collapse spaces, replace spaces with underscore."""
    s = raw.strip().lower()
    s = re.sub(r'\s+', ' ', s)  # collapse multiple spaces
    s = s.replace(' ', '_')
    return s


# Helper: Get the full ingredient universe from meals
async def get_ingredient_universe() -> set:
    """Return set of all valid ingredients across all meals."""
    ingredients = set()
    async for meal in db.meals.find({"canonical_ingredients_array": {"$exists": True}}, {"_id": 0, "canonical_ingredients_array": 1}):
        for ing in meal.get("canonical_ingredients_array", []):
            ingredients.add(ing)
    return ingredients



# Helper function to prioritize local images over external URLs
def get_local_image_url(meal_id: str) -> Optional[str]:
    """
    Check if a local image exists for the meal and return its relative URL.
    Priority: local uploaded images > external URLs in database
    Uses relative path so it works on any domain (preview, production, etc.)
    """
    images_dir = ROOT_DIR / "static" / "images"
    
    # Check for common image extensions
    for ext in ['.jpg', '.jpeg', '.png']:
        image_path = images_dir / f"{meal_id}{ext}"
        if image_path.exists():
            return f"/api/images/{meal_id}{ext}"
    
    return None


def apply_local_image_priority(meal: dict) -> dict:
    """
    If a local image exists for this meal, use it instead of the database URL.
    This ensures user-uploaded images always take priority.
    """
    meal_id = meal.get("meal_id")
    if meal_id:
        local_url = get_local_image_url(meal_id)
        if local_url:
            meal["image_url"] = local_url
    return meal


# Define Models - Updated to match CSV schema
class Meal(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    meal_id: str  # Slug identifier
    meal_name: str
    components: str
    canonical_ingredients: str = ""
    prep_time_min: int
    complexity: str  # Easy, Medium
    jain_safe: bool = True
    primary_meal_type: str  # Breakfast, Lunch, Dinner
    secondary_meal_type: Optional[str] = None
    cuisine: str
    base: str  # Rice, Roti, Other
    notes: str
    image_url: str
    # Nutrition (per 300g standard serving)
    calories: int = 0
    protein: int = 0
    diabetic_score: int = 3  # 1-5 scale (1=avoid, 5=best)
    # Recipe
    ingredients: list = Field(default_factory=list)
    steps: list = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# User Model
class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    name: str
    # Profile preferences
    dietary_type: str = "regular"  # regular, jain, vegan
    calorie_preference: str = "any"  # low, moderate, any
    health_conditions: list = Field(default_factory=list)  # ["diabetic"]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserLogin(BaseModel):
    email: str
    name: str


class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    is_new: bool = False
    member_id: str = ""
    preferences_completed: bool = False


# Member Model — represents a person whose food preferences drive recommendations
class Member(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str  # Reference to users.id
    name: str
    age_group: str = "ADULT"  # CHILD, ADULT, SENIOR
    dietary_type: str = "VEGETARIAN"  # VEGETARIAN, EGGETARIAN, NON_VEG
    health_tags: list = Field(default_factory=list)  # ["diabetic", "high_protein", ...]
    preferences_completed: bool = False
    food_relationship: str = ""  # keeping_it_light, balanced, watching_sugar, food_is_joy
    preferred_cuisines: list = Field(default_factory=list)  # ["north_indian", "south_indian", ...]
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# MemberDislike Model — ingredient dislike constraint for a member
class MemberDislike(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    member_id: str  # Reference to members.id
    ingredient: str  # Normalized ingredient name
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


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
    selected_meal_ids: List[str] = []  # Meals user selected (strongest signal)
    skipped_meal_ids: List[str] = []
    skip_counts: dict = {}  # meal_id -> number of times skipped
    total_actions: int = 0

class MealCreate(BaseModel):
    meal_id: str
    meal_name: str
    components: str
    canonical_ingredients: str = ""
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

# ============================================
# NEW RECOMMENDATION MODEL V2
# Behavior + Freshness + Diversity
# ============================================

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
    is_new = False
    # Check if user exists
    existing_user = await db.users.find_one({"email": user_input.email.lower()}, {"_id": 0})
    
    if existing_user:
        user_id = existing_user["id"]
        user_name = existing_user["name"]
        user_email = existing_user["email"]
    else:
        # New user - create account
        is_new = True
        new_user = User(
            email=user_input.email.lower(),
            name=user_input.name
        )
        doc = new_user.model_dump()
        doc['created_at'] = doc['created_at'].isoformat()
        await db.users.insert_one(doc)
        user_id = new_user.id
        user_name = new_user.name
        user_email = new_user.email

    # Ensure member record exists
    member = await db.members.find_one({"user_id": user_id}, {"_id": 0})
    if not member:
        new_member = Member(user_id=user_id, name=user_name)
        member_doc = new_member.model_dump()
        member_doc['created_at'] = member_doc['created_at'].isoformat()
        member_doc['updated_at'] = member_doc['updated_at'].isoformat()
        await db.members.insert_one(member_doc)
        member = member_doc

    return UserResponse(
        id=user_id,
        email=user_email,
        name=user_name,
        is_new=is_new,
        member_id=member.get("id", ""),
        preferences_completed=member.get("preferences_completed", False)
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
    selected_meals = set()
    skipped_meals = set()
    skip_counts = {}  # Track how many times each meal was skipped
    
    for action in actions:
        action_type = action.get("action_type", "")
        cuisine = action.get("cuisine", "")
        base = action.get("base", "")
        complexity = action.get("complexity", "")
        meal_id = action.get("meal_id", "")
        
        # Weight: select=3, like=2, skip=-1
        if action_type == "select":
            weight = 3
            selected_meals.add(meal_id)
            liked_meals.add(meal_id)
        elif action_type == "like":
            weight = 2
            liked_meals.add(meal_id)
        elif action_type == "skip":
            weight = -1
            skipped_meals.add(meal_id)
            # Track skip count
            skip_counts[meal_id] = skip_counts.get(meal_id, 0) + 1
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
        selected_meal_ids=list(selected_meals),
        skipped_meal_ids=list(skipped_meals),
        skip_counts=skip_counts,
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
    Legacy personalized recommendation function - simplified for backward compatibility.
    The main app uses /meals/personalized endpoint instead.
    """
    # Query meals matching the type
    query = {
        "$or": [
            {"primary_meal_type": meal_type.capitalize()},
            {"secondary_meal_type": meal_type.capitalize()}
        ]
    }
    
    meals = await db.meals.find(query, {"_id": 0}).to_list(100)
    
    if not meals:
        return None, "No meals found"
    
    # Simple scoring: personalization score only
    scored_meals = []
    
    for meal in meals:
        personal_score = await get_personalized_score(meal, user_email) if user_email else 0
        scored_meals.append((meal, personal_score))
    
    # Sort by score and pick from top
    scored_meals.sort(key=lambda x: x[1], reverse=True)
    
    # Pick randomly from top 5
    top_meals = [m[0] for m in scored_meals[:5]]
    selected_meal = random.choice(top_meals)
    
    # Generate reason
    reason = get_recommendation_reason(selected_meal, day_of_week, meal_type)
    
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
        # Apply local image priority - user uploads take precedence
        apply_local_image_priority(meal)
    
    return meals


@api_router.get("/meals/personalized", response_model=PersonalizedMealsResponse)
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
    
    # Apply local image priority - user uploads take precedence
    apply_local_image_priority(meal)
    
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


# ============================================
# ADMIN PANEL ENDPOINTS
# ============================================

class AdminLogin(BaseModel):
    email: str
    password: str

class AdminDishCreate(BaseModel):
    meal_name: str
    components: str
    primary_meal_type: str  # Breakfast, Lunch, Dinner
    secondary_meal_type: Optional[str] = None
    cuisine: str = "Indian"
    base: str = "Other"  # Rice, Roti, Other
    complexity: str = "Easy"  # Easy, Medium
    prep_time_min: int = 30
    jain_safe: bool = True
    notes: str = ""

@api_router.post("/admin/login")
async def admin_login(credentials: AdminLogin):
    """Admin login endpoint"""
    if credentials.email.lower() != ADMIN_EMAIL.lower():
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    password_hash = hashlib.sha256(credentials.password.encode()).hexdigest()
    if password_hash != ADMIN_PASSWORD_HASH:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    # Generate a simple token
    token = secrets.token_hex(32)
    admin_tokens[token] = {
        "email": credentials.email,
        "created_at": datetime.now(timezone.utc)
    }
    
    return {"success": True, "token": token, "message": "Login successful"}

@api_router.get("/admin/verify")
async def admin_verify(token: str):
    """Verify admin token"""
    if token not in admin_tokens:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    return {"success": True, "email": admin_tokens[token]["email"]}

@api_router.post("/admin/dishes")
async def admin_create_dish(
    meal_name: str = Form(...),
    components: str = Form(...),
    primary_meal_type: str = Form(...),
    secondary_meal_type: Optional[str] = Form(None),
    cuisine: str = Form("Indian"),
    base: str = Form("Other"),
    complexity: str = Form("Easy"),
    prep_time_min: int = Form(30),
    jain_safe: bool = Form(True),
    notes: str = Form(""),
    calories: int = Form(350),
    protein: int = Form(10),
    diabetic_score: int = Form(3),
    ingredients: str = Form(""),
    steps: str = Form(""),
    token: str = Form(...),
    image: UploadFile = File(...)
):
    """Create a new dish with image upload (Admin only)"""
    # Verify admin token
    if token not in admin_tokens:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    # Validate enum fields
    valid_meal_types = {"Breakfast", "Lunch", "Dinner"}
    valid_bases = {"Rice", "Roti", "Other"}
    valid_complexity = {"Easy", "Medium"}
    valid_cuisines = {"Indian", "North Indian", "South Indian", "Indo-Chinese", "Continental"}
    
    primary_meal_type = primary_meal_type.strip().capitalize()
    if primary_meal_type not in valid_meal_types:
        raise HTTPException(status_code=400, detail=f"Primary meal type must be one of: {', '.join(valid_meal_types)}")
    
    if secondary_meal_type:
        secondary_meal_type = secondary_meal_type.strip().capitalize()
        if secondary_meal_type and secondary_meal_type not in valid_meal_types:
            raise HTTPException(status_code=400, detail=f"Secondary meal type must be one of: {', '.join(valid_meal_types)}")
    
    if base not in valid_bases:
        raise HTTPException(status_code=400, detail=f"Base must be one of: {', '.join(valid_bases)}")
    
    if complexity not in valid_complexity:
        raise HTTPException(status_code=400, detail=f"Complexity must be one of: {', '.join(valid_complexity)}")
    
    if cuisine not in valid_cuisines:
        raise HTTPException(status_code=400, detail=f"Cuisine must be one of: {', '.join(valid_cuisines)}")
    
    if not meal_name.strip():
        raise HTTPException(status_code=400, detail="Meal name is required")
    
    if not components.strip():
        raise HTTPException(status_code=400, detail="Components are required")
    
    # Generate meal_id from name
    meal_id = meal_name.strip().lower().replace(" ", "-").replace("+", "-").replace("&", "-")
    meal_id = "-".join(filter(None, meal_id.split("-")))  # Remove empty parts
    
    # Check if meal already exists (by ID or name)
    existing = await db.meals.find_one({"$or": [
        {"meal_id": meal_id},
        {"meal_name": {"$regex": f"^{meal_name.strip()}$", "$options": "i"}}
    ]})
    if existing:
        raise HTTPException(status_code=400, detail=f"Dish '{meal_name}' already exists")
    
    # Save the image
    images_dir = ROOT_DIR / "static" / "images"
    images_dir.mkdir(parents=True, exist_ok=True)
    
    # Determine file extension
    file_ext = ".jpg"
    if image.filename:
        ext = Path(image.filename).suffix.lower()
        if ext in [".jpg", ".jpeg", ".png", ".webp"]:
            file_ext = ext
    
    image_filename = f"{meal_id}{file_ext}"
    image_path = images_dir / image_filename
    
    # Read and save the image
    try:
        from PIL import Image as PILImage
        import io
        
        contents = await image.read()
        img = PILImage.open(io.BytesIO(contents))
        img = img.convert("RGB")  # Ensure RGB for JPEG
        
        # Resize if too large (max 800px width)
        if img.width > 800:
            ratio = 800 / img.width
            new_size = (800, int(img.height * ratio))
            img = img.resize(new_size, PILImage.Resampling.LANCZOS)
        
        # Save as JPEG
        image_filename = f"{meal_id}.jpg"
        image_path = images_dir / image_filename
        img.save(str(image_path), "JPEG", quality=85)
    except Exception as e:
        # Fallback: save raw file
        with open(image_path, "wb") as f:
            f.write(contents)
    
    # Use relative URL for image (works on any domain)
    image_url = f"/api/images/{image_filename}"
    
    # Generate canonical_ingredients from components
    canonical = "|".join([c.strip().lower() for c in components.replace("+", ",").replace("&", ",").split(",") if c.strip()])
    
    # Parse ingredients and steps from newline-separated strings
    ingredients_list = [line.strip() for line in ingredients.split("\n") if line.strip()] if ingredients else []
    steps_list = [line.strip() for line in steps.split("\n") if line.strip()] if steps else []
    
    # Validate diabetic_score range
    diabetic_score = max(1, min(5, diabetic_score))
    
    # Create the dish document (matching existing schema exactly)
    dish = {
        "id": str(uuid.uuid4()),
        "meal_id": meal_id,
        "meal_name": meal_name.strip(),
        "components": components.strip(),
        "canonical_ingredients": canonical,
        "primary_meal_type": primary_meal_type,
        "secondary_meal_type": secondary_meal_type if secondary_meal_type else None,
        "cuisine": cuisine,
        "base": base,
        "complexity": complexity,
        "prep_time_min": prep_time_min,
        "jain_safe": jain_safe,
        "notes": notes.strip(),
        "image_url": image_url,
        "calories": calories,
        "protein": protein,
        "diabetic_score": diabetic_score,
        "ingredients": ingredients_list,
        "steps": steps_list,
        "created_at": datetime.now(timezone.utc)
    }
    
    # Insert into database
    await db.meals.insert_one(dish)
    
    # Remove _id for response
    dish.pop("_id", None)
    dish["created_at"] = dish["created_at"].isoformat()
    
    return {
        "success": True,
        "message": f"Dish '{meal_name}' created successfully",
        "dish": dish
    }

@api_router.get("/admin/dishes")
async def admin_list_dishes(token: str):
    """List all dishes (Admin only)"""
    if token not in admin_tokens:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    dishes = await db.meals.find({}, {"_id": 0}).to_list(200)
    return {"success": True, "count": len(dishes), "dishes": dishes}


@api_router.delete("/admin/test-users")
async def admin_delete_test_users(token: str):
    """Delete test/dummy users and their associated data"""
    if token not in admin_tokens:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    # Find test users: example.com emails OR users with 0 actions and test-like names
    test_keywords_pattern = "test|mobile|desktop|center|small|height|image|plan|verify|final|phone|playwright"
    
    # Get all users
    all_users = await db.users.find({}, {"_id": 0, "email": 1, "name": 1}).to_list(1000)
    
    test_emails = []
    for u in all_users:
        email = u.get("email", "").lower()
        name = u.get("name", "").lower()
        # Match example.com emails or test-keyword names with no real activity
        if "example.com" in email:
            test_emails.append(u["email"])
        elif any(kw in name or kw in email for kw in test_keywords_pattern.split("|")):
            # Only delete if they have zero meal selections
            history_count = await db.meal_history.count_documents({"user_email": u["email"]})
            if history_count == 0:
                test_emails.append(u["email"])
    
    if not test_emails:
        return {"success": True, "deleted": 0, "message": "No test users found"}
    
    # Delete from all collections
    users_result = await db.users.delete_many({"email": {"$in": test_emails}})
    actions_result = await db.user_actions.delete_many({"user_email": {"$in": test_emails}})
    history_result = await db.meal_history.delete_many({"user_email": {"$in": test_emails}})
    
    return {
        "success": True,
        "deleted": users_result.deleted_count,
        "message": f"Removed {users_result.deleted_count} test users",
        "details": {
            "users_deleted": users_result.deleted_count,
            "actions_deleted": actions_result.deleted_count,
            "history_deleted": history_result.deleted_count
        }
    }


@api_router.get("/admin/analytics")
async def admin_analytics(token: str):
    """Simple user analytics for admin dashboard"""
    if token not in admin_tokens:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    now = datetime.now(timezone.utc)
    
    # Get all users
    users = await db.users.find({}, {"_id": 0}).to_list(1000)
    
    # Get all actions grouped by user
    actions_pipeline = [
        {"$group": {
            "_id": "$user_email",
            "total_actions": {"$sum": 1},
            "last_active": {"$max": "$timestamp"},
            "likes": {"$sum": {"$cond": [{"$eq": ["$action_type", "like"]}, 1, 0]}},
            "skips": {"$sum": {"$cond": [{"$eq": ["$action_type", "skip"]}, 1, 0]}},
            "selects": {"$sum": {"$cond": [{"$eq": ["$action_type", "select"]}, 1, 0]}}
        }}
    ]
    action_stats = {doc["_id"]: doc async for doc in db.user_actions.aggregate(actions_pipeline)}
    
    # Get meal selections per user from history
    history_pipeline = [
        {"$group": {
            "_id": "$user_email",
            "meals_selected": {"$sum": 1},
            "last_selection": {"$max": "$date"},
            "meal_names": {"$addToSet": "$meal_name"}
        }}
    ]
    history_stats = {doc["_id"]: doc async for doc in db.meal_history.aggregate(history_pipeline)}
    
    # Get most popular meal
    popular_pipeline = [
        {"$group": {"_id": "$meal_name", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 1}
    ]
    popular_meals = await db.meal_history.aggregate(popular_pipeline).to_list(1)
    most_popular = popular_meals[0]["_id"] if popular_meals else "N/A"
    
    # Build per-user analytics
    user_analytics = []
    active_count = 0
    dormant_count = 0
    inactive_count = 0
    total_meals_selected = 0
    
    for user in users:
        email = user.get("email", "")
        name = user.get("name", "Unknown")
        created_at = user.get("created_at", "")
        
        a_stats = action_stats.get(email, {})
        h_stats = history_stats.get(email, {})
        
        total_actions = a_stats.get("total_actions", 0)
        meals_selected = h_stats.get("meals_selected", 0)
        meal_names = h_stats.get("meal_names", [])
        total_meals_selected += meals_selected
        
        # Determine last active from actions or history
        last_active_str = a_stats.get("last_active", "")
        last_selection = h_stats.get("last_selection", "")
        
        # Parse last active date
        last_active_dt = None
        for dt_str in [last_active_str, last_selection]:
            if dt_str:
                try:
                    if isinstance(dt_str, datetime):
                        last_active_dt = dt_str if dt_str.tzinfo else dt_str.replace(tzinfo=timezone.utc)
                    else:
                        parsed = datetime.fromisoformat(str(dt_str).replace("Z", "+00:00"))
                        if not parsed.tzinfo:
                            parsed = parsed.replace(tzinfo=timezone.utc)
                        if last_active_dt is None or parsed > last_active_dt:
                            last_active_dt = parsed
                except (ValueError, TypeError):
                    pass
        
        # Calculate days since last active
        if last_active_dt:
            days_inactive = (now - last_active_dt).days
        else:
            # Use created_at as fallback
            try:
                if isinstance(created_at, datetime):
                    ca = created_at if created_at.tzinfo else created_at.replace(tzinfo=timezone.utc)
                else:
                    ca = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
                    if not ca.tzinfo:
                        ca = ca.replace(tzinfo=timezone.utc)
                days_inactive = (now - ca).days
            except (ValueError, TypeError):
                days_inactive = 999
        
        # Status: Active (<=7 days), Dormant (8-30), Inactive (30+)
        if days_inactive <= 7:
            status = "active"
            active_count += 1
        elif days_inactive <= 30:
            status = "dormant"
            dormant_count += 1
        else:
            status = "inactive"
            inactive_count += 1
        
        user_analytics.append({
            "name": name,
            "email": email,
            "created_at": str(created_at)[:10] if created_at else "N/A",
            "total_actions": total_actions,
            "likes": a_stats.get("likes", 0),
            "skips": a_stats.get("skips", 0),
            "meals_selected": meals_selected,
            "meal_names": meal_names[:10],  # Limit to 10 for display
            "last_active": last_active_dt.isoformat() if last_active_dt else "Never",
            "days_inactive": days_inactive,
            "status": status
        })
    
    # Sort: active first, then dormant, then inactive
    status_order = {"active": 0, "dormant": 1, "inactive": 2}
    user_analytics.sort(key=lambda u: (status_order.get(u["status"], 3), u["days_inactive"]))
    
    total_users = len(users)
    avg_meals = round(total_meals_selected / total_users, 1) if total_users > 0 else 0
    
    return {
        "success": True,
        "summary": {
            "total_users": total_users,
            "active": active_count,
            "dormant": dormant_count,
            "inactive": inactive_count,
            "avg_meals_per_user": avg_meals,
            "most_popular_meal": most_popular
        },
        "users": user_analytics
    }


# =====================
# MEMBER PROFILE APIs
# =====================

@api_router.get("/member/by-email/{email}")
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


@api_router.post("/member/{member_id}/profile")
async def save_member_profile(member_id: str, request: Request):
    """Save onboarding profile preferences for a member."""
    body = await request.json()
    
    member = await db.members.find_one({"id": member_id}, {"_id": 0})
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    update = {"updated_at": datetime.now(timezone.utc)}
    
    if "dietary_type" in body:
        valid = {"VEGETARIAN", "EGGETARIAN", "NON_VEG"}
        if body["dietary_type"] in valid:
            update["dietary_type"] = body["dietary_type"]
    
    if "food_relationship" in body:
        valid = {"keeping_it_light", "balanced", "watching_sugar", "food_is_joy"}
        if body["food_relationship"] in valid:
            update["food_relationship"] = body["food_relationship"]
    
    if "preferred_cuisines" in body:
        if isinstance(body["preferred_cuisines"], list):
            update["preferred_cuisines"] = body["preferred_cuisines"][:10]
    
    update["preferences_completed"] = True
    
    await db.members.update_one({"id": member_id}, {"$set": update})
    
    return {"success": True, "message": "Profile saved"}


# =====================
# MEMBER DISLIKES APIs
# =====================

MAX_DISLIKES_PER_MEMBER = 5


@api_router.post("/member/{member_id}/dislikes")
async def add_member_dislike(member_id: str, request: Request):
    """Add an ingredient dislike for a member."""
    body = await request.json()
    raw_ingredient = body.get("ingredient", "")
    
    if not raw_ingredient or not raw_ingredient.strip():
        return {"success": False, "error": "MISSING_INGREDIENT", "message": "Ingredient is required"}
    
    # Verify member exists
    member = await db.members.find_one({"id": member_id}, {"_id": 0, "id": 1})
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    # Normalize
    ingredient = normalize_ingredient(raw_ingredient)
    
    # Validate against ingredient universe
    universe = await get_ingredient_universe()
    if ingredient not in universe:
        return {
            "success": False,
            "error": "INVALID_INGREDIENT",
            "message": f"'{ingredient}' is not a recognized ingredient",
            "valid_ingredients": sorted(universe)
        }
    
    # Check duplicate (before max count — duplicate is more specific)
    existing = await db.member_dislikes.find_one({"member_id": member_id, "ingredient": ingredient})
    if existing:
        return {
            "success": False,
            "error": "DUPLICATE_DISLIKE",
            "message": f"'{ingredient}' is already disliked"
        }
    
    # Check max dislikes
    current_count = await db.member_dislikes.count_documents({"member_id": member_id})
    if current_count >= MAX_DISLIKES_PER_MEMBER:
        return {
            "success": False,
            "error": "MAX_DISLIKES_EXCEEDED",
            "message": f"Maximum {MAX_DISLIKES_PER_MEMBER} dislikes allowed per member"
        }
    
    # Insert
    dislike = {
        "id": str(uuid.uuid4()),
        "member_id": member_id,
        "ingredient": ingredient,
        "created_at": datetime.now(timezone.utc)
    }
    await db.member_dislikes.insert_one(dislike)
    del dislike["_id"]
    
    return {"success": True, "data": {
        "id": dislike["id"],
        "member_id": dislike["member_id"],
        "ingredient": dislike["ingredient"],
        "created_at": str(dislike["created_at"])
    }}


@api_router.delete("/member/{member_id}/dislikes/{ingredient}")
async def remove_member_dislike(member_id: str, ingredient: str):
    """Remove an ingredient dislike for a member."""
    # Verify member exists
    member = await db.members.find_one({"id": member_id}, {"_id": 0, "id": 1})
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    
    normalized = normalize_ingredient(ingredient)
    
    result = await db.member_dislikes.delete_one({"member_id": member_id, "ingredient": normalized})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail=f"Dislike '{normalized}' not found for this member")
    
    return {"success": True, "message": f"Removed dislike for '{normalized}'"}


@api_router.get("/member/{member_id}/dislikes")
async def get_member_dislikes(member_id: str):
    """Get all ingredient dislikes for a member."""
    # Verify member exists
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
        "dislikes": [{"id": d["id"], "ingredient": d["ingredient"], "created_at": str(d["created_at"])} for d in dislikes]
    }


# Include the router in the main app
app.include_router(api_router)

# Ensure indexes on startup
@app.on_event("startup")
async def ensure_indexes():
    await db.member_dislikes.create_index("member_id")
    await db.member_dislikes.create_index(
        [("member_id", 1), ("ingredient", 1)],
        unique=True
    )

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
