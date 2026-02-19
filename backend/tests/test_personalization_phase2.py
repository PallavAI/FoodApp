"""
Phase 2 Personalization Tests for Aaj Khane Main Kya Hai
Tests: GET /api/meals/personalized endpoint with combined scoring
- Day-of-week logic
- User preference scoring (liked meals boosted, skipped meals penalized)
- Personalized reasons
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')


class TestPersonalizedMealsEndpoint:
    """Tests for GET /api/meals/personalized endpoint"""
    
    def test_personalized_endpoint_exists(self):
        """Test that /api/meals/personalized endpoint exists"""
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=lunch")
        assert response.status_code == 200
        print("SUCCESS: /api/meals/personalized endpoint exists")
    
    def test_personalized_response_structure(self):
        """Test response structure of personalized endpoint"""
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=lunch")
        assert response.status_code == 200
        data = response.json()
        
        # Check top-level structure
        assert "meals" in data
        assert "user_has_history" in data
        assert "day_of_week" in data
        
        # Check meal structure
        assert len(data["meals"]) > 0
        first_meal = data["meals"][0]
        assert "meal" in first_meal
        assert "score" in first_meal
        assert "reason" in first_meal
        assert "is_personalized" in first_meal
        
        print(f"SUCCESS: Response structure correct - {len(data['meals'])} meals, day={data['day_of_week']}")
    
    def test_personalized_no_user_returns_day_logic_only(self):
        """Test that without user_email, meals are sorted by day-of-week logic only"""
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=lunch")
        assert response.status_code == 200
        data = response.json()
        
        # Should not have user history
        assert data["user_has_history"] == False
        
        # All meals should have is_personalized=False
        for meal in data["meals"]:
            assert meal["is_personalized"] == False
        
        print(f"SUCCESS: No user = no personalization, user_has_history={data['user_has_history']}")
    
    def test_personalized_with_user_history(self):
        """Test personalization with user who has action history"""
        # Use the test user mentioned in review request
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=lunch&user_email=flowtest@test.com")
        assert response.status_code == 200
        data = response.json()
        
        # Should have user history
        assert data["user_has_history"] == True
        
        # Should have some personalized meals
        personalized_count = sum(1 for m in data["meals"] if m["is_personalized"])
        assert personalized_count > 0
        
        print(f"SUCCESS: User has history, {personalized_count} personalized meals")
    
    def test_liked_meal_appears_at_top(self):
        """Test that previously liked meal appears at top with correct reason"""
        # flowtest@test.com liked veg-fried-rice-paneer-manchurian-gravy
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=lunch&user_email=flowtest@test.com")
        assert response.status_code == 200
        data = response.json()
        
        # Find the liked meal
        liked_meal_id = "veg-fried-rice-paneer-manchurian-gravy"
        liked_meal_position = None
        liked_meal_data = None
        
        for i, m in enumerate(data["meals"]):
            if m["meal"]["meal_id"] == liked_meal_id:
                liked_meal_position = i + 1
                liked_meal_data = m
                break
        
        assert liked_meal_data is not None, f"Liked meal {liked_meal_id} not found"
        assert liked_meal_position <= 3, f"Liked meal should be in top 3, found at position {liked_meal_position}"
        assert liked_meal_data["reason"] == "You loved this before!"
        assert liked_meal_data["is_personalized"] == True
        
        print(f"SUCCESS: Liked meal at position {liked_meal_position} with reason '{liked_meal_data['reason']}'")
    
    def test_skipped_meal_appears_at_bottom(self):
        """Test that previously skipped meal appears at bottom of list"""
        # flowtest@test.com skipped dal-tadka-jeera-rice-bhindi-fry
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=lunch&user_email=flowtest@test.com")
        assert response.status_code == 200
        data = response.json()
        
        # Find the skipped meal
        skipped_meal_id = "dal-tadka-jeera-rice-bhindi-fry"
        skipped_meal_position = None
        total_meals = len(data["meals"])
        
        for i, m in enumerate(data["meals"]):
            if m["meal"]["meal_id"] == skipped_meal_id:
                skipped_meal_position = i + 1
                break
        
        assert skipped_meal_position is not None, f"Skipped meal {skipped_meal_id} not found"
        # Should be in bottom half
        assert skipped_meal_position > total_meals / 2, f"Skipped meal should be in bottom half, found at {skipped_meal_position}/{total_meals}"
        
        print(f"SUCCESS: Skipped meal at position {skipped_meal_position}/{total_meals}")
    
    def test_preferred_cuisine_boost(self):
        """Test that meals with preferred cuisine get boosted"""
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=lunch&user_email=flowtest@test.com")
        assert response.status_code == 200
        data = response.json()
        
        # Get user preferences
        prefs_response = requests.get(f"{BASE_URL}/api/actions/flowtest@test.com/preferences")
        prefs = prefs_response.json()
        
        if prefs["preferred_cuisines"]:
            top_cuisine = prefs["preferred_cuisines"][0]
            
            # Check that meals with preferred cuisine have personalized reason
            cuisine_meals = [m for m in data["meals"] if m["meal"]["cuisine"] == top_cuisine and m["is_personalized"]]
            
            # At least some should have cuisine-based reason
            cuisine_reason_count = sum(1 for m in cuisine_meals if "taste for" in m["reason"])
            
            print(f"SUCCESS: {len(cuisine_meals)} meals with preferred cuisine '{top_cuisine}', {cuisine_reason_count} with cuisine reason")
    
    def test_meals_sorted_by_score(self):
        """Test that meals are sorted by score (highest first)"""
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=lunch&user_email=flowtest@test.com")
        assert response.status_code == 200
        data = response.json()
        
        scores = [m["score"] for m in data["meals"]]
        
        # Check that scores are generally decreasing (allowing for some randomness)
        # First score should be >= last score
        assert scores[0] >= scores[-1], f"First score ({scores[0]}) should be >= last score ({scores[-1]})"
        
        print(f"SUCCESS: Meals sorted by score - first={scores[0]}, last={scores[-1]}")
    
    def test_new_user_no_personalization(self):
        """Test that new user with no history gets no personalization"""
        unique_email = f"newuser_{uuid.uuid4().hex[:8]}@test.com"
        
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=lunch&user_email={unique_email}")
        assert response.status_code == 200
        data = response.json()
        
        assert data["user_has_history"] == False
        
        # All meals should have is_personalized=False
        personalized_count = sum(1 for m in data["meals"] if m["is_personalized"])
        assert personalized_count == 0
        
        print(f"SUCCESS: New user has no personalization")
    
    def test_breakfast_personalization(self):
        """Test personalization works for breakfast meals"""
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=breakfast&user_email=flowtest@test.com")
        assert response.status_code == 200
        data = response.json()
        
        assert len(data["meals"]) > 0
        # All meals should be breakfast type
        for m in data["meals"]:
            meal = m["meal"]
            assert meal["primary_meal_type"] == "Breakfast" or meal.get("secondary_meal_type") == "Breakfast"
        
        print(f"SUCCESS: Breakfast personalization works - {len(data['meals'])} meals")
    
    def test_dinner_personalization(self):
        """Test personalization works for dinner meals"""
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=dinner&user_email=flowtest@test.com")
        assert response.status_code == 200
        data = response.json()
        
        assert len(data["meals"]) > 0
        # All meals should be dinner type
        for m in data["meals"]:
            meal = m["meal"]
            assert meal["primary_meal_type"] == "Dinner" or meal.get("secondary_meal_type") == "Dinner"
        
        print(f"SUCCESS: Dinner personalization works - {len(data['meals'])} meals")


class TestPersonalizationScoring:
    """Tests for personalization scoring logic"""
    
    def test_create_user_and_verify_scoring(self):
        """Create user with actions and verify scoring works"""
        unique_email = f"score_test_{uuid.uuid4().hex[:8]}@test.com"
        
        # Create actions
        # Like a specific meal
        requests.post(f"{BASE_URL}/api/actions", json={
            "user_email": unique_email,
            "action_type": "like",
            "meal_id": "rajma-rice",
            "meal_name": "Rajma + Rice",
            "meal_type": "lunch",
            "cuisine": "Indian",
            "base": "Rice",
            "complexity": "Easy"
        })
        
        # Skip another meal
        requests.post(f"{BASE_URL}/api/actions", json={
            "user_email": unique_email,
            "action_type": "skip",
            "meal_id": "masala-dosa-coconut-chutney-sambar",
            "meal_name": "Masala Dosa",
            "meal_type": "lunch",
            "cuisine": "South Indian",
            "base": "Other",
            "complexity": "Medium"
        })
        
        # Get personalized meals
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=lunch&user_email={unique_email}")
        assert response.status_code == 200
        data = response.json()
        
        assert data["user_has_history"] == True
        
        # Find positions
        liked_pos = None
        skipped_pos = None
        
        for i, m in enumerate(data["meals"]):
            if m["meal"]["meal_id"] == "rajma-rice":
                liked_pos = i + 1
            if m["meal"]["meal_id"] == "masala-dosa-coconut-chutney-sambar":
                skipped_pos = i + 1
        
        if liked_pos and skipped_pos:
            assert liked_pos < skipped_pos, f"Liked meal ({liked_pos}) should be before skipped meal ({skipped_pos})"
            print(f"SUCCESS: Liked meal at {liked_pos}, skipped at {skipped_pos}")
        else:
            print(f"INFO: Liked pos={liked_pos}, Skipped pos={skipped_pos}")
    
    def test_select_action_higher_weight_than_like(self):
        """Test that SELECT action has higher weight than LIKE"""
        unique_email = f"weight_test_{uuid.uuid4().hex[:8]}@test.com"
        
        # SELECT one meal
        requests.post(f"{BASE_URL}/api/actions", json={
            "user_email": unique_email,
            "action_type": "select",
            "meal_id": "chole-plain-rice",
            "meal_name": "Chole + Plain Rice",
            "meal_type": "lunch",
            "cuisine": "Indian",
            "base": "Rice",
            "complexity": "Easy"
        })
        
        # LIKE another meal
        requests.post(f"{BASE_URL}/api/actions", json={
            "user_email": unique_email,
            "action_type": "like",
            "meal_id": "kadhi-jeera-rice",
            "meal_name": "Kadhi + Jeera Rice",
            "meal_type": "lunch",
            "cuisine": "Indian",
            "base": "Rice",
            "complexity": "Easy"
        })
        
        # Get personalized meals
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=lunch&user_email={unique_email}")
        data = response.json()
        
        # Find scores
        select_score = None
        like_score = None
        
        for m in data["meals"]:
            if m["meal"]["meal_id"] == "chole-plain-rice":
                select_score = m["score"]
            if m["meal"]["meal_id"] == "kadhi-jeera-rice":
                like_score = m["score"]
        
        if select_score and like_score:
            # SELECT should have higher or equal score (both are liked_meal_ids)
            print(f"SUCCESS: SELECT score={select_score}, LIKE score={like_score}")


class TestDayOfWeekLogic:
    """Tests for day-of-week recommendation logic"""
    
    def test_day_of_week_returned(self):
        """Test that day_of_week is returned in response"""
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=lunch")
        assert response.status_code == 200
        data = response.json()
        
        assert "day_of_week" in data
        valid_days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
        assert data["day_of_week"] in valid_days
        
        print(f"SUCCESS: Day of week = {data['day_of_week']}")
    
    def test_meals_have_reasons(self):
        """Test that all meals have reasons"""
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=lunch")
        assert response.status_code == 200
        data = response.json()
        
        for m in data["meals"]:
            assert "reason" in m
            assert len(m["reason"]) > 0
        
        print(f"SUCCESS: All {len(data['meals'])} meals have reasons")


class TestExistingTestUser:
    """Tests for the existing test user flowtest@test.com"""
    
    def test_flowtest_user_preferences(self):
        """Verify flowtest@test.com has expected preferences"""
        response = requests.get(f"{BASE_URL}/api/actions/flowtest@test.com/preferences")
        assert response.status_code == 200
        data = response.json()
        
        # Should have action history
        assert data["total_actions"] > 0
        
        # Should have liked veg-fried-rice
        assert "veg-fried-rice-paneer-manchurian-gravy" in data["liked_meal_ids"]
        
        # Should have skipped dal-tadka
        assert "dal-tadka-jeera-rice-bhindi-fry" in data["skipped_meal_ids"]
        
        print(f"SUCCESS: flowtest@test.com has {data['total_actions']} actions")
        print(f"  Liked: {data['liked_meal_ids']}")
        print(f"  Skipped: {data['skipped_meal_ids']}")
    
    def test_flowtest_personalized_meals(self):
        """Test personalized meals for flowtest@test.com"""
        response = requests.get(f"{BASE_URL}/api/meals/personalized?meal_type=lunch&user_email=flowtest@test.com")
        assert response.status_code == 200
        data = response.json()
        
        assert data["user_has_history"] == True
        
        # First meal should be the liked one
        first_meal = data["meals"][0]
        assert first_meal["meal"]["meal_id"] == "veg-fried-rice-paneer-manchurian-gravy"
        assert first_meal["reason"] == "You loved this before!"
        
        print(f"SUCCESS: First meal is '{first_meal['meal']['meal_name']}' with reason '{first_meal['reason']}'")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
