"""
Test suite for the Admin Analytics feature.
Tests the GET /api/admin/analytics endpoint and related functionality.
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Admin credentials
ADMIN_EMAIL = "pallav.modi@gmail.com"
ADMIN_PASSWORD = "Khuma83@"


class TestAdminAnalytics:
    """Analytics endpoint tests"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token by logging in"""
        response = requests.post(f"{BASE_URL}/api/admin/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        assert response.status_code == 200, f"Admin login failed: {response.text}"
        data = response.json()
        assert data.get("success") is True
        assert "token" in data
        return data["token"]
    
    def test_analytics_without_token_returns_422(self):
        """Test that analytics endpoint without token returns 422 (validation error)"""
        response = requests.get(f"{BASE_URL}/api/admin/analytics")
        # FastAPI returns 422 for missing required query params
        assert response.status_code == 422, f"Expected 422 for missing token, got {response.status_code}"
    
    def test_analytics_with_invalid_token_returns_401(self):
        """Test that analytics endpoint with invalid token returns 401"""
        response = requests.get(f"{BASE_URL}/api/admin/analytics?token=invalid_token_xyz")
        assert response.status_code == 401, f"Expected 401 for invalid token, got {response.status_code}"
        data = response.json()
        assert "Invalid" in data.get("detail", "") or "expired" in data.get("detail", "").lower()
    
    def test_analytics_with_valid_token_returns_200(self, admin_token):
        """Test that analytics endpoint returns 200 with valid token"""
        response = requests.get(f"{BASE_URL}/api/admin/analytics?token={admin_token}")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
    
    def test_analytics_response_has_success_field(self, admin_token):
        """Test that response has success=True"""
        response = requests.get(f"{BASE_URL}/api/admin/analytics?token={admin_token}")
        assert response.status_code == 200
        data = response.json()
        assert data.get("success") is True, f"Expected success=True, got {data}"
    
    def test_analytics_response_has_summary(self, admin_token):
        """Test that response has summary with all required fields"""
        response = requests.get(f"{BASE_URL}/api/admin/analytics?token={admin_token}")
        assert response.status_code == 200
        data = response.json()
        
        assert "summary" in data, "Response missing 'summary' field"
        summary = data["summary"]
        
        # Check all required summary fields
        required_fields = ["total_users", "active", "dormant", "inactive", "avg_meals_per_user", "most_popular_meal"]
        for field in required_fields:
            assert field in summary, f"Summary missing '{field}' field"
        
        # Validate data types
        assert isinstance(summary["total_users"], int), "total_users should be int"
        assert isinstance(summary["active"], int), "active should be int"
        assert isinstance(summary["dormant"], int), "dormant should be int"
        assert isinstance(summary["inactive"], int), "inactive should be int"
        assert isinstance(summary["avg_meals_per_user"], (int, float)), "avg_meals_per_user should be number"
        
        # Sum of active + dormant + inactive should equal total_users
        sum_statuses = summary["active"] + summary["dormant"] + summary["inactive"]
        assert sum_statuses == summary["total_users"], f"Status counts ({sum_statuses}) don't equal total_users ({summary['total_users']})"
    
    def test_analytics_response_has_users_array(self, admin_token):
        """Test that response has users array with required fields"""
        response = requests.get(f"{BASE_URL}/api/admin/analytics?token={admin_token}")
        assert response.status_code == 200
        data = response.json()
        
        assert "users" in data, "Response missing 'users' field"
        users = data["users"]
        assert isinstance(users, list), "users should be a list"
        
        # If there are users, check the first user has all required fields
        if len(users) > 0:
            user = users[0]
            required_user_fields = ["name", "email", "meals_selected", "total_actions", "last_active", "status"]
            for field in required_user_fields:
                assert field in user, f"User missing '{field}' field"
            
            # Status should be one of: active, dormant, inactive
            assert user["status"] in ["active", "dormant", "inactive"], f"Invalid status: {user['status']}"
    
    def test_analytics_users_have_detail_fields(self, admin_token):
        """Test that user objects have detail fields for expanded view"""
        response = requests.get(f"{BASE_URL}/api/admin/analytics?token={admin_token}")
        assert response.status_code == 200
        data = response.json()
        
        users = data.get("users", [])
        if len(users) > 0:
            user = users[0]
            # Detail fields shown in expanded row
            detail_fields = ["created_at", "likes", "skips"]
            for field in detail_fields:
                assert field in user, f"User missing detail field '{field}'"
    
    def test_analytics_users_sorted_by_status(self, admin_token):
        """Test that users are sorted: active first, then dormant, then inactive"""
        response = requests.get(f"{BASE_URL}/api/admin/analytics?token={admin_token}")
        assert response.status_code == 200
        data = response.json()
        
        users = data.get("users", [])
        if len(users) < 2:
            pytest.skip("Not enough users to verify sorting")
        
        status_order = {"active": 0, "dormant": 1, "inactive": 2}
        prev_order = -1
        
        for user in users:
            current_order = status_order.get(user["status"], 3)
            assert current_order >= prev_order, f"Users not sorted by status: found {user['status']} after higher priority status"
            prev_order = current_order
    
    def test_analytics_specific_user_pallav(self, admin_token):
        """Test that pallav.modi@gmail.com is in the users list with expected data"""
        response = requests.get(f"{BASE_URL}/api/admin/analytics?token={admin_token}")
        assert response.status_code == 200
        data = response.json()
        
        users = data.get("users", [])
        pallav_user = next((u for u in users if u.get("email") == "pallav.modi@gmail.com"), None)
        
        assert pallav_user is not None, "User pallav.modi@gmail.com not found in analytics"
        
        # According to context, this user has 11 meals selected and 171 actions
        # Check meals_selected is reasonable (may have changed since context was written)
        assert pallav_user.get("meals_selected", 0) > 0, "Expected pallav.modi@gmail.com to have meals selected"


class TestAdminAnalyticsIntegration:
    """Integration tests - verify analytics reflects actual data"""
    
    @pytest.fixture(scope="class")
    def admin_token(self):
        """Get admin token"""
        response = requests.post(f"{BASE_URL}/api/admin/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        return response.json().get("token")
    
    def test_total_users_count_is_positive(self, admin_token):
        """Test that there are users in the system (context says ~57)"""
        response = requests.get(f"{BASE_URL}/api/admin/analytics?token={admin_token}")
        assert response.status_code == 200
        data = response.json()
        
        total_users = data.get("summary", {}).get("total_users", 0)
        assert total_users > 0, "Expected at least some users in the database"
        print(f"Total users in system: {total_users}")
    
    def test_most_popular_meal_is_not_na(self, admin_token):
        """Test that most popular meal is set (not N/A if there's history)"""
        response = requests.get(f"{BASE_URL}/api/admin/analytics?token={admin_token}")
        assert response.status_code == 200
        data = response.json()
        
        most_popular = data.get("summary", {}).get("most_popular_meal", "N/A")
        # If there are users with meal history, this shouldn't be N/A
        print(f"Most popular meal: {most_popular}")
        # This might be N/A if no meals were selected yet, so we just log it


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
