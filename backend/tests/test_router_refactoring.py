"""
Backend Router Refactoring Tests
================================
Tests all 7 router files after server.py refactoring:
- auth.py: Login/register
- meals.py: Meals CRUD + V2 recommendations
- history.py: Meal history
- actions.py: User actions + preferences
- admin.py: Admin panel
- ml.py: ML foundation endpoints
- members.py: Member profile + dislikes
"""

import pytest
import requests
import os
import uuid
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
ADMIN_EMAIL = "pallav.modi@gmail.com"
ADMIN_PASSWORD = "Khuma83@"
TEST_USER_EMAIL = f"router_test_{uuid.uuid4().hex[:8]}@example.com"
TEST_USER_NAME = "Router Test User"


class TestRootEndpoint:
    """Test root API endpoint"""
    
    def test_api_root(self):
        """Test GET /api/ returns welcome message"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "Aaj Kya Khayenge" in data["message"]
        print(f"✓ Root endpoint working: {data['message']}")


class TestAuthRouter:
    """Test auth.py router endpoints"""
    
    def test_login_new_user(self):
        """Test POST /api/auth/login - Register new user"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_USER_EMAIL,
            "name": TEST_USER_NAME
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "id" in data
        assert "email" in data
        assert "name" in data
        assert "is_new" in data
        assert "member_id" in data
        assert "preferences_completed" in data
        
        # Verify values
        assert data["email"] == TEST_USER_EMAIL.lower()
        assert data["name"] == TEST_USER_NAME
        assert data["is_new"] == True
        assert len(data["member_id"]) > 0
        print(f"✓ New user registered: {data['email']}, member_id: {data['member_id']}")
        
        # Store for later tests
        pytest.test_user_id = data["id"]
        pytest.test_member_id = data["member_id"]
    
    def test_login_existing_user(self):
        """Test POST /api/auth/login - Login existing user"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_USER_EMAIL,
            "name": TEST_USER_NAME
        })
        assert response.status_code == 200
        data = response.json()
        
        # Should not be new on second login
        assert data["is_new"] == False
        assert data["email"] == TEST_USER_EMAIL.lower()
        print(f"✓ Existing user login: is_new={data['is_new']}")


class TestMealsRouter:
    """Test meals.py router endpoints"""
    
    def test_get_all_meals(self):
        """Test GET /api/meals - Get all meals"""
        response = requests.get(f"{BASE_URL}/api/meals")
        assert response.status_code == 200
        meals = response.json()
        
        assert isinstance(meals, list)
        assert len(meals) >= 50, f"Expected at least 50 meals, got {len(meals)}"
        
        # Verify meal structure
        meal = meals[0]
        required_fields = ["meal_id", "meal_name", "primary_meal_type", "cuisine", "base", "image_url"]
        for field in required_fields:
            assert field in meal, f"Missing field: {field}"
        
        print(f"✓ Got {len(meals)} meals")
    
    def test_get_meals_by_type_breakfast(self):
        """Test GET /api/meals?meal_type=Breakfast - Filter by meal type"""
        response = requests.get(f"{BASE_URL}/api/meals?meal_type=Breakfast")
        assert response.status_code == 200
        meals = response.json()
        
        assert isinstance(meals, list)
        assert len(meals) > 0
        
        # Verify all meals are breakfast
        for meal in meals:
            assert meal["primary_meal_type"] == "Breakfast" or meal.get("secondary_meal_type") == "Breakfast"
        
        print(f"✓ Got {len(meals)} breakfast meals")
    
    def test_get_meals_by_type_lunch(self):
        """Test GET /api/meals?meal_type=Lunch - Filter by meal type"""
        response = requests.get(f"{BASE_URL}/api/meals?meal_type=Lunch")
        assert response.status_code == 200
        meals = response.json()
        
        assert isinstance(meals, list)
        assert len(meals) > 0
        print(f"✓ Got {len(meals)} lunch meals")
    
    def test_get_meals_by_type_dinner(self):
        """Test GET /api/meals?meal_type=Dinner - Filter by meal type"""
        response = requests.get(f"{BASE_URL}/api/meals?meal_type=Dinner")
        assert response.status_code == 200
        meals = response.json()
        
        assert isinstance(meals, list)
        assert len(meals) > 0
        print(f"✓ Got {len(meals)} dinner meals")
    
    def test_get_personalized_meals_v2(self):
        """Test GET /api/meals/personalized - V2 recommendation engine"""
        response = requests.get(f"{BASE_URL}/api/meals/personalized", params={
            "meal_type": "lunch",
            "user_email": TEST_USER_EMAIL
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "meals" in data
        assert "user_has_history" in data
        assert "day_of_week" in data
        assert "has_new_dishes" in data
        
        # Should return meals (all matching meals sorted by score)
        assert len(data["meals"]) >= 5, f"Expected at least 5 meals, got {len(data['meals'])}"
        
        # Verify meal structure
        for meal_data in data["meals"]:
            assert "meal" in meal_data
            assert "score" in meal_data
            assert "reason" in meal_data
            assert "is_personalized" in meal_data
        
        print(f"✓ V2 personalized meals: {len(data['meals'])} meals, day={data['day_of_week']}")
    
    def test_get_personalized_meals_with_exclusion(self):
        """Test GET /api/meals/personalized with exclude_meal_ids parameter"""
        # First get some meals to exclude
        response = requests.get(f"{BASE_URL}/api/meals/personalized", params={
            "meal_type": "lunch",
            "user_email": TEST_USER_EMAIL
        })
        first_meals = response.json()["meals"]
        exclude_ids = ",".join([m["meal"]["meal_id"] for m in first_meals[:3]])
        
        # Now request with exclusion
        response = requests.get(f"{BASE_URL}/api/meals/personalized", params={
            "meal_type": "lunch",
            "user_email": TEST_USER_EMAIL,
            "exclude_meal_ids": exclude_ids
        })
        assert response.status_code == 200
        data = response.json()
        
        # Verify excluded meals are not in response
        returned_ids = [m["meal"]["meal_id"] for m in data["meals"]]
        excluded_list = exclude_ids.split(",")
        for excluded_id in excluded_list:
            assert excluded_id not in returned_ids, f"Excluded meal {excluded_id} should not be in response"
        
        print(f"✓ Cross-day exclusion working: excluded {len(excluded_list)} meals")
    
    def test_get_specific_meal(self):
        """Test GET /api/meals/{meal_id} - Get specific meal"""
        response = requests.get(f"{BASE_URL}/api/meals/poha")
        assert response.status_code == 200
        meal = response.json()
        
        assert meal["meal_id"] == "poha"
        assert meal["meal_name"] == "Poha"
        assert "image_url" in meal
        assert "ingredients" in meal
        assert "steps" in meal
        print(f"✓ Got specific meal: {meal['meal_name']}")
    
    def test_get_nonexistent_meal(self):
        """Test GET /api/meals/{meal_id} - 404 for nonexistent meal"""
        response = requests.get(f"{BASE_URL}/api/meals/nonexistent-meal-xyz")
        assert response.status_code == 404
        print("✓ 404 returned for nonexistent meal")


class TestHistoryRouter:
    """Test history.py router endpoints"""
    
    def test_save_meal_history(self):
        """Test POST /api/history - Save meal selection"""
        today = datetime.now().strftime("%Y-%m-%d")
        response = requests.post(f"{BASE_URL}/api/history", json={
            "user_email": TEST_USER_EMAIL,
            "meal_type": "lunch",
            "meal_id": "poha",
            "meal_name": "Poha",
            "meal_image": "/api/images/poha.jpg",
            "date": today
        })
        assert response.status_code == 200
        data = response.json()
        
        assert "message" in data
        assert data.get("created") == True or data.get("updated") == True
        print(f"✓ Meal history saved: {data['message']}")
    
    def test_get_meal_history(self):
        """Test GET /api/history/{user_email} - Get meal history"""
        response = requests.get(f"{BASE_URL}/api/history/{TEST_USER_EMAIL}")
        assert response.status_code == 200
        history = response.json()
        
        assert isinstance(history, list)
        if len(history) > 0:
            # Verify structure
            day_entry = history[0]
            assert "date" in day_entry
            assert "meals" in day_entry
            assert isinstance(day_entry["meals"], list)
        
        print(f"✓ Got meal history: {len(history)} days")


class TestActionsRouter:
    """Test actions.py router endpoints"""
    
    def test_save_user_action_like(self):
        """Test POST /api/actions - Save like action"""
        response = requests.post(f"{BASE_URL}/api/actions", json={
            "user_email": TEST_USER_EMAIL,
            "action_type": "like",
            "meal_id": "poha",
            "meal_name": "Poha",
            "meal_type": "breakfast",
            "cuisine": "Indian",
            "base": "Rice",
            "complexity": "Easy"
        })
        assert response.status_code == 200
        data = response.json()
        
        assert data["message"] == "Action saved"
        assert data["action_type"] == "like"
        print(f"✓ Like action saved")
    
    def test_save_user_action_skip(self):
        """Test POST /api/actions - Save skip action"""
        response = requests.post(f"{BASE_URL}/api/actions", json={
            "user_email": TEST_USER_EMAIL,
            "action_type": "skip",
            "meal_id": "upma",
            "meal_name": "Upma",
            "meal_type": "breakfast",
            "cuisine": "South Indian",
            "base": "Other",
            "complexity": "Easy"
        })
        assert response.status_code == 200
        data = response.json()
        
        assert data["action_type"] == "skip"
        print(f"✓ Skip action saved")
    
    def test_save_user_action_select(self):
        """Test POST /api/actions - Save select action"""
        response = requests.post(f"{BASE_URL}/api/actions", json={
            "user_email": TEST_USER_EMAIL,
            "action_type": "select",
            "meal_id": "rajma-rice",
            "meal_name": "Rajma + Rice",
            "meal_type": "lunch",
            "cuisine": "Indian",
            "base": "Rice",
            "complexity": "Easy"
        })
        assert response.status_code == 200
        data = response.json()
        
        assert data["action_type"] == "select"
        print(f"✓ Select action saved")
    
    def test_track_seen_meals(self):
        """Test POST /api/seen - Track seen meals"""
        response = requests.post(f"{BASE_URL}/api/seen", json={
            "user_email": TEST_USER_EMAIL,
            "meal_ids": ["poha", "upma", "idli-chutney-sambar"]
        })
        assert response.status_code == 200
        data = response.json()
        
        assert "Tracked 3 meals" in data["message"]
        print(f"✓ Seen meals tracked: {data['message']}")
    
    def test_get_user_preferences(self):
        """Test GET /api/actions/{user_email}/preferences - Get computed preferences"""
        response = requests.get(f"{BASE_URL}/api/actions/{TEST_USER_EMAIL}/preferences")
        assert response.status_code == 200
        prefs = response.json()
        
        # Verify structure
        assert "preferred_cuisines" in prefs
        assert "preferred_bases" in prefs
        assert "preferred_complexity" in prefs
        assert "liked_meal_ids" in prefs
        assert "selected_meal_ids" in prefs
        assert "skipped_meal_ids" in prefs
        assert "total_actions" in prefs
        
        # Should have actions from previous tests
        assert prefs["total_actions"] >= 3
        print(f"✓ User preferences: {prefs['total_actions']} actions, cuisines={prefs['preferred_cuisines']}")


class TestAdminRouter:
    """Test admin.py router endpoints"""
    
    admin_token = None
    
    def test_admin_login_success(self):
        """Test POST /api/admin/login - Successful admin login"""
        response = requests.post(f"{BASE_URL}/api/admin/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] == True
        assert "token" in data
        assert len(data["token"]) > 0
        
        TestAdminRouter.admin_token = data["token"]
        print(f"✓ Admin login successful, token received")
    
    def test_admin_login_invalid_credentials(self):
        """Test POST /api/admin/login - Invalid credentials"""
        response = requests.post(f"{BASE_URL}/api/admin/login", json={
            "email": "wrong@example.com",
            "password": "wrongpassword"
        })
        assert response.status_code == 401
        print("✓ Admin login rejected for invalid credentials")
    
    def test_admin_verify_token(self):
        """Test GET /api/admin/verify - Verify admin token"""
        if not TestAdminRouter.admin_token:
            pytest.skip("No admin token available")
        
        response = requests.get(f"{BASE_URL}/api/admin/verify", params={
            "token": TestAdminRouter.admin_token
        })
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] == True
        assert data["email"] == ADMIN_EMAIL
        print(f"✓ Admin token verified for {data['email']}")
    
    def test_admin_analytics(self):
        """Test GET /api/admin/analytics - Get user analytics"""
        if not TestAdminRouter.admin_token:
            pytest.skip("No admin token available")
        
        response = requests.get(f"{BASE_URL}/api/admin/analytics", params={
            "token": TestAdminRouter.admin_token
        })
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] == True
        assert "summary" in data
        assert "users" in data
        
        summary = data["summary"]
        assert "total_users" in summary
        assert "active" in summary
        assert "dormant" in summary
        assert "inactive" in summary
        
        print(f"✓ Admin analytics: {summary['total_users']} users, {summary['active']} active")
    
    def test_admin_list_dishes(self):
        """Test GET /api/admin/dishes - List all dishes"""
        if not TestAdminRouter.admin_token:
            pytest.skip("No admin token available")
        
        response = requests.get(f"{BASE_URL}/api/admin/dishes", params={
            "token": TestAdminRouter.admin_token
        })
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] == True
        assert "count" in data
        assert "dishes" in data
        assert data["count"] >= 50
        
        print(f"✓ Admin dishes list: {data['count']} dishes")
    
    def test_admin_analytics_invalid_token(self):
        """Test GET /api/admin/analytics - Invalid token"""
        response = requests.get(f"{BASE_URL}/api/admin/analytics", params={
            "token": "invalid-token-xyz"
        })
        assert response.status_code == 401
        print("✓ Admin analytics rejected for invalid token")


class TestMLRouter:
    """Test ml.py router endpoints"""
    
    def test_ml_status(self):
        """Test GET /api/ml/status - Get ML system status"""
        response = requests.get(f"{BASE_URL}/api/ml/status")
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "ml_enabled" in data
        assert "ml_ready" in data
        assert "current_engine" in data
        assert "stats" in data
        assert "thresholds" in data
        assert "progress" in data
        
        # Verify stats
        stats = data["stats"]
        assert "total_users" in stats
        assert "total_actions" in stats
        
        print(f"✓ ML status: engine={data['current_engine']}, users={stats['total_users']}, actions={stats['total_actions']}")
    
    def test_ml_user_taste_profile(self):
        """Test GET /api/ml/user/{user_email}/profile - Get user taste profile"""
        response = requests.get(f"{BASE_URL}/api/ml/user/{TEST_USER_EMAIL}/profile")
        assert response.status_code == 200
        data = response.json()
        
        assert "user_email" in data
        assert "has_profile" in data
        
        if data["has_profile"]:
            assert "profile" in data
            assert "total_actions" in data
            profile = data["profile"]
            assert "cuisine_preferences" in profile
            assert "base_preferences" in profile
        
        print(f"✓ User taste profile: has_profile={data['has_profile']}")
    
    def test_ml_meal_popularity(self):
        """Test GET /api/ml/meals/popularity - Get meal popularity stats"""
        response = requests.get(f"{BASE_URL}/api/ml/meals/popularity")
        assert response.status_code == 200
        data = response.json()
        
        assert "total_meals_with_data" in data
        assert "top_meals" in data
        assert "bottom_meals" in data
        
        print(f"✓ Meal popularity: {data['total_meals_with_data']} meals with data")
    
    def test_ml_ab_stats(self):
        """Test GET /api/ml/ab/stats - Get A/B test statistics"""
        response = requests.get(f"{BASE_URL}/api/ml/ab/stats")
        assert response.status_code == 200
        data = response.json()
        
        assert "rules_engine" in data
        assert "ml_engine" in data
        assert "winner" in data
        assert "recommendation" in data
        
        print(f"✓ A/B stats: winner={data['winner']}, recommendation={data['recommendation']}")
    
    def test_ml_export_training_data(self):
        """Test GET /api/ml/export/training-data - Export training data"""
        response = requests.get(f"{BASE_URL}/api/ml/export/training-data", params={"limit": 100})
        assert response.status_code == 200
        data = response.json()
        
        assert "total_interactions" in data
        assert "unique_users" in data
        assert "unique_meals" in data
        assert "interactions" in data
        assert "format" in data
        
        print(f"✓ Training data export: {data['total_interactions']} interactions, {data['unique_users']} users")


class TestMembersRouter:
    """Test members.py router endpoints"""
    
    def test_get_member_by_email(self):
        """Test GET /api/member/by-email/{email} - Get member data"""
        response = requests.get(f"{BASE_URL}/api/member/by-email/{TEST_USER_EMAIL}")
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] == True
        assert "member" in data
        
        member = data["member"]
        assert "id" in member
        assert "user_id" in member
        assert "name" in member
        
        print(f"✓ Member data: id={member['id']}, name={member['name']}")
    
    def test_save_member_profile(self):
        """Test POST /api/member/{member_id}/profile - Save profile preferences"""
        if not hasattr(pytest, 'test_member_id'):
            pytest.skip("No member_id available")
        
        response = requests.post(
            f"{BASE_URL}/api/member/{pytest.test_member_id}/profile",
            json={
                "dietary_type": "VEGETARIAN",
                "food_relationship": "balanced",
                "preferred_cuisines": ["indian", "south_indian"]
            }
        )
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] == True
        assert data["message"] == "Profile saved"
        print(f"✓ Member profile saved")
    
    def test_get_member_dislikes_empty(self):
        """Test GET /api/member/{member_id}/dislikes - Get dislikes (initially empty)"""
        if not hasattr(pytest, 'test_member_id'):
            pytest.skip("No member_id available")
        
        response = requests.get(f"{BASE_URL}/api/member/{pytest.test_member_id}/dislikes")
        assert response.status_code == 200
        data = response.json()
        
        assert data["success"] == True
        assert "dislikes" in data
        assert "max_allowed" in data
        assert data["max_allowed"] == 5
        
        print(f"✓ Member dislikes: {data['count']} dislikes")
    
    def test_get_member_nonexistent(self):
        """Test GET /api/member/by-email/{email} - 404 for nonexistent user"""
        response = requests.get(f"{BASE_URL}/api/member/by-email/nonexistent@example.com")
        assert response.status_code == 404
        print("✓ 404 returned for nonexistent member")


class TestLegacyEndpoints:
    """Test legacy endpoints for backward compatibility"""
    
    def test_recommend_endpoint(self):
        """Test POST /api/recommend - Legacy recommendation"""
        response = requests.post(f"{BASE_URL}/api/recommend", json={
            "meal_type": "lunch",
            "day_of_week": "monday",
            "user_email": TEST_USER_EMAIL
        })
        assert response.status_code == 200
        data = response.json()
        
        assert "meal" in data
        assert "reason" in data
        assert data["meal"]["meal_id"] is not None
        
        print(f"✓ Legacy recommend: {data['meal']['meal_name']} - {data['reason']}")
    
    def test_today_suggestions(self):
        """Test GET /api/today - Today's suggestions"""
        response = requests.get(f"{BASE_URL}/api/today")
        assert response.status_code == 200
        data = response.json()
        
        assert "breakfast" in data
        assert "lunch" in data
        assert "dinner" in data
        assert "day_of_week" in data
        
        print(f"✓ Today suggestions: {data['day_of_week']} - B:{data['breakfast']['meal_name'] if data['breakfast'] else 'None'}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
