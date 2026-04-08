"""
Profile Page Backend API Tests
Tests for GET /api/member/by-email/{email} endpoint
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestMemberByEmailEndpoint:
    """Tests for GET /api/member/by-email/{email} endpoint"""
    
    def test_get_member_by_email_existing_user(self):
        """Test fetching member data for existing user with preferences"""
        response = requests.get(f"{BASE_URL}/api/member/by-email/testprofile@example.com")
        
        # Status code assertion
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        # Data assertions
        data = response.json()
        assert data.get("success") == True, "Response should have success=true"
        assert "member" in data, "Response should contain 'member' field"
        
        member = data["member"]
        assert member.get("id") == "eb388203-f351-4373-8ece-3b4514156ea2", "Member ID should match"
        assert member.get("preferences_completed") == True, "preferences_completed should be True"
        assert "dietary_type" in member, "Member should have dietary_type"
        assert "food_relationship" in member, "Member should have food_relationship"
        assert "preferred_cuisines" in member, "Member should have preferred_cuisines"
        assert isinstance(member.get("preferred_cuisines"), list), "preferred_cuisines should be a list"
        
        print(f"SUCCESS: Member data retrieved - dietary_type={member.get('dietary_type')}, food_relationship={member.get('food_relationship')}")
    
    def test_get_member_by_email_nonexistent_user(self):
        """Test fetching member data for non-existent user returns 404"""
        response = requests.get(f"{BASE_URL}/api/member/by-email/nonexistent_user_12345@example.com")
        
        # Status code assertion
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        
        print("SUCCESS: Non-existent user returns 404")
    
    def test_get_member_by_email_url_encoded(self):
        """Test that URL-encoded email works correctly"""
        # Email with special characters that need encoding
        response = requests.get(f"{BASE_URL}/api/member/by-email/testprofile%40example.com")
        
        # Status code assertion
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data.get("success") == True
        
        print("SUCCESS: URL-encoded email works correctly")
    
    def test_member_response_structure(self):
        """Test that member response has all required fields"""
        response = requests.get(f"{BASE_URL}/api/member/by-email/testprofile@example.com")
        
        assert response.status_code == 200
        data = response.json()
        member = data["member"]
        
        # Required fields
        required_fields = [
            "id", "user_id", "name", "age_group", "dietary_type",
            "health_tags", "preferences_completed", "food_relationship",
            "preferred_cuisines", "created_at", "updated_at"
        ]
        
        for field in required_fields:
            assert field in member, f"Member should have '{field}' field"
        
        print(f"SUCCESS: All required fields present: {required_fields}")


class TestProfileSaveEndpoint:
    """Tests for POST /api/member/{member_id}/profile endpoint"""
    
    def test_save_profile_updates_preferences(self):
        """Test that saving profile updates member preferences"""
        member_id = "eb388203-f351-4373-8ece-3b4514156ea2"
        
        # Save new preferences
        payload = {
            "dietary_type": "VEGETARIAN",
            "food_relationship": "keeping_it_light",
            "preferred_cuisines": ["south_indian", "continental"]
        }
        
        response = requests.post(f"{BASE_URL}/api/member/{member_id}/profile", json=payload)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        assert data.get("success") == True
        
        # Verify by fetching member
        verify_response = requests.get(f"{BASE_URL}/api/member/by-email/testprofile@example.com")
        assert verify_response.status_code == 200
        
        member = verify_response.json()["member"]
        assert member["dietary_type"] == "VEGETARIAN"
        assert member["food_relationship"] == "keeping_it_light"
        assert "south_indian" in member["preferred_cuisines"]
        assert "continental" in member["preferred_cuisines"]
        
        print("SUCCESS: Profile preferences updated and verified")
        
        # Restore original preferences
        restore_payload = {
            "dietary_type": "NON_VEG",
            "food_relationship": "balanced",
            "preferred_cuisines": ["north_indian", "gujarati", "italian"]
        }
        requests.post(f"{BASE_URL}/api/member/{member_id}/profile", json=restore_payload)
        print("INFO: Original preferences restored")
    
    def test_save_profile_invalid_member_id(self):
        """Test that saving profile with invalid member_id returns 404"""
        response = requests.post(
            f"{BASE_URL}/api/member/invalid-member-id-12345/profile",
            json={"dietary_type": "VEGETARIAN"}
        )
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        
        print("SUCCESS: Invalid member_id returns 404")
    
    def test_save_profile_validates_dietary_type(self):
        """Test that only valid dietary_type values are accepted"""
        member_id = "eb388203-f351-4373-8ece-3b4514156ea2"
        
        # Get current value
        current = requests.get(f"{BASE_URL}/api/member/by-email/testprofile@example.com").json()["member"]
        original_dietary = current["dietary_type"]
        
        # Try invalid dietary_type
        response = requests.post(
            f"{BASE_URL}/api/member/{member_id}/profile",
            json={"dietary_type": "INVALID_TYPE"}
        )
        
        # Should succeed but not update invalid value
        assert response.status_code == 200
        
        # Verify dietary_type unchanged
        verify = requests.get(f"{BASE_URL}/api/member/by-email/testprofile@example.com").json()["member"]
        assert verify["dietary_type"] == original_dietary, "Invalid dietary_type should not be saved"
        
        print("SUCCESS: Invalid dietary_type is rejected")


class TestAuthLoginMemberFields:
    """Tests for member fields in login response"""
    
    def test_login_returns_member_id(self):
        """Test that login response includes member_id"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "testprofile@example.com",
            "name": "Test User"
        })
        
        assert response.status_code == 200
        data = response.json()
        
        assert "member_id" in data, "Login response should include member_id"
        assert data["member_id"] == "eb388203-f351-4373-8ece-3b4514156ea2"
        
        print(f"SUCCESS: Login returns member_id={data['member_id']}")
    
    def test_login_returns_preferences_completed(self):
        """Test that login response includes preferences_completed"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "testprofile@example.com",
            "name": "Test User"
        })
        
        assert response.status_code == 200
        data = response.json()
        
        assert "preferences_completed" in data, "Login response should include preferences_completed"
        assert data["preferences_completed"] == True
        
        print(f"SUCCESS: Login returns preferences_completed={data['preferences_completed']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
