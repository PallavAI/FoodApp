"""
Backend tests for Home Recommendations feature
Tests:
- GET /api/meals/personalized - returns personalized recommendations for each meal type
- POST /api/actions - saves skip and select actions correctly
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test user credentials
TEST_USER_EMAIL = "testprofile@example.com"


class TestPersonalizedMeals:
    """Tests for GET /api/meals/personalized endpoint"""
    
    def test_personalized_breakfast_returns_meals(self):
        """Test that personalized endpoint returns breakfast meals"""
        response = requests.get(
            f"{BASE_URL}/api/meals/personalized",
            params={"meal_type": "breakfast"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "meals" in data, "Response should contain 'meals' key"
        assert isinstance(data["meals"], list), "meals should be a list"
        assert len(data["meals"]) > 0, "Should return at least one meal"
        
        # Check meal structure
        first_meal = data["meals"][0]
        assert "meal" in first_meal, "Each item should have 'meal' key"
        meal = first_meal["meal"]
        assert "meal_name" in meal, "Meal should have meal_name"
        assert "meal_id" in meal, "Meal should have meal_id"
        assert "calories" in meal, "Meal should have calories"
        assert "protein" in meal, "Meal should have protein"
        assert "prep_time_min" in meal, "Meal should have prep_time_min"
        assert "image_url" in meal, "Meal should have image_url"
        print(f"SUCCESS: Breakfast personalized returned {len(data['meals'])} meals")
    
    def test_personalized_lunch_returns_meals(self):
        """Test that personalized endpoint returns lunch meals"""
        response = requests.get(
            f"{BASE_URL}/api/meals/personalized",
            params={"meal_type": "lunch"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "meals" in data
        assert len(data["meals"]) > 0
        
        # Verify meal type matches
        first_meal = data["meals"][0]["meal"]
        meal_type = first_meal.get("primary_meal_type", "").lower()
        secondary = first_meal.get("secondary_meal_type", "") or ""
        assert meal_type == "lunch" or secondary.lower() == "lunch", \
            f"Meal should be lunch type, got primary={meal_type}, secondary={secondary}"
        print(f"SUCCESS: Lunch personalized returned {len(data['meals'])} meals")
    
    def test_personalized_dinner_returns_meals(self):
        """Test that personalized endpoint returns dinner meals"""
        response = requests.get(
            f"{BASE_URL}/api/meals/personalized",
            params={"meal_type": "dinner"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "meals" in data
        assert len(data["meals"]) > 0
        print(f"SUCCESS: Dinner personalized returned {len(data['meals'])} meals")
    
    def test_personalized_with_user_email(self):
        """Test personalized endpoint with user_email parameter"""
        response = requests.get(
            f"{BASE_URL}/api/meals/personalized",
            params={"meal_type": "breakfast", "user_email": TEST_USER_EMAIL}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "meals" in data
        assert "user_has_history" in data, "Response should include user_has_history"
        assert "day_of_week" in data, "Response should include day_of_week"
        print(f"SUCCESS: Personalized with user_email works, user_has_history={data['user_has_history']}")
    
    def test_personalized_response_structure(self):
        """Test that personalized response has correct structure"""
        response = requests.get(
            f"{BASE_URL}/api/meals/personalized",
            params={"meal_type": "breakfast", "user_email": TEST_USER_EMAIL}
        )
        assert response.status_code == 200
        
        data = response.json()
        
        # Check top-level structure
        required_fields = ["meals", "user_has_history", "day_of_week", "has_new_dishes"]
        for field in required_fields:
            assert field in data, f"Response should have '{field}' field"
        
        # Check meal item structure
        if len(data["meals"]) > 0:
            meal_item = data["meals"][0]
            meal_fields = ["meal", "score", "reason", "is_personalized", "is_new_dish", "is_exploration"]
            for field in meal_fields:
                assert field in meal_item, f"Meal item should have '{field}' field"
        
        print("SUCCESS: Personalized response structure is correct")
    
    def test_personalized_invalid_meal_type(self):
        """Test personalized endpoint with invalid meal type returns empty"""
        response = requests.get(
            f"{BASE_URL}/api/meals/personalized",
            params={"meal_type": "invalid_type"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["meals"] == [], "Invalid meal type should return empty meals list"
        print("SUCCESS: Invalid meal type returns empty list")


class TestUserActions:
    """Tests for POST /api/actions endpoint"""
    
    def test_save_select_action(self):
        """Test saving a select action"""
        action_data = {
            "user_email": TEST_USER_EMAIL,
            "action_type": "select",
            "meal_id": "test-meal-id-select",
            "meal_name": "Test Meal Select",
            "meal_type": "breakfast",
            "cuisine": "Indian",
            "base": "Rice",
            "complexity": "Easy"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/actions",
            json=action_data
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "message" in data, "Response should have message"
        assert data["action_type"] == "select", "Action type should be 'select'"
        print("SUCCESS: Select action saved correctly")
    
    def test_save_skip_action(self):
        """Test saving a skip action"""
        action_data = {
            "user_email": TEST_USER_EMAIL,
            "action_type": "skip",
            "meal_id": "test-meal-id-skip",
            "meal_name": "Test Meal Skip",
            "meal_type": "lunch",
            "cuisine": "North Indian",
            "base": "Roti",
            "complexity": "Medium"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/actions",
            json=action_data
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["action_type"] == "skip"
        print("SUCCESS: Skip action saved correctly")
    
    def test_save_action_missing_fields(self):
        """Test that missing required fields returns error"""
        action_data = {
            "user_email": TEST_USER_EMAIL,
            # Missing other required fields
        }
        
        response = requests.post(
            f"{BASE_URL}/api/actions",
            json=action_data
        )
        # Should return 422 for validation error
        assert response.status_code == 422, f"Expected 422 for missing fields, got {response.status_code}"
        print("SUCCESS: Missing fields returns 422 validation error")
    
    def test_action_persists_in_preferences(self):
        """Test that saved actions affect user preferences"""
        # First save a select action
        unique_meal_id = f"test-persist-{int(time.time())}"
        action_data = {
            "user_email": TEST_USER_EMAIL,
            "action_type": "select",
            "meal_id": unique_meal_id,
            "meal_name": "Test Persist Meal",
            "meal_type": "dinner",
            "cuisine": "Continental",
            "base": "Other",
            "complexity": "Easy"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/actions",
            json=action_data
        )
        assert response.status_code == 200
        
        # Now check preferences endpoint
        prefs_response = requests.get(
            f"{BASE_URL}/api/actions/{TEST_USER_EMAIL}/preferences"
        )
        assert prefs_response.status_code == 200
        
        prefs = prefs_response.json()
        assert "selected_meal_ids" in prefs, "Preferences should have selected_meal_ids"
        assert unique_meal_id in prefs["selected_meal_ids"], \
            f"Selected meal {unique_meal_id} should be in preferences"
        print("SUCCESS: Action persists in user preferences")


class TestSeenMeals:
    """Tests for POST /api/seen endpoint"""
    
    def test_track_seen_meals(self):
        """Test tracking seen meals"""
        seen_data = {
            "user_email": TEST_USER_EMAIL,
            "meal_ids": ["meal-1", "meal-2", "meal-3"]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/seen",
            json=seen_data
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "message" in data
        assert "3 meals" in data["message"], f"Expected '3 meals' in message, got: {data['message']}"
        print("SUCCESS: Seen meals tracked correctly")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
