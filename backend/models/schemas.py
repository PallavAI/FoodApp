from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
import uuid
from datetime import datetime, timezone


class Meal(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    meal_id: str
    meal_name: str
    components: str
    canonical_ingredients: str = ""
    prep_time_min: int
    complexity: str
    jain_safe: bool = True
    diet_type: str = "Veg"
    is_gluten_free: bool = False
    primary_meal_type: str
    secondary_meal_type: Optional[str] = None
    cuisine: str
    base: str
    notes: str
    image_url: str
    calories: int = 0
    protein: int = 0
    diabetic_score: int = 3
    ingredients: list = Field(default_factory=list)
    steps: list = Field(default_factory=list)
    meal_nature: str = "Balanced"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class User(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    email: str
    name: str
    dietary_type: str = "regular"
    calorie_preference: str = "any"
    health_conditions: list = Field(default_factory=list)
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


class Member(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    name: str
    age_group: str = "ADULT"
    dietary_type: str = "VEGETARIAN"
    health_tags: list = Field(default_factory=list)
    preferences_completed: bool = False
    food_relationship: str = ""
    preferred_cuisines: list = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MemberDislike(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    member_id: str
    ingredient: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MealHistoryEntry(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_email: str
    meal_type: str
    meal_id: str
    meal_name: str
    meal_image: str
    date: str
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


class UserAction(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_email: str
    action_type: str
    meal_id: str
    meal_name: str
    meal_type: str
    cuisine: str
    base: str
    complexity: str
    day_of_week: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class UserActionCreate(BaseModel):
    user_email: str
    action_type: str
    meal_id: str
    meal_name: str
    meal_type: str
    cuisine: str
    base: str
    complexity: str


class UserPreferences(BaseModel):
    preferred_cuisines: List[str] = []
    preferred_bases: List[str] = []
    preferred_complexity: List[str] = []
    liked_meal_ids: List[str] = []
    selected_meal_ids: List[str] = []
    skipped_meal_ids: List[str] = []
    skip_counts: dict = {}
    not_today_counts: dict = {}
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
    meal_type: str
    day_of_week: Optional[str] = None
    user_email: Optional[str] = None


class RecommendationResponse(BaseModel):
    meal: Meal
    reason: str


class TodaySuggestions(BaseModel):
    breakfast: Optional[Meal] = None
    lunch: Optional[Meal] = None
    dinner: Optional[Meal] = None
    day_of_week: str


class PersonalizedMeal(BaseModel):
    meal: Meal
    score: int
    reason: str
    is_personalized: bool = False
    is_new_dish: bool = False
    is_exploration: bool = False


class PersonalizedMealsResponse(BaseModel):
    meals: List[PersonalizedMeal]
    user_has_history: bool
    day_of_week: str
    has_new_dishes: bool = False


class UserSeenMeal(BaseModel):
    user_email: str
    meal_id: str
    times_shown: int = 1
    first_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_seen: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SeenMealsRequest(BaseModel):
    user_email: str
    meal_ids: List[str]


# ML Foundation Models
class RecommendationSource(BaseModel):
    source: str = "rules"
    model_version: Optional[str] = None
    confidence: float = 1.0


class UserTestGroup(BaseModel):
    user_email: str
    group: str = "control"
    assigned_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class RecommendationLog(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_email: str
    meal_id: str
    meal_type: str
    source: str
    score: float
    confidence: float
    position: int
    outcome: Optional[str] = None
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MLConfig(BaseModel):
    ml_enabled: bool = False
    min_user_actions_for_ml: int = 15
    min_total_users_for_ml: int = 500
    ml_confidence_threshold: float = 0.7
    experiment_percentage: float = 0.1


class UserTasteProfile(BaseModel):
    user_email: str
    cuisine_scores: dict = {}
    base_scores: dict = {}
    complexity_scores: dict = {}
    weekday_preferences: dict = {}
    meal_scores: dict = {}
    total_actions: int = 0
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MealPopularity(BaseModel):
    meal_id: str
    times_shown: int = 0
    times_liked: int = 0
    times_selected: int = 0
    times_skipped: int = 0
    like_rate: float = 0.0
    select_rate: float = 0.0
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AdminLogin(BaseModel):
    email: str
    password: str


class AdminDishCreate(BaseModel):
    meal_id: str
    meal_name: str
    components: str
    canonical_ingredients: str = ""
    prep_time_min: int = 20
    complexity: str = "Medium"
    jain_safe: bool = True
    primary_meal_type: str = "Lunch"
    secondary_meal_type: str = ""
    cuisine: str = "North Indian"
    base: str = "Roti"
    notes: str = ""


ML_CONFIG = MLConfig()
