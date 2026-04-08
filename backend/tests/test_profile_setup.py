"""
Profile Setup Feature Tests
============================
Tests for the new Profile Setup onboarding flow:
1. POST /api/auth/login - returns member_id and preferences_completed fields
2. POST /api/auth/login - auto-creates member record for new users
3. POST /api/auth/login - returns preferences_completed=true for users who already saved profile
4. POST /api/member/{member_id}/profile - saves dietary_type, food_relationship, preferred_cuisines
"""

import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestAuthLoginWithMemberFields:
    """Test that login endpoint returns member_id and preferences_completed"""
    
    def test_login_returns_member_id_field(self):
        """Test that login response includes member_id field"""
        unique_email = f"test_member_{uuid.uuid4().hex[:8]}@example.com"
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": unique_email,
            "name": "Test User"
        })
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify member_id field exists
        assert "member_id" in data, f"Response missing 'member_id' field: {data}"
        assert isinstance(data["member_id"], str), f"member_id should be string, got {type(data['member_id'])}"
        assert len(data["member_id"]) > 0, "member_id should not be empty"
        print(f"SUCCESS: Login returns member_id: {data['member_id']}")
    
    def test_login_returns_preferences_completed_field(self):
        """Test that login response includes preferences_completed field"""
        unique_email = f"test_prefs_{uuid.uuid4().hex[:8]}@example.com"
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": unique_email,
            "name": "Test User"
        })
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify preferences_completed field exists
        assert "preferences_completed" in data, f"Response missing 'preferences_completed' field: {data}"
        assert isinstance(data["preferences_completed"], bool), f"preferences_completed should be bool, got {type(data['preferences_completed'])}"
        print(f"SUCCESS: Login returns preferences_completed: {data['preferences_completed']}")
    
    def test_new_user_has_preferences_completed_false(self):
        """Test that new users have preferences_completed=false"""
        unique_email = f"test_new_{uuid.uuid4().hex[:8]}@example.com"
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": unique_email,
            "name": "New User"
        })
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["is_new"] == True, f"Expected is_new=True for new user, got {data['is_new']}"
        assert data["preferences_completed"] == False, f"Expected preferences_completed=False for new user, got {data['preferences_completed']}"
        print(f"SUCCESS: New user has preferences_completed=False")
    
    def test_login_auto_creates_member_record(self):
        """Test that login auto-creates a member record for new users"""
        unique_email = f"test_auto_{uuid.uuid4().hex[:8]}@example.com"
        
        # Login (should create user AND member)
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": unique_email,
            "name": "Auto Member User"
        })
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify member_id is returned (proves member was created)
        assert "member_id" in data
        assert len(data["member_id"]) > 0, "member_id should not be empty - member record should be auto-created"
        
        # Verify by fetching member data
        member_response = requests.get(f"{BASE_URL}/api/member/by-email/{unique_email}")
        assert member_response.status_code == 200, f"Member should exist after login: {member_response.text}"
        member_data = member_response.json()
        assert member_data["success"] == True
        assert member_data["member"]["id"] == data["member_id"]
        print(f"SUCCESS: Login auto-created member record with id: {data['member_id']}")


class TestMemberProfileSave:
    """Test POST /api/member/{member_id}/profile endpoint"""
    
    @pytest.fixture
    def new_member(self):
        """Create a new user and return member_id"""
        unique_email = f"test_profile_{uuid.uuid4().hex[:8]}@example.com"
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": unique_email,
            "name": "Profile Test User"
        })
        assert response.status_code == 200
        data = response.json()
        return {
            "member_id": data["member_id"],
            "email": unique_email,
            "user_id": data["id"]
        }
    
    def test_save_dietary_type_vegetarian(self, new_member):
        """Test saving dietary_type=VEGETARIAN"""
        response = requests.post(f"{BASE_URL}/api/member/{new_member['member_id']}/profile", json={
            "dietary_type": "VEGETARIAN",
            "food_relationship": "balanced",
            "preferred_cuisines": []
        })
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        assert data["success"] == True
        print(f"SUCCESS: Saved dietary_type=VEGETARIAN")
    
    def test_save_dietary_type_eggetarian(self, new_member):
        """Test saving dietary_type=EGGETARIAN"""
        response = requests.post(f"{BASE_URL}/api/member/{new_member['member_id']}/profile", json={
            "dietary_type": "EGGETARIAN",
            "food_relationship": "balanced",
            "preferred_cuisines": []
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        print(f"SUCCESS: Saved dietary_type=EGGETARIAN")
    
    def test_save_dietary_type_non_veg(self, new_member):
        """Test saving dietary_type=NON_VEG"""
        response = requests.post(f"{BASE_URL}/api/member/{new_member['member_id']}/profile", json={
            "dietary_type": "NON_VEG",
            "food_relationship": "balanced",
            "preferred_cuisines": []
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        print(f"SUCCESS: Saved dietary_type=NON_VEG")
    
    def test_save_food_relationship_options(self, new_member):
        """Test all 4 food_relationship options"""
        valid_options = ["keeping_it_light", "balanced", "watching_sugar", "food_is_joy"]
        
        for option in valid_options:
            response = requests.post(f"{BASE_URL}/api/member/{new_member['member_id']}/profile", json={
                "dietary_type": "VEGETARIAN",
                "food_relationship": option,
                "preferred_cuisines": []
            })
            
            assert response.status_code == 200, f"Failed for food_relationship={option}: {response.text}"
            data = response.json()
            assert data["success"] == True
            print(f"SUCCESS: Saved food_relationship={option}")
    
    def test_save_preferred_cuisines(self, new_member):
        """Test saving preferred_cuisines array"""
        cuisines = ["north_indian", "south_indian", "continental", "chinese_indo", "street_food", "gujarati"]
        
        response = requests.post(f"{BASE_URL}/api/member/{new_member['member_id']}/profile", json={
            "dietary_type": "VEGETARIAN",
            "food_relationship": "balanced",
            "preferred_cuisines": cuisines
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        
        # Verify cuisines were saved by fetching member
        member_response = requests.get(f"{BASE_URL}/api/member/by-email/{new_member['email']}")
        assert member_response.status_code == 200
        member_data = member_response.json()
        assert member_data["member"]["preferred_cuisines"] == cuisines
        print(f"SUCCESS: Saved preferred_cuisines: {cuisines}")
    
    def test_save_profile_sets_preferences_completed_true(self, new_member):
        """Test that saving profile sets preferences_completed=true"""
        # Save profile
        response = requests.post(f"{BASE_URL}/api/member/{new_member['member_id']}/profile", json={
            "dietary_type": "VEGETARIAN",
            "food_relationship": "balanced",
            "preferred_cuisines": ["north_indian"]
        })
        
        assert response.status_code == 200
        
        # Verify preferences_completed is now true
        member_response = requests.get(f"{BASE_URL}/api/member/by-email/{new_member['email']}")
        assert member_response.status_code == 200
        member_data = member_response.json()
        assert member_data["member"]["preferences_completed"] == True, f"Expected preferences_completed=True after save, got {member_data['member']['preferences_completed']}"
        print(f"SUCCESS: preferences_completed set to True after profile save")
    
    def test_returning_user_with_completed_profile(self, new_member):
        """Test that returning user who completed profile gets preferences_completed=true on login"""
        # First, save profile
        requests.post(f"{BASE_URL}/api/member/{new_member['member_id']}/profile", json={
            "dietary_type": "VEGETARIAN",
            "food_relationship": "balanced",
            "preferred_cuisines": ["north_indian"]
        })
        
        # Now login again (simulating returning user)
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": new_member['email'],
            "name": "Profile Test User"
        })
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["is_new"] == False, f"Expected is_new=False for returning user, got {data['is_new']}"
        assert data["preferences_completed"] == True, f"Expected preferences_completed=True for user who completed profile, got {data['preferences_completed']}"
        print(f"SUCCESS: Returning user with completed profile gets preferences_completed=True")
    
    def test_profile_save_with_invalid_member_id(self):
        """Test that saving profile with invalid member_id returns 404"""
        response = requests.post(f"{BASE_URL}/api/member/invalid-member-id-12345/profile", json={
            "dietary_type": "VEGETARIAN",
            "food_relationship": "balanced",
            "preferred_cuisines": []
        })
        
        assert response.status_code == 404, f"Expected 404 for invalid member_id, got {response.status_code}"
        print(f"SUCCESS: Invalid member_id returns 404")
    
    def test_profile_save_with_empty_cuisines_allowed(self, new_member):
        """Test that saving profile with empty cuisines array is allowed (Step 3 can be skipped)"""
        response = requests.post(f"{BASE_URL}/api/member/{new_member['member_id']}/profile", json={
            "dietary_type": "VEGETARIAN",
            "food_relationship": "balanced",
            "preferred_cuisines": []
        })
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        print(f"SUCCESS: Empty cuisines array is allowed (Step 3 skip)")


class TestLoginResponseStructure:
    """Test the complete structure of login response"""
    
    def test_login_response_has_all_required_fields(self):
        """Test that login response has all required fields"""
        unique_email = f"test_struct_{uuid.uuid4().hex[:8]}@example.com"
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": unique_email,
            "name": "Structure Test User"
        })
        
        assert response.status_code == 200
        data = response.json()
        
        required_fields = ["id", "email", "name", "is_new", "member_id", "preferences_completed"]
        for field in required_fields:
            assert field in data, f"Response missing required field: {field}"
        
        # Verify types
        assert isinstance(data["id"], str)
        assert isinstance(data["email"], str)
        assert isinstance(data["name"], str)
        assert isinstance(data["is_new"], bool)
        assert isinstance(data["member_id"], str)
        assert isinstance(data["preferences_completed"], bool)
        
        print(f"SUCCESS: Login response has all required fields with correct types")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
