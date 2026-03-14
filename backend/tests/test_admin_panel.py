"""
Admin Panel API Tests
Tests for admin login, token verification, and dish creation endpoints
"""
import pytest
import requests
import os
import io

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://content-kitchen-1.preview.emergentagent.com').rstrip('/')

# Admin credentials
ADMIN_EMAIL = "pallav.modi@gmail.com"
ADMIN_PASSWORD = "Khuma83@"
WRONG_EMAIL = "wrong@example.com"
WRONG_PASSWORD = "wrongpassword"


class TestAdminLogin:
    """Admin login endpoint tests"""
    
    def test_admin_login_with_correct_credentials(self):
        """Test 7: POST /api/admin/login with correct credentials returns success and token"""
        response = requests.post(
            f"{BASE_URL}/api/admin/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        
        print(f"Login response status: {response.status_code}")
        print(f"Login response: {response.json()}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data.get("success") == True, "Expected success=True"
        assert "token" in data, "Expected token in response"
        assert isinstance(data["token"], str), "Token should be a string"
        assert len(data["token"]) > 0, "Token should not be empty"
        
        print("✅ Admin login with correct credentials PASSED")
        
        # Return token for use in other tests
        return data["token"]
    
    def test_admin_login_with_wrong_email(self):
        """Test 8a: POST /api/admin/login with wrong email returns 401"""
        response = requests.post(
            f"{BASE_URL}/api/admin/login",
            json={"email": WRONG_EMAIL, "password": ADMIN_PASSWORD}
        )
        
        print(f"Wrong email response status: {response.status_code}")
        
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✅ Admin login with wrong email returns 401 PASSED")
    
    def test_admin_login_with_wrong_password(self):
        """Test 8b: POST /api/admin/login with wrong password returns 401"""
        response = requests.post(
            f"{BASE_URL}/api/admin/login",
            json={"email": ADMIN_EMAIL, "password": WRONG_PASSWORD}
        )
        
        print(f"Wrong password response status: {response.status_code}")
        
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✅ Admin login with wrong password returns 401 PASSED")


class TestAdminVerify:
    """Admin token verification tests"""
    
    @pytest.fixture
    def admin_token(self):
        """Get a valid admin token"""
        response = requests.post(
            f"{BASE_URL}/api/admin/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert response.status_code == 200, "Failed to get admin token"
        return response.json()["token"]
    
    def test_admin_verify_with_valid_token(self, admin_token):
        """Test 10: GET /api/admin/verify with valid token returns success"""
        response = requests.get(
            f"{BASE_URL}/api/admin/verify",
            params={"token": admin_token}
        )
        
        print(f"Verify response status: {response.status_code}")
        print(f"Verify response: {response.json()}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data.get("success") == True, "Expected success=True"
        assert data.get("email") == ADMIN_EMAIL, f"Expected email={ADMIN_EMAIL}"
        
        print("✅ Admin verify with valid token PASSED")
    
    def test_admin_verify_with_invalid_token(self):
        """Test: GET /api/admin/verify with invalid token returns 401"""
        response = requests.get(
            f"{BASE_URL}/api/admin/verify",
            params={"token": "invalid-token-12345"}
        )
        
        print(f"Invalid token verify response status: {response.status_code}")
        
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✅ Admin verify with invalid token returns 401 PASSED")


class TestAdminDishCreation:
    """Admin dish creation endpoint tests"""
    
    @pytest.fixture
    def admin_token(self):
        """Get a valid admin token"""
        response = requests.post(
            f"{BASE_URL}/api/admin/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert response.status_code == 200, "Failed to get admin token"
        return response.json()["token"]
    
    def test_admin_create_dish_with_valid_data(self, admin_token):
        """Test 9: POST /api/admin/dishes with valid token and form data creates dish"""
        import uuid
        unique_id = str(uuid.uuid4())[:8]
        
        # Create a simple test image (1x1 red pixel PNG)
        # PNG header for 1x1 red pixel
        test_image_data = bytes([
            0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A,  # PNG signature
            0x00, 0x00, 0x00, 0x0D, 0x49, 0x48, 0x44, 0x52,  # IHDR chunk
            0x00, 0x00, 0x00, 0x01, 0x00, 0x00, 0x00, 0x01,  # 1x1
            0x08, 0x02, 0x00, 0x00, 0x00, 0x90, 0x77, 0x53,  # RGB
            0xDE, 0x00, 0x00, 0x00, 0x0C, 0x49, 0x44, 0x41,  # IDAT chunk
            0x54, 0x08, 0xD7, 0x63, 0xF8, 0xCF, 0xC0, 0x00,  # Red pixel
            0x00, 0x00, 0x03, 0x00, 0x01, 0x00, 0x18, 0xDD,
            0x8D, 0xB4, 0x00, 0x00, 0x00, 0x00, 0x49, 0x45,  # IEND chunk
            0x4E, 0x44, 0xAE, 0x42, 0x60, 0x82
        ])
        
        # Prepare form data
        files = {
            'image': ('test_image.png', io.BytesIO(test_image_data), 'image/png')
        }
        
        form_data = {
            'meal_name': f'Test Dish {unique_id}',
            'components': 'Test components + ingredients',
            'primary_meal_type': 'Lunch',
            'secondary_meal_type': 'Dinner',
            'cuisine': 'Indian',
            'base': 'Rice',
            'complexity': 'Easy',
            'prep_time_min': '25',
            'jain_safe': 'true',
            'notes': 'This is a test dish created by automated tests',
            'token': admin_token
        }
        
        response = requests.post(
            f"{BASE_URL}/api/admin/dishes",
            data=form_data,
            files=files
        )
        
        print(f"Create dish response status: {response.status_code}")
        print(f"Create dish response: {response.text[:500]}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("success") == True, "Expected success=True"
        assert "dish" in data, "Expected dish in response"
        
        dish = data["dish"]
        assert dish["meal_name"] == f'Test Dish {unique_id}', "Meal name mismatch"
        assert dish["components"] == 'Test components + ingredients', "Components mismatch"
        assert dish["primary_meal_type"] == 'Lunch', "Primary meal type mismatch"
        assert dish["cuisine"] == 'Indian', "Cuisine mismatch"
        
        print(f"✅ Admin create dish PASSED - Created: {dish['meal_name']}")
    
    def test_admin_create_dish_without_token(self):
        """Test: POST /api/admin/dishes without token returns 401/422"""
        test_image_data = b"fake image data"
        
        files = {
            'image': ('test.jpg', io.BytesIO(test_image_data), 'image/jpeg')
        }
        
        form_data = {
            'meal_name': 'Unauthorized Dish',
            'components': 'Test',
            'primary_meal_type': 'Lunch',
            # No token provided
        }
        
        response = requests.post(
            f"{BASE_URL}/api/admin/dishes",
            data=form_data,
            files=files
        )
        
        print(f"No token response status: {response.status_code}")
        
        # Should fail due to missing required token field (422) or unauthorized (401)
        assert response.status_code in [401, 422], f"Expected 401 or 422, got {response.status_code}"
        print("✅ Admin create dish without token fails as expected PASSED")
    
    def test_admin_create_dish_with_invalid_token(self):
        """Test: POST /api/admin/dishes with invalid token returns 401"""
        test_image_data = b"fake image data"
        
        files = {
            'image': ('test.jpg', io.BytesIO(test_image_data), 'image/jpeg')
        }
        
        form_data = {
            'meal_name': 'Unauthorized Dish',
            'components': 'Test',
            'primary_meal_type': 'Lunch',
            'token': 'invalid-token-12345'
        }
        
        response = requests.post(
            f"{BASE_URL}/api/admin/dishes",
            data=form_data,
            files=files
        )
        
        print(f"Invalid token response status: {response.status_code}")
        
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✅ Admin create dish with invalid token returns 401 PASSED")


class TestAdminListDishes:
    """Admin list dishes endpoint tests"""
    
    @pytest.fixture
    def admin_token(self):
        """Get a valid admin token"""
        response = requests.post(
            f"{BASE_URL}/api/admin/login",
            json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
        )
        assert response.status_code == 200, "Failed to get admin token"
        return response.json()["token"]
    
    def test_admin_list_dishes_with_valid_token(self, admin_token):
        """Test: GET /api/admin/dishes with valid token returns list"""
        response = requests.get(
            f"{BASE_URL}/api/admin/dishes",
            params={"token": admin_token}
        )
        
        print(f"List dishes response status: {response.status_code}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data.get("success") == True, "Expected success=True"
        assert "dishes" in data, "Expected dishes in response"
        assert "count" in data, "Expected count in response"
        assert isinstance(data["dishes"], list), "Dishes should be a list"
        
        print(f"✅ Admin list dishes PASSED - Found {data['count']} dishes")
    
    def test_admin_list_dishes_with_invalid_token(self):
        """Test: GET /api/admin/dishes with invalid token returns 401"""
        response = requests.get(
            f"{BASE_URL}/api/admin/dishes",
            params={"token": "invalid-token-12345"}
        )
        
        print(f"Invalid token list response status: {response.status_code}")
        
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("✅ Admin list dishes with invalid token returns 401 PASSED")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
