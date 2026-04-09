"""
Backend API Tests for KhanaFix Home Page Redesign
Tests: GET /api/meals/personalized, POST /api/actions, POST /api/history
"""
import pytest
import requests
import os
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://content-kitchen-1.preview.emergentagent.com')

# Test user credentials
TEST_USER_EMAIL = "testprofile@example.com"
TEST_MEMBER_ID = "eb388203-f351-4373-8ece-3b4514156ea2"


class TestPersonalizedMealsAPI:
    """Tests for GET /api/meals/personalized endpoint"""
    
    def test_get_breakfast_recommendations(self):
        """Test getting personalized breakfast recommendations"""
        response = requests.get(
            f"{BASE_URL}/api/meals/personalized",
            params={"meal_type": "breakfast", "user_email": TEST_USER_EMAIL}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "meals" in data, "Response should contain 'meals' field"
        assert "user_has_history" in data, "Response should contain 'user_has_history' field"
        assert "day_of_week" in data, "Response should contain 'day_of_week' field"
        assert "has_new_dishes" in data, "Response should contain 'has_new_dishes' field"
        
        # Verify meals structure
        if len(data["meals"]) > 0:
            meal = data["meals"][0]
            assert "meal" in meal, "Each item should have 'meal' field"
            assert "score" in meal, "Each item should have 'score' field"
            assert "reason" in meal, "Each item should have 'reason' field"
            
            # Verify meal data
            meal_data = meal["meal"]
            assert "meal_id" in meal_data, "Meal should have 'meal_id'"
            assert "meal_name" in meal_data, "Meal should have 'meal_name'"
            assert "calories" in meal_data, "Meal should have 'calories'"
            assert "protein" in meal_data, "Meal should have 'protein'"
            assert "prep_time_min" in meal_data, "Meal should have 'prep_time_min'"
            assert "image_url" in meal_data, "Meal should have 'image_url'"
        
        print(f"✓ Breakfast recommendations: {len(data['meals'])} meals returned")
    
    def test_get_lunch_recommendations(self):
        """Test getting personalized lunch recommendations"""
        response = requests.get(
            f"{BASE_URL}/api/meals/personalized",
            params={"meal_type": "lunch", "user_email": TEST_USER_EMAIL}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["meals"]) > 0, "Should return at least one lunch meal"
        
        # Verify meal type
        for item in data["meals"][:3]:
            meal = item["meal"]
            assert meal["primary_meal_type"] in ["Lunch", "Dinner"] or \
                   meal.get("secondary_meal_type") in ["Lunch", "Dinner"], \
                   f"Meal {meal['meal_name']} should be suitable for lunch"
        
        print(f"✓ Lunch recommendations: {len(data['meals'])} meals returned")
    
    def test_get_dinner_recommendations(self):
        """Test getting personalized dinner recommendations"""
        response = requests.get(
            f"{BASE_URL}/api/meals/personalized",
            params={"meal_type": "dinner", "user_email": TEST_USER_EMAIL}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["meals"]) > 0, "Should return at least one dinner meal"
        print(f"✓ Dinner recommendations: {len(data['meals'])} meals returned")
    
    def test_personalized_without_user_email(self):
        """Test getting recommendations without user email (anonymous)"""
        response = requests.get(
            f"{BASE_URL}/api/meals/personalized",
            params={"meal_type": "breakfast"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["user_has_history"] == False, "Anonymous user should have no history"
        print("✓ Anonymous recommendations work correctly")
    
    def test_invalid_meal_type(self):
        """Test with invalid meal type returns empty meals"""
        response = requests.get(
            f"{BASE_URL}/api/meals/personalized",
            params={"meal_type": "invalid_type"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["meals"]) == 0, "Invalid meal type should return empty meals"
        print("✓ Invalid meal type handled correctly")


class TestActionsAPI:
    """Tests for POST /api/actions endpoint"""
    
    def test_save_select_action(self):
        """Test saving a 'select' action (tick button)"""
        payload = {
            "user_email": TEST_USER_EMAIL,
            "action_type": "select",
            "meal_id": "poha",
            "meal_name": "Poha",
            "meal_type": "breakfast",
            "cuisine": "Indian",
            "base": "Rice",
            "complexity": "Easy"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/actions",
            json=payload
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["message"] == "Action saved", "Should confirm action saved"
        assert data["action_type"] == "select", "Should return correct action type"
        print("✓ Select action saved successfully")
    
    def test_save_skip_action(self):
        """Test saving a 'skip' action (X button)"""
        payload = {
            "user_email": TEST_USER_EMAIL,
            "action_type": "skip",
            "meal_id": "upma",
            "meal_name": "Upma",
            "meal_type": "breakfast",
            "cuisine": "South Indian",
            "base": "Other",
            "complexity": "Easy"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/actions",
            json=payload
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["action_type"] == "skip"
        print("✓ Skip action saved successfully")
    
    def test_save_like_action(self):
        """Test saving a 'like' action"""
        payload = {
            "user_email": TEST_USER_EMAIL,
            "action_type": "like",
            "meal_id": "rajma-rice",
            "meal_name": "Rajma + Rice",
            "meal_type": "lunch",
            "cuisine": "Indian",
            "base": "Rice",
            "complexity": "Easy"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/actions",
            json=payload
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["action_type"] == "like"
        print("✓ Like action saved successfully")
    
    def test_action_missing_required_fields(self):
        """Test action with missing required fields returns 422"""
        payload = {
            "user_email": TEST_USER_EMAIL,
            "action_type": "select"
            # Missing meal_id, meal_name, meal_type, etc.
        }
        
        response = requests.post(
            f"{BASE_URL}/api/actions",
            json=payload
        )
        assert response.status_code == 422, "Should return 422 for missing fields"
        print("✓ Missing fields validation works correctly")


class TestHistoryAPI:
    """Tests for POST /api/history endpoint"""
    
    def test_save_meal_to_history(self):
        """Test saving a meal selection to history"""
        today = datetime.now().strftime("%Y-%m-%d")
        payload = {
            "user_email": TEST_USER_EMAIL,
            "meal_type": "breakfast",
            "meal_id": "poha",
            "meal_name": "Poha",
            "meal_image": "https://images.pexels.com/photos/20408460/pexels-photo-20408460.jpeg",
            "date": today
        }
        
        response = requests.post(
            f"{BASE_URL}/api/history",
            json=payload
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "message" in data, "Should return message"
        assert data["message"] in ["History saved", "History updated"]
        print(f"✓ Meal history saved: {data['message']}")
    
    def test_update_existing_history(self):
        """Test updating an existing history entry for same date/meal_type"""
        today = datetime.now().strftime("%Y-%m-%d")
        
        # First save
        payload1 = {
            "user_email": TEST_USER_EMAIL,
            "meal_type": "lunch",
            "meal_id": "rajma-rice",
            "meal_name": "Rajma + Rice",
            "meal_image": "https://example.com/rajma.jpg",
            "date": today
        }
        requests.post(f"{BASE_URL}/api/history", json=payload1)
        
        # Update with different meal
        payload2 = {
            "user_email": TEST_USER_EMAIL,
            "meal_type": "lunch",
            "meal_id": "chole-plain-rice",
            "meal_name": "Chole + Plain Rice",
            "meal_image": "https://example.com/chole.jpg",
            "date": today
        }
        response = requests.post(f"{BASE_URL}/api/history", json=payload2)
        
        assert response.status_code == 200
        data = response.json()
        assert data.get("updated") == True or data.get("created") == True
        print("✓ History update works correctly")
    
    def test_get_user_history(self):
        """Test getting meal history for a user"""
        response = requests.get(
            f"{BASE_URL}/api/history/{TEST_USER_EMAIL}"
        )
        assert response.status_code == 200
        
        data = response.json()
        assert isinstance(data, list), "Should return a list"
        
        if len(data) > 0:
            day = data[0]
            assert "date" in day, "Each day should have 'date'"
            assert "meals" in day, "Each day should have 'meals'"
            print(f"✓ User history retrieved: {len(data)} days")
        else:
            print("✓ User history retrieved: empty (no history yet)")


class TestUserPreferencesAPI:
    """Tests for GET /api/actions/{user_email}/preferences endpoint"""
    
    def test_get_user_preferences(self):
        """Test getting computed user preferences from actions"""
        response = requests.get(
            f"{BASE_URL}/api/actions/{TEST_USER_EMAIL}/preferences"
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "preferred_cuisines" in data, "Should have preferred_cuisines"
        assert "preferred_bases" in data, "Should have preferred_bases"
        assert "liked_meal_ids" in data, "Should have liked_meal_ids"
        assert "selected_meal_ids" in data, "Should have selected_meal_ids"
        assert "skipped_meal_ids" in data, "Should have skipped_meal_ids"
        assert "total_actions" in data, "Should have total_actions"
        
        print(f"✓ User preferences retrieved: {data['total_actions']} total actions")


class TestSeenMealsAPI:
    """Tests for POST /api/seen endpoint"""
    
    def test_track_seen_meals(self):
        """Test tracking meals shown to user"""
        payload = {
            "user_email": TEST_USER_EMAIL,
            "meal_ids": ["poha", "upma", "idli-chutney-sambar"]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/seen",
            json=payload
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "message" in data
        assert "3 meals" in data["message"]
        print("✓ Seen meals tracked successfully")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
