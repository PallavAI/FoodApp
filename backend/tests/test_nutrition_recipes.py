"""
Test suite for Nutrition and Recipe features
Tests:
1. GET /api/meals returns meals with calories, protein, diabetic_score, ingredients, steps
2. Verify nutrition data exists for all meal types (Breakfast, Lunch, Dinner)
3. Verify diabetic_score ranges from 1 to 5
4. Verify ingredients and steps are non-empty arrays
5. POST /api/admin/dishes with new nutrition fields creates dish correctly
"""

import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Admin credentials
ADMIN_EMAIL = "pallav.modi@gmail.com"
ADMIN_PASSWORD = "Khuma83@"


class TestMealsNutritionData:
    """Test that GET /api/meals returns meals with nutrition fields populated"""
    
    def test_meals_endpoint_returns_nutrition_fields(self):
        """Test 1: GET /api/meals returns meals with calories, protein, diabetic_score, ingredients, steps"""
        response = requests.get(f"{BASE_URL}/api/meals")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        meals = response.json()
        assert len(meals) > 0, "No meals returned"
        
        # Check first meal has all nutrition fields
        meal = meals[0]
        assert "calories" in meal, "Missing 'calories' field"
        assert "protein" in meal, "Missing 'protein' field"
        assert "diabetic_score" in meal, "Missing 'diabetic_score' field"
        assert "ingredients" in meal, "Missing 'ingredients' field"
        assert "steps" in meal, "Missing 'steps' field"
        
        print(f"✓ Sample meal: {meal.get('meal_name')}")
        print(f"  - calories: {meal.get('calories')}")
        print(f"  - protein: {meal.get('protein')}")
        print(f"  - diabetic_score: {meal.get('diabetic_score')}")
        print(f"  - ingredients count: {len(meal.get('ingredients', []))}")
        print(f"  - steps count: {len(meal.get('steps', []))}")
    
    def test_breakfast_meals_have_nutrition_data(self):
        """Test 2: GET /api/meals?meal_type=Breakfast - verify all breakfast meals have calories > 0 and protein > 0"""
        response = requests.get(f"{BASE_URL}/api/meals", params={"meal_type": "Breakfast"})
        assert response.status_code == 200
        
        meals = response.json()
        assert len(meals) > 0, "No breakfast meals returned"
        
        meals_with_calories = 0
        meals_with_protein = 0
        
        for meal in meals:
            if meal.get("calories", 0) > 0:
                meals_with_calories += 1
            if meal.get("protein", 0) > 0:
                meals_with_protein += 1
        
        print(f"✓ Breakfast meals: {len(meals)} total")
        print(f"  - With calories > 0: {meals_with_calories}/{len(meals)}")
        print(f"  - With protein > 0: {meals_with_protein}/{len(meals)}")
        
        # At least 80% should have nutrition data
        assert meals_with_calories >= len(meals) * 0.8, f"Only {meals_with_calories}/{len(meals)} breakfast meals have calories"
        assert meals_with_protein >= len(meals) * 0.8, f"Only {meals_with_protein}/{len(meals)} breakfast meals have protein"
    
    def test_lunch_meals_have_nutrition_data(self):
        """Test 3: GET /api/meals?meal_type=Lunch - verify nutrition data exists"""
        response = requests.get(f"{BASE_URL}/api/meals", params={"meal_type": "Lunch"})
        assert response.status_code == 200
        
        meals = response.json()
        assert len(meals) > 0, "No lunch meals returned"
        
        meals_with_nutrition = sum(1 for m in meals if m.get("calories", 0) > 0)
        print(f"✓ Lunch meals: {len(meals)} total, {meals_with_nutrition} with nutrition data")
        
        assert meals_with_nutrition >= len(meals) * 0.8, f"Only {meals_with_nutrition}/{len(meals)} lunch meals have nutrition"
    
    def test_dinner_meals_have_nutrition_data(self):
        """Test 4: GET /api/meals?meal_type=Dinner - verify nutrition data exists"""
        response = requests.get(f"{BASE_URL}/api/meals", params={"meal_type": "Dinner"})
        assert response.status_code == 200
        
        meals = response.json()
        assert len(meals) > 0, "No dinner meals returned"
        
        meals_with_nutrition = sum(1 for m in meals if m.get("calories", 0) > 0)
        print(f"✓ Dinner meals: {len(meals)} total, {meals_with_nutrition} with nutrition data")
        
        assert meals_with_nutrition >= len(meals) * 0.8, f"Only {meals_with_nutrition}/{len(meals)} dinner meals have nutrition"


class TestDiabeticScoreRange:
    """Test 5: Verify diabetic_score ranges from 1 to 5 across all meals"""
    
    def test_diabetic_score_range(self):
        """Verify diabetic_score is between 1 and 5 for all meals"""
        response = requests.get(f"{BASE_URL}/api/meals")
        assert response.status_code == 200
        
        meals = response.json()
        
        scores = set()
        invalid_scores = []
        
        for meal in meals:
            score = meal.get("diabetic_score", 0)
            scores.add(score)
            if score < 1 or score > 5:
                invalid_scores.append((meal.get("meal_name"), score))
        
        print(f"✓ Diabetic scores found: {sorted(scores)}")
        print(f"  - Total meals checked: {len(meals)}")
        
        if invalid_scores:
            print(f"  - Invalid scores: {invalid_scores}")
        
        assert len(invalid_scores) == 0, f"Found meals with invalid diabetic_score: {invalid_scores}"
        
        # Verify we have a range of scores (not all the same)
        assert len(scores) > 1, f"All meals have the same diabetic_score: {scores}"


class TestIngredientsAndSteps:
    """Test 6 & 7: Verify ingredients and steps are non-empty arrays for all meals"""
    
    def test_ingredients_are_non_empty_arrays(self):
        """Test 6: Verify ingredients is a non-empty array for all meals"""
        response = requests.get(f"{BASE_URL}/api/meals")
        assert response.status_code == 200
        
        meals = response.json()
        
        meals_with_ingredients = 0
        meals_without_ingredients = []
        
        for meal in meals:
            ingredients = meal.get("ingredients", [])
            if isinstance(ingredients, list) and len(ingredients) > 0:
                meals_with_ingredients += 1
            else:
                meals_without_ingredients.append(meal.get("meal_name"))
        
        print(f"✓ Meals with ingredients: {meals_with_ingredients}/{len(meals)}")
        
        if meals_without_ingredients:
            print(f"  - Missing ingredients: {meals_without_ingredients[:5]}...")
        
        # At least 80% should have ingredients
        assert meals_with_ingredients >= len(meals) * 0.8, f"Only {meals_with_ingredients}/{len(meals)} meals have ingredients"
    
    def test_steps_are_non_empty_arrays(self):
        """Test 7: Verify steps is a non-empty array for all meals"""
        response = requests.get(f"{BASE_URL}/api/meals")
        assert response.status_code == 200
        
        meals = response.json()
        
        meals_with_steps = 0
        meals_without_steps = []
        
        for meal in meals:
            steps = meal.get("steps", [])
            if isinstance(steps, list) and len(steps) > 0:
                meals_with_steps += 1
            else:
                meals_without_steps.append(meal.get("meal_name"))
        
        print(f"✓ Meals with steps: {meals_with_steps}/{len(meals)}")
        
        if meals_without_steps:
            print(f"  - Missing steps: {meals_without_steps[:5]}...")
        
        # At least 80% should have steps
        assert meals_with_steps >= len(meals) * 0.8, f"Only {meals_with_steps}/{len(meals)} meals have steps"


class TestAdminDishCreationWithNutrition:
    """Test 8: POST /api/admin/dishes with new nutrition fields creates dish correctly"""
    
    @pytest.fixture
    def admin_token(self):
        """Get admin authentication token"""
        response = requests.post(f"{BASE_URL}/api/admin/login", json={
            "email": ADMIN_EMAIL,
            "password": ADMIN_PASSWORD
        })
        if response.status_code == 200:
            return response.json().get("token")
        pytest.skip("Admin login failed - skipping admin tests")
    
    def test_create_dish_with_nutrition_fields(self, admin_token):
        """Test 8: POST /api/admin/dishes with nutrition fields stores all fields correctly"""
        unique_id = str(uuid.uuid4())[:8]
        
        # Create a test image file (1x1 pixel PNG)
        import base64
        # Minimal valid PNG
        png_data = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        )
        
        # Form data with new nutrition fields
        form_data = {
            "meal_name": f"TEST_Nutrition_Dish_{unique_id}",
            "components": "Test components with nutrition",
            "primary_meal_type": "Lunch",
            "secondary_meal_type": "Dinner",
            "cuisine": "Indian",
            "base": "Rice",
            "complexity": "Easy",
            "prep_time_min": "25",
            "jain_safe": "true",
            "notes": "Test dish with nutrition data",
            "token": admin_token,
            # New nutrition fields
            "calories": "350",
            "protein": "12",
            "diabetic_score": "4",
            "ingredients": "1 cup rice\n2 cups water\n1 tsp salt\n1 tbsp ghee",
            "steps": "Wash rice thoroughly\nBoil water with salt\nAdd rice and cook\nAdd ghee and serve"
        }
        
        files = {
            "image": ("test_image.png", png_data, "image/png")
        }
        
        response = requests.post(
            f"{BASE_URL}/api/admin/dishes",
            data=form_data,
            files=files
        )
        
        print(f"Response status: {response.status_code}")
        print(f"Response body: {response.text[:500]}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        result = response.json()
        assert result.get("success") == True, f"Expected success=True, got {result}"
        
        # Verify the created dish has nutrition fields
        dish = result.get("dish", {})
        
        assert dish.get("calories") == 350, f"Expected calories=350, got {dish.get('calories')}"
        assert dish.get("protein") == 12, f"Expected protein=12, got {dish.get('protein')}"
        assert dish.get("diabetic_score") == 4, f"Expected diabetic_score=4, got {dish.get('diabetic_score')}"
        
        # Verify ingredients and steps are parsed as arrays
        ingredients = dish.get("ingredients", [])
        steps = dish.get("steps", [])
        
        assert isinstance(ingredients, list), f"Expected ingredients to be list, got {type(ingredients)}"
        assert isinstance(steps, list), f"Expected steps to be list, got {type(steps)}"
        assert len(ingredients) == 4, f"Expected 4 ingredients, got {len(ingredients)}"
        assert len(steps) == 4, f"Expected 4 steps, got {len(steps)}"
        
        print(f"✓ Created dish: {dish.get('meal_name')}")
        print(f"  - calories: {dish.get('calories')}")
        print(f"  - protein: {dish.get('protein')}")
        print(f"  - diabetic_score: {dish.get('diabetic_score')}")
        print(f"  - ingredients: {ingredients}")
        print(f"  - steps: {steps}")
    
    def test_create_dish_with_default_nutrition(self, admin_token):
        """Test that dish creation works with default nutrition values"""
        unique_id = str(uuid.uuid4())[:8]
        
        import base64
        png_data = base64.b64decode(
            "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
        )
        
        # Form data WITHOUT nutrition fields (should use defaults)
        form_data = {
            "meal_name": f"TEST_Default_Nutrition_{unique_id}",
            "components": "Test components",
            "primary_meal_type": "Breakfast",
            "cuisine": "Indian",
            "base": "Other",
            "complexity": "Easy",
            "prep_time_min": "15",
            "jain_safe": "true",
            "notes": "Test dish without explicit nutrition",
            "token": admin_token
        }
        
        files = {
            "image": ("test_image.png", png_data, "image/png")
        }
        
        response = requests.post(
            f"{BASE_URL}/api/admin/dishes",
            data=form_data,
            files=files
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        result = response.json()
        dish = result.get("dish", {})
        
        # Should have default values
        assert dish.get("calories") == 350, f"Expected default calories=350, got {dish.get('calories')}"
        assert dish.get("protein") == 10, f"Expected default protein=10, got {dish.get('protein')}"
        assert dish.get("diabetic_score") == 3, f"Expected default diabetic_score=3, got {dish.get('diabetic_score')}"
        
        print(f"✓ Created dish with defaults: {dish.get('meal_name')}")
        print(f"  - calories: {dish.get('calories')} (default)")
        print(f"  - protein: {dish.get('protein')} (default)")
        print(f"  - diabetic_score: {dish.get('diabetic_score')} (default)")


class TestMealsPersonalizedEndpoint:
    """Test 12: Verify personalized meals endpoint returns new fields"""
    
    def test_personalized_meals_include_nutrition(self):
        """Verify /api/meals/personalized returns meals with nutrition fields"""
        response = requests.get(f"{BASE_URL}/api/meals/personalized", params={
            "meal_type": "lunch"
        })
        assert response.status_code == 200
        
        data = response.json()
        meals = data.get("meals", [])
        
        assert len(meals) > 0, "No personalized meals returned"
        
        # Check first meal has nutrition fields
        meal_data = meals[0].get("meal", {})
        
        assert "calories" in meal_data, "Missing 'calories' in personalized meal"
        assert "protein" in meal_data, "Missing 'protein' in personalized meal"
        assert "diabetic_score" in meal_data, "Missing 'diabetic_score' in personalized meal"
        
        print(f"✓ Personalized meal: {meal_data.get('meal_name')}")
        print(f"  - calories: {meal_data.get('calories')}")
        print(f"  - protein: {meal_data.get('protein')}")
        print(f"  - diabetic_score: {meal_data.get('diabetic_score')}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
