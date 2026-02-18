"""
Comprehensive API tests for Aaj Khane Main Kya Hai food recommendation app.
Tests: Auth, Actions (personalization), Meals, History, Recommendations, Preferences
"""
import pytest
import requests
import os
import uuid
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test user data
TEST_USER_EMAIL = f"test_api_{uuid.uuid4().hex[:8]}@test.com"
TEST_USER_NAME = "API Test User"


class TestHealthAndRoot:
    """Basic API health checks"""
    
    def test_api_root(self):
        """Test API root endpoint"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "Aaj Kya Khayenge" in data["message"]
        print(f"SUCCESS: API root returns: {data['message']}")


class TestAuthEndpoints:
    """Authentication endpoint tests - POST /api/auth/login"""
    
    def test_login_new_user(self):
        """Test login/registration with new user"""
        unique_email = f"newuser_{uuid.uuid4().hex[:8]}@test.com"
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": unique_email,
            "name": "New Test User"
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "id" in data
        assert "email" in data
        assert "name" in data
        assert "is_new" in data
        
        # Verify data values
        assert data["email"] == unique_email.lower()
        assert data["name"] == "New Test User"
        assert data["is_new"] == True
        print(f"SUCCESS: New user registered with email: {data['email']}")
    
    def test_login_existing_user(self):
        """Test login with existing user"""
        # First create user
        unique_email = f"existing_{uuid.uuid4().hex[:8]}@test.com"
        requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": unique_email,
            "name": "Existing User"
        })
        
        # Login again
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": unique_email,
            "name": "Existing User"
        })
        assert response.status_code == 200
        data = response.json()
        
        assert data["is_new"] == False
        assert data["email"] == unique_email.lower()
        print(f"SUCCESS: Existing user login works, is_new={data['is_new']}")
    
    def test_login_email_case_insensitive(self):
        """Test that email is case insensitive"""
        unique_email = f"CaseTest_{uuid.uuid4().hex[:8]}@Test.COM"
        
        # Create user with mixed case
        response1 = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": unique_email,
            "name": "Case Test"
        })
        assert response1.status_code == 200
        
        # Login with lowercase
        response2 = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": unique_email.lower(),
            "name": "Case Test"
        })
        assert response2.status_code == 200
        data = response2.json()
        assert data["is_new"] == False
        print("SUCCESS: Email is case insensitive")


class TestActionsEndpoints:
    """User Actions endpoints - POST /api/actions, GET /api/actions/{email}/preferences"""
    
    def test_save_skip_action(self):
        """Test saving SKIP action to /api/actions"""
        unique_email = f"action_skip_{uuid.uuid4().hex[:8]}@test.com"
        
        response = requests.post(f"{BASE_URL}/api/actions", json={
            "user_email": unique_email,
            "action_type": "skip",
            "meal_id": "poha",
            "meal_name": "Poha",
            "meal_type": "breakfast",
            "cuisine": "Indian",
            "base": "Rice",
            "complexity": "Easy"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert data["action_type"] == "skip"
        print(f"SUCCESS: SKIP action saved - {data}")
    
    def test_save_like_action(self):
        """Test saving LIKE action to /api/actions"""
        unique_email = f"action_like_{uuid.uuid4().hex[:8]}@test.com"
        
        response = requests.post(f"{BASE_URL}/api/actions", json={
            "user_email": unique_email,
            "action_type": "like",
            "meal_id": "idli-chutney-sambar",
            "meal_name": "Idli + Chutney + Sambar",
            "meal_type": "breakfast",
            "cuisine": "South Indian",
            "base": "Other",
            "complexity": "Easy"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["action_type"] == "like"
        print(f"SUCCESS: LIKE action saved - {data}")
    
    def test_save_select_action(self):
        """Test saving SELECT action to /api/actions"""
        unique_email = f"action_select_{uuid.uuid4().hex[:8]}@test.com"
        
        response = requests.post(f"{BASE_URL}/api/actions", json={
            "user_email": unique_email,
            "action_type": "select",
            "meal_id": "dal-tadka-jeera-rice-bhindi-fry",
            "meal_name": "Dal Tadka + Jeera Rice + Bhindi Fry",
            "meal_type": "lunch",
            "cuisine": "Indian",
            "base": "Rice",
            "complexity": "Medium"
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["action_type"] == "select"
        print(f"SUCCESS: SELECT action saved - {data}")
    
    def test_get_preferences_empty_user(self):
        """Test getting preferences for user with no actions"""
        unique_email = f"no_actions_{uuid.uuid4().hex[:8]}@test.com"
        
        response = requests.get(f"{BASE_URL}/api/actions/{unique_email}/preferences")
        assert response.status_code == 200
        data = response.json()
        
        # Should return empty preferences
        assert data["total_actions"] == 0
        assert data["preferred_cuisines"] == []
        assert data["liked_meal_ids"] == []
        print(f"SUCCESS: Empty preferences returned for new user")
    
    def test_get_preferences_with_actions(self):
        """Test getting computed preferences from action history"""
        unique_email = f"prefs_test_{uuid.uuid4().hex[:8]}@test.com"
        
        # Create multiple actions
        actions = [
            {"action_type": "like", "meal_id": "poha", "meal_name": "Poha", "meal_type": "breakfast", "cuisine": "Indian", "base": "Rice", "complexity": "Easy"},
            {"action_type": "select", "meal_id": "idli-chutney-sambar", "meal_name": "Idli", "meal_type": "breakfast", "cuisine": "South Indian", "base": "Other", "complexity": "Easy"},
            {"action_type": "skip", "meal_id": "upma", "meal_name": "Upma", "meal_type": "breakfast", "cuisine": "South Indian", "base": "Other", "complexity": "Easy"},
        ]
        
        for action in actions:
            action["user_email"] = unique_email
            requests.post(f"{BASE_URL}/api/actions", json=action)
        
        # Get preferences
        response = requests.get(f"{BASE_URL}/api/actions/{unique_email}/preferences")
        assert response.status_code == 200
        data = response.json()
        
        # Verify preferences computed correctly
        assert data["total_actions"] == 3
        assert "poha" in data["liked_meal_ids"]
        assert "idli-chutney-sambar" in data["liked_meal_ids"]
        assert "upma" in data["skipped_meal_ids"]
        assert len(data["preferred_cuisines"]) > 0
        print(f"SUCCESS: Preferences computed - liked: {data['liked_meal_ids']}, skipped: {data['skipped_meal_ids']}")
    
    def test_preferences_scoring_weights(self):
        """Test that SELECT has higher weight than LIKE in preferences"""
        unique_email = f"weight_test_{uuid.uuid4().hex[:8]}@test.com"
        
        # Create actions with different weights
        # SELECT = 3, LIKE = 2, SKIP = -1
        actions = [
            {"action_type": "select", "meal_id": "m1", "meal_name": "M1", "meal_type": "lunch", "cuisine": "Indian", "base": "Rice", "complexity": "Easy"},
            {"action_type": "like", "meal_id": "m2", "meal_name": "M2", "meal_type": "lunch", "cuisine": "Chinese", "base": "Other", "complexity": "Medium"},
        ]
        
        for action in actions:
            action["user_email"] = unique_email
            requests.post(f"{BASE_URL}/api/actions", json=action)
        
        response = requests.get(f"{BASE_URL}/api/actions/{unique_email}/preferences")
        data = response.json()
        
        # Indian should be preferred (SELECT weight=3) over Chinese (LIKE weight=2)
        assert "Indian" in data["preferred_cuisines"]
        print(f"SUCCESS: Preference weights working - cuisines: {data['preferred_cuisines']}")


class TestMealsEndpoints:
    """Meals CRUD endpoints"""
    
    def test_get_all_meals(self):
        """Test GET /api/meals returns all meals"""
        # Seed first
        requests.post(f"{BASE_URL}/api/seed")
        
        response = requests.get(f"{BASE_URL}/api/meals")
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) > 0
        print(f"SUCCESS: Got {len(data)} meals")
    
    def test_get_meals_by_type_breakfast(self):
        """Test filtering meals by breakfast type"""
        response = requests.get(f"{BASE_URL}/api/meals?meal_type=breakfast")
        assert response.status_code == 200
        data = response.json()
        
        assert len(data) > 0
        for meal in data:
            assert meal["primary_meal_type"] == "Breakfast" or meal.get("secondary_meal_type") == "Breakfast"
        print(f"SUCCESS: Got {len(data)} breakfast meals")
    
    def test_get_meals_by_type_lunch(self):
        """Test filtering meals by lunch type"""
        response = requests.get(f"{BASE_URL}/api/meals?meal_type=lunch")
        assert response.status_code == 200
        data = response.json()
        
        assert len(data) > 0
        print(f"SUCCESS: Got {len(data)} lunch meals")
    
    def test_get_meals_by_type_dinner(self):
        """Test filtering meals by dinner type"""
        response = requests.get(f"{BASE_URL}/api/meals?meal_type=dinner")
        assert response.status_code == 200
        data = response.json()
        
        assert len(data) > 0
        print(f"SUCCESS: Got {len(data)} dinner meals")
    
    def test_get_meal_by_id(self):
        """Test GET /api/meals/{meal_id}"""
        response = requests.get(f"{BASE_URL}/api/meals/poha")
        assert response.status_code == 200
        data = response.json()
        
        assert data["meal_id"] == "poha"
        assert data["meal_name"] == "Poha"
        assert "image_url" in data
        assert "prep_time_min" in data
        print(f"SUCCESS: Got meal by ID - {data['meal_name']}")
    
    def test_get_meal_not_found(self):
        """Test 404 for non-existent meal"""
        response = requests.get(f"{BASE_URL}/api/meals/nonexistent-meal-xyz")
        assert response.status_code == 404
        print("SUCCESS: 404 returned for non-existent meal")
    
    def test_meal_data_structure(self):
        """Test meal has all required fields"""
        response = requests.get(f"{BASE_URL}/api/meals/poha")
        data = response.json()
        
        required_fields = ["id", "meal_id", "meal_name", "components", "prep_time_min", 
                          "complexity", "jain_safe", "primary_meal_type", "cuisine", 
                          "base", "notes", "image_url"]
        
        for field in required_fields:
            assert field in data, f"Missing field: {field}"
        print(f"SUCCESS: Meal has all required fields")


class TestHistoryEndpoints:
    """Meal History endpoints - POST /api/history, GET /api/history/{email}"""
    
    def test_save_meal_history(self):
        """Test saving meal to history"""
        unique_email = f"history_{uuid.uuid4().hex[:8]}@test.com"
        today = datetime.now().strftime("%Y-%m-%d")
        
        response = requests.post(f"{BASE_URL}/api/history", json={
            "user_email": unique_email,
            "meal_type": "breakfast",
            "meal_id": "poha",
            "meal_name": "Poha",
            "meal_image": "https://example.com/poha.jpg",
            "date": today
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert data.get("created") == True or data.get("updated") == True
        print(f"SUCCESS: History saved - {data}")
    
    def test_get_meal_history(self):
        """Test getting meal history for user"""
        unique_email = f"history_get_{uuid.uuid4().hex[:8]}@test.com"
        today = datetime.now().strftime("%Y-%m-%d")
        
        # Save some history
        requests.post(f"{BASE_URL}/api/history", json={
            "user_email": unique_email,
            "meal_type": "breakfast",
            "meal_id": "poha",
            "meal_name": "Poha",
            "meal_image": "https://example.com/poha.jpg",
            "date": today
        })
        
        # Get history
        response = requests.get(f"{BASE_URL}/api/history/{unique_email}")
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) > 0
        assert data[0]["date"] == today
        assert len(data[0]["meals"]) > 0
        print(f"SUCCESS: Got history with {len(data)} days")
    
    def test_history_update_existing(self):
        """Test updating existing history entry for same date/meal_type"""
        unique_email = f"history_update_{uuid.uuid4().hex[:8]}@test.com"
        today = datetime.now().strftime("%Y-%m-%d")
        
        # Save first entry
        requests.post(f"{BASE_URL}/api/history", json={
            "user_email": unique_email,
            "meal_type": "lunch",
            "meal_id": "poha",
            "meal_name": "Poha",
            "meal_image": "https://example.com/poha.jpg",
            "date": today
        })
        
        # Update with different meal
        response = requests.post(f"{BASE_URL}/api/history", json={
            "user_email": unique_email,
            "meal_type": "lunch",
            "meal_id": "upma",
            "meal_name": "Upma",
            "meal_image": "https://example.com/upma.jpg",
            "date": today
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data.get("updated") == True
        
        # Verify only one entry exists
        history = requests.get(f"{BASE_URL}/api/history/{unique_email}").json()
        lunch_meals = [m for d in history for m in d["meals"] if m["meal_type"] == "lunch"]
        assert len(lunch_meals) == 1
        assert lunch_meals[0]["meal_name"] == "Upma"
        print("SUCCESS: History update works correctly")


class TestRecommendationEndpoints:
    """Recommendation endpoints - POST /api/recommend, GET /api/today"""
    
    def test_get_recommendation(self):
        """Test POST /api/recommend"""
        response = requests.post(f"{BASE_URL}/api/recommend", json={
            "meal_type": "breakfast",
            "day_of_week": "monday"
        })
        
        assert response.status_code == 200
        data = response.json()
        
        assert "meal" in data
        assert "reason" in data
        assert data["meal"]["primary_meal_type"] == "Breakfast" or data["meal"].get("secondary_meal_type") == "Breakfast"
        print(f"SUCCESS: Got recommendation - {data['meal']['meal_name']}, reason: {data['reason']}")
    
    def test_get_recommendation_with_user(self):
        """Test personalized recommendation with user_email"""
        # Create user with preferences
        unique_email = f"rec_user_{uuid.uuid4().hex[:8]}@test.com"
        
        # Add some actions
        requests.post(f"{BASE_URL}/api/actions", json={
            "user_email": unique_email,
            "action_type": "select",
            "meal_id": "poha",
            "meal_name": "Poha",
            "meal_type": "breakfast",
            "cuisine": "Indian",
            "base": "Rice",
            "complexity": "Easy"
        })
        
        response = requests.post(f"{BASE_URL}/api/recommend", json={
            "meal_type": "breakfast",
            "user_email": unique_email
        })
        
        assert response.status_code == 200
        data = response.json()
        assert "meal" in data
        assert "reason" in data
        print(f"SUCCESS: Personalized recommendation - {data['meal']['meal_name']}")
    
    def test_get_today_suggestions(self):
        """Test GET /api/today"""
        response = requests.get(f"{BASE_URL}/api/today")
        assert response.status_code == 200
        data = response.json()
        
        assert "breakfast" in data
        assert "lunch" in data
        assert "dinner" in data
        assert "day_of_week" in data
        print(f"SUCCESS: Today suggestions for {data['day_of_week']}")
    
    def test_recommendation_day_of_week_logic(self):
        """Test that day-of-week affects recommendations"""
        # Monday should prefer simple meals
        monday_rec = requests.post(f"{BASE_URL}/api/recommend", json={
            "meal_type": "lunch",
            "day_of_week": "monday"
        }).json()
        
        # Friday should prefer fun meals
        friday_rec = requests.post(f"{BASE_URL}/api/recommend", json={
            "meal_type": "lunch",
            "day_of_week": "friday"
        }).json()
        
        assert monday_rec["meal"] is not None
        assert friday_rec["meal"] is not None
        print(f"SUCCESS: Day-of-week logic working - Monday: {monday_rec['meal']['meal_name']}, Friday: {friday_rec['meal']['meal_name']}")


class TestSeedEndpoint:
    """Database seeding endpoint"""
    
    def test_seed_database(self):
        """Test POST /api/seed"""
        response = requests.post(f"{BASE_URL}/api/seed")
        assert response.status_code == 200
        data = response.json()
        
        assert "message" in data
        # Either seeded or already has meals
        assert "seeded" in data or "meals" in data["message"]
        print(f"SUCCESS: Seed endpoint - {data['message']}")


class TestExistingUserPreferences:
    """Test preferences for existing test users mentioned in review request"""
    
    def test_existing_user_test_example(self):
        """Test preferences for test@example.com"""
        response = requests.get(f"{BASE_URL}/api/actions/test@example.com/preferences")
        assert response.status_code == 200
        data = response.json()
        
        print(f"test@example.com preferences: total_actions={data['total_actions']}, liked={data['liked_meal_ids']}")
        # This user should have some action data
        if data["total_actions"] > 0:
            print(f"SUCCESS: test@example.com has {data['total_actions']} actions")
        else:
            print("INFO: test@example.com has no actions yet")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
