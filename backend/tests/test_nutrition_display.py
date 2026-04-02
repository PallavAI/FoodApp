"""
Test Nutrition Display Features
Tests for nutrition data (calories, protein, diabetic_score, ingredients, steps)
displayed in SwipeCard, MealCard, MealDetailPage, and Plan Complete card
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestNutritionBackendAPI:
    """Backend API tests for nutrition data"""
    
    def test_get_meals_returns_nutrition_fields(self):
        """Test GET /api/meals returns meals with all nutrition fields"""
        response = requests.get(f"{BASE_URL}/api/meals")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        meals = response.json()
        assert len(meals) == 50, f"Expected 50 meals, got {len(meals)}"
        
        # Check first meal has all nutrition fields
        meal = meals[0]
        assert "calories" in meal, "Missing calories field"
        assert "protein" in meal, "Missing protein field"
        assert "diabetic_score" in meal, "Missing diabetic_score field"
        assert "ingredients" in meal, "Missing ingredients field"
        assert "steps" in meal, "Missing steps field"
        print(f"SUCCESS: First meal '{meal['meal_name']}' has all nutrition fields")
    
    def test_all_meals_have_calories_greater_than_zero(self):
        """Test all 50 meals have calories > 0"""
        response = requests.get(f"{BASE_URL}/api/meals")
        assert response.status_code == 200
        
        meals = response.json()
        meals_with_calories = [m for m in meals if m.get('calories', 0) > 0]
        
        assert len(meals_with_calories) == 50, f"Expected 50 meals with calories > 0, got {len(meals_with_calories)}"
        print(f"SUCCESS: All 50 meals have calories > 0")
    
    def test_all_meals_have_protein_greater_than_zero(self):
        """Test all 50 meals have protein > 0"""
        response = requests.get(f"{BASE_URL}/api/meals")
        assert response.status_code == 200
        
        meals = response.json()
        meals_with_protein = [m for m in meals if m.get('protein', 0) > 0]
        
        assert len(meals_with_protein) == 50, f"Expected 50 meals with protein > 0, got {len(meals_with_protein)}"
        print(f"SUCCESS: All 50 meals have protein > 0")
    
    def test_all_meals_have_ingredients_array(self):
        """Test all 50 meals have non-empty ingredients array"""
        response = requests.get(f"{BASE_URL}/api/meals")
        assert response.status_code == 200
        
        meals = response.json()
        meals_with_ingredients = [m for m in meals if len(m.get('ingredients', [])) > 0]
        
        assert len(meals_with_ingredients) == 50, f"Expected 50 meals with ingredients, got {len(meals_with_ingredients)}"
        print(f"SUCCESS: All 50 meals have ingredients array")
    
    def test_all_meals_have_steps_array(self):
        """Test all 50 meals have non-empty steps array"""
        response = requests.get(f"{BASE_URL}/api/meals")
        assert response.status_code == 200
        
        meals = response.json()
        meals_with_steps = [m for m in meals if len(m.get('steps', [])) > 0]
        
        assert len(meals_with_steps) == 50, f"Expected 50 meals with steps, got {len(meals_with_steps)}"
        print(f"SUCCESS: All 50 meals have steps array")
    
    def test_diabetic_score_range(self):
        """Test diabetic_score is in valid range 1-5"""
        response = requests.get(f"{BASE_URL}/api/meals")
        assert response.status_code == 200
        
        meals = response.json()
        scores = set(m.get('diabetic_score', 0) for m in meals)
        
        # All scores should be between 1 and 5
        for score in scores:
            assert 1 <= score <= 5, f"Invalid diabetic_score: {score}"
        
        print(f"SUCCESS: All diabetic_scores in range 1-5. Found scores: {sorted(scores)}")
    
    def test_personalized_endpoint_returns_nutrition(self):
        """Test GET /api/meals/personalized returns meals with nutrition data"""
        response = requests.get(
            f"{BASE_URL}/api/meals/personalized",
            params={"meal_type": "breakfast", "user_email": "pallav.modi@gmail.com"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "meals" in data, "Missing meals field in response"
        assert len(data["meals"]) > 0, "No meals returned"
        
        # Check first meal has nutrition
        meal = data["meals"][0]["meal"]
        assert meal.get("calories", 0) > 0, "Missing or zero calories"
        assert meal.get("protein", 0) > 0, "Missing or zero protein"
        assert len(meal.get("ingredients", [])) > 0, "Missing ingredients"
        assert len(meal.get("steps", [])) > 0, "Missing steps"
        
        print(f"SUCCESS: Personalized endpoint returns nutrition data")
    
    def test_single_meal_endpoint_returns_nutrition(self):
        """Test GET /api/meals/{meal_id} returns meal with nutrition data"""
        response = requests.get(f"{BASE_URL}/api/meals/poha")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        meal = response.json()
        assert meal["meal_name"] == "Poha", f"Expected Poha, got {meal['meal_name']}"
        assert meal.get("calories") == 280, f"Expected 280 calories, got {meal.get('calories')}"
        assert meal.get("protein") == 6, f"Expected 6g protein, got {meal.get('protein')}"
        assert meal.get("diabetic_score") == 3, f"Expected diabetic_score 3, got {meal.get('diabetic_score')}"
        assert len(meal.get("ingredients", [])) == 12, f"Expected 12 ingredients, got {len(meal.get('ingredients', []))}"
        assert len(meal.get("steps", [])) == 6, f"Expected 6 steps, got {len(meal.get('steps', []))}"
        
        print(f"SUCCESS: Single meal endpoint returns complete nutrition data")
    
    def test_nutrition_values_are_reasonable(self):
        """Test nutrition values are in reasonable ranges"""
        response = requests.get(f"{BASE_URL}/api/meals")
        assert response.status_code == 200
        
        meals = response.json()
        
        for meal in meals:
            calories = meal.get("calories", 0)
            protein = meal.get("protein", 0)
            
            # Calories should be between 100 and 800 for a meal
            assert 100 <= calories <= 800, f"Unreasonable calories for {meal['meal_name']}: {calories}"
            
            # Protein should be between 2 and 30g for a vegetarian meal
            assert 2 <= protein <= 30, f"Unreasonable protein for {meal['meal_name']}: {protein}"
        
        print(f"SUCCESS: All nutrition values are in reasonable ranges")


class TestMealTypeFiltering:
    """Test meal type filtering with nutrition data"""
    
    def test_breakfast_meals_have_nutrition(self):
        """Test breakfast meals have nutrition data"""
        response = requests.get(f"{BASE_URL}/api/meals", params={"meal_type": "Breakfast"})
        assert response.status_code == 200
        
        meals = response.json()
        assert len(meals) > 0, "No breakfast meals found"
        
        for meal in meals:
            assert meal.get("calories", 0) > 0, f"Missing calories for {meal['meal_name']}"
            assert meal.get("protein", 0) > 0, f"Missing protein for {meal['meal_name']}"
        
        print(f"SUCCESS: All {len(meals)} breakfast meals have nutrition data")
    
    def test_lunch_meals_have_nutrition(self):
        """Test lunch meals have nutrition data"""
        response = requests.get(f"{BASE_URL}/api/meals", params={"meal_type": "Lunch"})
        assert response.status_code == 200
        
        meals = response.json()
        assert len(meals) > 0, "No lunch meals found"
        
        for meal in meals:
            assert meal.get("calories", 0) > 0, f"Missing calories for {meal['meal_name']}"
            assert meal.get("protein", 0) > 0, f"Missing protein for {meal['meal_name']}"
        
        print(f"SUCCESS: All {len(meals)} lunch meals have nutrition data")
    
    def test_dinner_meals_have_nutrition(self):
        """Test dinner meals have nutrition data"""
        response = requests.get(f"{BASE_URL}/api/meals", params={"meal_type": "Dinner"})
        assert response.status_code == 200
        
        meals = response.json()
        assert len(meals) > 0, "No dinner meals found"
        
        for meal in meals:
            assert meal.get("calories", 0) > 0, f"Missing calories for {meal['meal_name']}"
            assert meal.get("protein", 0) > 0, f"Missing protein for {meal['meal_name']}"
        
        print(f"SUCCESS: All {len(meals)} dinner meals have nutrition data")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
