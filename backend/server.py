from fastapi import FastAPI, APIRouter, HTTPException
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

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Define Models
class Meal(BaseModel):
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    name_hindi: Optional[str] = None
    description: str
    meal_type: str  # breakfast, lunch, dinner
    category: str  # light, medium, heavy
    cuisine: str = "Indian"
    prep_time: int  # in minutes
    is_vegetarian: bool = True
    suitable_days: List[str] = Field(default_factory=lambda: ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"])
    image_url: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class MealCreate(BaseModel):
    name: str
    name_hindi: Optional[str] = None
    description: str
    meal_type: str
    category: str
    cuisine: str = "Indian"
    prep_time: int
    is_vegetarian: bool = True
    suitable_days: List[str] = Field(default_factory=lambda: ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"])
    image_url: Optional[str] = None
    tags: List[str] = Field(default_factory=list)

class RecommendationRequest(BaseModel):
    meal_type: str  # breakfast, lunch, dinner
    day_of_week: Optional[str] = None  # monday, tuesday, etc.

class RecommendationResponse(BaseModel):
    meal: Meal
    reason: str

class TodaySuggestions(BaseModel):
    breakfast: Optional[Meal] = None
    lunch: Optional[Meal] = None
    dinner: Optional[Meal] = None
    day_of_week: str

# Recommendation Rules Engine
def get_recommendation_reason(meal: dict, day_of_week: str, meal_type: str) -> str:
    reasons = []
    
    # Day-based reasons
    if day_of_week == "sunday":
        if meal.get("category") == "heavy":
            reasons.append("Perfect for a relaxed Sunday")
        elif meal.get("prep_time", 0) > 30:
            reasons.append("You have time today")
    elif day_of_week in ["monday", "tuesday", "wednesday", "thursday", "friday"]:
        if meal.get("category") == "light" and meal_type == "breakfast":
            reasons.append("Quick & energizing for a busy day")
        elif meal.get("prep_time", 0) <= 20:
            reasons.append("Fast to prepare")
    elif day_of_week == "saturday":
        reasons.append("A nice weekend treat")
    
    # Meal type based
    if meal_type == "breakfast" and meal.get("category") == "light":
        reasons.append("Light start to your day")
    elif meal_type == "lunch" and meal.get("category") == "medium":
        reasons.append("Balanced for afternoon energy")
    elif meal_type == "dinner" and meal.get("category") in ["light", "medium"]:
        reasons.append("Easy on digestion")
    
    if not reasons:
        reasons = ["A comforting choice", "Simple and satisfying", "Always a good pick"]
    
    return random.choice(reasons)

async def get_recommendation(meal_type: str, day_of_week: str) -> tuple:
    """Get a meal recommendation based on rules"""
    
    # Query meals matching the type and suitable for the day
    query = {
        "meal_type": meal_type,
        "suitable_days": day_of_week
    }
    
    meals = await db.meals.find(query, {"_id": 0}).to_list(100)
    
    if not meals:
        # Fallback: just get any meal of this type
        meals = await db.meals.find({"meal_type": meal_type}, {"_id": 0}).to_list(100)
    
    if not meals:
        return None, "No meals found"
    
    # Apply rules for selection
    weighted_meals = []
    
    for meal in meals:
        weight = 1
        
        # Prefer lighter meals on weekdays for breakfast
        if day_of_week in ["monday", "tuesday", "wednesday", "thursday", "friday"]:
            if meal_type == "breakfast" and meal.get("category") == "light":
                weight += 2
            if meal.get("prep_time", 30) <= 20:
                weight += 1
        
        # Prefer heavier/elaborate meals on weekends
        if day_of_week in ["saturday", "sunday"]:
            if meal.get("category") in ["medium", "heavy"]:
                weight += 2
            if meal.get("prep_time", 0) > 30:
                weight += 1
        
        # Evening preference for lighter dinners
        if meal_type == "dinner" and meal.get("category") in ["light", "medium"]:
            weight += 1
        
        weighted_meals.extend([meal] * weight)
    
    selected_meal = random.choice(weighted_meals)
    reason = get_recommendation_reason(selected_meal, day_of_week, meal_type)
    
    # Convert datetime strings back to datetime objects if needed
    if isinstance(selected_meal.get('created_at'), str):
        selected_meal['created_at'] = datetime.fromisoformat(selected_meal['created_at'])
    
    return selected_meal, reason

# Routes
@api_router.get("/")
async def root():
    return {"message": "Aaj Khane Main Kya Hai - API"}

@api_router.get("/meals", response_model=List[Meal])
async def get_all_meals(meal_type: Optional[str] = None):
    """Get all meals, optionally filtered by meal type"""
    query = {}
    if meal_type:
        query["meal_type"] = meal_type
    
    meals = await db.meals.find(query, {"_id": 0}).to_list(1000)
    
    for meal in meals:
        if isinstance(meal.get('created_at'), str):
            meal['created_at'] = datetime.fromisoformat(meal['created_at'])
    
    return meals

@api_router.get("/meals/{meal_id}", response_model=Meal)
async def get_meal(meal_id: str):
    """Get a specific meal by ID"""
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
    """Get a meal recommendation based on meal type and day"""
    day_of_week = request.day_of_week or datetime.now(timezone.utc).strftime("%A").lower()
    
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

@api_router.post("/seed")
async def seed_database():
    """Seed the database with initial Indian meals"""
    
    # Check if already seeded
    count = await db.meals.count_documents({})
    if count > 0:
        return {"message": f"Database already has {count} meals", "seeded": False}
    
    # Indian Meal Database
    meals = [
        # BREAKFAST - Light
        {
            "id": str(uuid.uuid4()),
            "name": "Poha",
            "name_hindi": "पोहा",
            "description": "Flattened rice with onions, peanuts, and mild spices. Light and easy to digest.",
            "meal_type": "breakfast",
            "category": "light",
            "cuisine": "Indian",
            "prep_time": 15,
            "is_vegetarian": True,
            "suitable_days": ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"],
            "image_url": "https://images.unsplash.com/photo-1683533678036-46ec6a0163d9?w=800",
            "tags": ["quick", "healthy", "traditional"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Upma",
            "name_hindi": "उपमा",
            "description": "Semolina cooked with vegetables and tempered with mustard seeds and curry leaves.",
            "meal_type": "breakfast",
            "category": "light",
            "cuisine": "Indian",
            "prep_time": 20,
            "is_vegetarian": True,
            "suitable_days": ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"],
            "image_url": "https://images.unsplash.com/photo-1683533678033-f5d60f0a3437?w=800",
            "tags": ["quick", "south-indian", "healthy"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Idli Sambar",
            "name_hindi": "इडली सांभर",
            "description": "Soft steamed rice cakes served with lentil soup and coconut chutney.",
            "meal_type": "breakfast",
            "category": "light",
            "cuisine": "Indian",
            "prep_time": 25,
            "is_vegetarian": True,
            "suitable_days": ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"],
            "image_url": "https://images.unsplash.com/photo-1589301760014-d929f3979dbc?w=800",
            "tags": ["south-indian", "healthy", "fermented"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        # BREAKFAST - Medium
        {
            "id": str(uuid.uuid4()),
            "name": "Paratha with Curd",
            "name_hindi": "पराठा दही",
            "description": "Whole wheat flatbread stuffed with potato or paneer, served with fresh yogurt.",
            "meal_type": "breakfast",
            "category": "medium",
            "cuisine": "Indian",
            "prep_time": 30,
            "is_vegetarian": True,
            "suitable_days": ["saturday", "sunday", "wednesday"],
            "image_url": "https://images.unsplash.com/photo-1601050690597-df0568f70950?w=800",
            "tags": ["north-indian", "filling", "traditional"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Dosa",
            "name_hindi": "डोसा",
            "description": "Crispy fermented rice crepe served with sambar and chutneys.",
            "meal_type": "breakfast",
            "category": "medium",
            "cuisine": "Indian",
            "prep_time": 25,
            "is_vegetarian": True,
            "suitable_days": ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"],
            "image_url": "https://images.unsplash.com/photo-1668236543090-82eba5ee5976?w=800",
            "tags": ["south-indian", "fermented", "crispy"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        # BREAKFAST - Heavy
        {
            "id": str(uuid.uuid4()),
            "name": "Chole Bhature",
            "name_hindi": "छोले भटूरे",
            "description": "Spiced chickpea curry with deep-fried fluffy bread. A festive indulgence.",
            "meal_type": "breakfast",
            "category": "heavy",
            "cuisine": "Indian",
            "prep_time": 45,
            "is_vegetarian": True,
            "suitable_days": ["saturday", "sunday"],
            "image_url": "https://images.unsplash.com/photo-1626132647523-66c98ba3e2f5?w=800",
            "tags": ["north-indian", "festive", "indulgent"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        # LUNCH - Light
        {
            "id": str(uuid.uuid4()),
            "name": "Dal Chawal",
            "name_hindi": "दाल चावल",
            "description": "Comforting lentils served with steamed rice. Simple, nourishing, timeless.",
            "meal_type": "lunch",
            "category": "light",
            "cuisine": "Indian",
            "prep_time": 30,
            "is_vegetarian": True,
            "suitable_days": ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"],
            "image_url": "https://images.unsplash.com/photo-1742281258189-3b933879867a?w=800",
            "tags": ["comfort", "everyday", "healthy"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Khichdi",
            "name_hindi": "खिचड़ी",
            "description": "Rice and lentils cooked together with mild spices. Gentle on the stomach.",
            "meal_type": "lunch",
            "category": "light",
            "cuisine": "Indian",
            "prep_time": 25,
            "is_vegetarian": True,
            "suitable_days": ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"],
            "image_url": "https://images.unsplash.com/photo-1742281257687-092746ad6021?w=800",
            "tags": ["comfort", "healing", "one-pot"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        # LUNCH - Medium
        {
            "id": str(uuid.uuid4()),
            "name": "Rajma Chawal",
            "name_hindi": "राजमा चावल",
            "description": "Red kidney beans in a rich tomato gravy, served with rice. A Monday favorite.",
            "meal_type": "lunch",
            "category": "medium",
            "cuisine": "Indian",
            "prep_time": 45,
            "is_vegetarian": True,
            "suitable_days": ["monday", "thursday", "saturday", "sunday"],
            "image_url": "https://images.unsplash.com/photo-1585937421612-70a008356fbe?w=800",
            "tags": ["north-indian", "protein", "hearty"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Vegetable Pulao",
            "name_hindi": "वेज पुलाव",
            "description": "Fragrant basmati rice with mixed vegetables and aromatic spices.",
            "meal_type": "lunch",
            "category": "medium",
            "cuisine": "Indian",
            "prep_time": 35,
            "is_vegetarian": True,
            "suitable_days": ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"],
            "image_url": "https://images.unsplash.com/photo-1596797038530-2c107229654b?w=800",
            "tags": ["aromatic", "one-pot", "colorful"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        # LUNCH - Heavy
        {
            "id": str(uuid.uuid4()),
            "name": "Thali",
            "name_hindi": "थाली",
            "description": "A complete meal with dal, sabzi, roti, rice, and accompaniments. The full experience.",
            "meal_type": "lunch",
            "category": "heavy",
            "cuisine": "Indian",
            "prep_time": 60,
            "is_vegetarian": True,
            "suitable_days": ["saturday", "sunday"],
            "image_url": "https://images.unsplash.com/photo-1546833999-b9f581a1996d?w=800",
            "tags": ["complete", "traditional", "festive"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        # DINNER - Light
        {
            "id": str(uuid.uuid4()),
            "name": "Roti Sabzi",
            "name_hindi": "रोटी सब्ज़ी",
            "description": "Simple whole wheat bread with seasonal vegetable curry. Light and satisfying.",
            "meal_type": "dinner",
            "category": "light",
            "cuisine": "Indian",
            "prep_time": 30,
            "is_vegetarian": True,
            "suitable_days": ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"],
            "image_url": "https://images.unsplash.com/photo-1666251214795-a1296307d29c?w=800",
            "tags": ["everyday", "healthy", "simple"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Moong Dal Cheela",
            "name_hindi": "मूंग दाल चीला",
            "description": "Savory lentil crepes, light and protein-rich. Perfect for easy digestion.",
            "meal_type": "dinner",
            "category": "light",
            "cuisine": "Indian",
            "prep_time": 20,
            "is_vegetarian": True,
            "suitable_days": ["monday", "tuesday", "wednesday", "thursday", "friday"],
            "image_url": "https://images.unsplash.com/photo-1586981114766-708f09a71e20?w=800",
            "tags": ["healthy", "protein", "quick"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        # DINNER - Medium
        {
            "id": str(uuid.uuid4()),
            "name": "Paneer Butter Masala",
            "name_hindi": "पनीर बटर मसाला",
            "description": "Cottage cheese in a creamy tomato gravy. Rich but comforting.",
            "meal_type": "dinner",
            "category": "medium",
            "cuisine": "Indian",
            "prep_time": 40,
            "is_vegetarian": True,
            "suitable_days": ["wednesday", "friday", "saturday", "sunday"],
            "image_url": "https://images.unsplash.com/photo-1631452180519-c014fe946bc7?w=800",
            "tags": ["north-indian", "rich", "favorite"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        {
            "id": str(uuid.uuid4()),
            "name": "Palak Paneer with Naan",
            "name_hindi": "पालक पनीर नान",
            "description": "Spinach and cottage cheese curry with soft leavened bread.",
            "meal_type": "dinner",
            "category": "medium",
            "cuisine": "Indian",
            "prep_time": 45,
            "is_vegetarian": True,
            "suitable_days": ["tuesday", "thursday", "saturday", "sunday"],
            "image_url": "https://images.unsplash.com/photo-1618449840665-9ed506d73a34?w=800",
            "tags": ["healthy", "iron-rich", "classic"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
        # DINNER - Heavy
        {
            "id": str(uuid.uuid4()),
            "name": "Biryani",
            "name_hindi": "बिरयानी",
            "description": "Layered aromatic rice with spices and vegetables. A celebration on a plate.",
            "meal_type": "dinner",
            "category": "heavy",
            "cuisine": "Indian",
            "prep_time": 75,
            "is_vegetarian": True,
            "suitable_days": ["friday", "saturday", "sunday"],
            "image_url": "https://images.unsplash.com/photo-1563379091339-03b21ab4a4f8?w=800",
            "tags": ["festive", "aromatic", "celebration"],
            "created_at": datetime.now(timezone.utc).isoformat()
        },
    ]
    
    await db.meals.insert_many(meals)
    return {"message": f"Seeded {len(meals)} meals", "seeded": True}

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
