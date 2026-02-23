import requests
import sys
from datetime import datetime
import json

class MealAppAPITester:
    def __init__(self, base_url="https://food-suggest-preview.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []

    def run_test(self, name, method, endpoint, expected_status, data=None, check_response=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)

            success = response.status_code == expected_status
            
            # Additional response checks
            if success and check_response:
                try:
                    response_data = response.json()
                    success = check_response(response_data)
                except Exception as e:
                    success = False
                    print(f"   Response check failed: {str(e)}")

            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                if response.status_code == 200:
                    try:
                        resp_json = response.json()
                        if isinstance(resp_json, dict) and len(str(resp_json)) < 200:
                            print(f"   Response: {resp_json}")
                        elif isinstance(resp_json, list):
                            print(f"   Response: List with {len(resp_json)} items")
                    except:
                        pass
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_resp = response.json()
                    print(f"   Error: {error_resp}")
                except:
                    print(f"   Error: {response.text[:200]}")

            self.test_results.append({
                "test": name,
                "success": success,
                "status_code": response.status_code,
                "expected_status": expected_status
            })

            return success, response.json() if success else {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            self.test_results.append({
                "test": name,
                "success": False,
                "error": str(e)
            })
            return False, {}

    def test_root_endpoint(self):
        """Test API root endpoint"""
        return self.run_test(
            "API Root",
            "GET",
            "",
            200,
            check_response=lambda r: "message" in r
        )

    def test_seed_database(self):
        """Test database seeding"""
        return self.run_test(
            "Seed Database",
            "POST",
            "seed",
            200,
            check_response=lambda r: "message" in r
        )

    def test_get_all_meals(self):
        """Test getting all meals"""
        success, response = self.run_test(
            "Get All Meals",
            "GET",
            "meals",
            200,
            check_response=lambda r: isinstance(r, list) and len(r) > 0
        )
        return success, response

    def test_get_meals_by_type(self):
        """Test filtering meals by type"""
        meal_types = ["breakfast", "lunch", "dinner"]
        all_passed = True
        meal_counts = {}
        
        for meal_type in meal_types:
            success, response = self.run_test(
                f"Get {meal_type.title()} Meals",
                "GET",
                f"meals?meal_type={meal_type}",
                200,
                check_response=lambda r: isinstance(r, list) and len(r) > 0
            )
            if success:
                meal_counts[meal_type] = len(response)
                print(f"   Found {len(response)} {meal_type} meals")
            else:
                all_passed = False
        
        # Verify expected counts (13 breakfast, 19 lunch, 18 dinner)
        expected_counts = {"breakfast": 13, "lunch": 19, "dinner": 18}
        for meal_type, expected in expected_counts.items():
            actual = meal_counts.get(meal_type, 0)
            if actual != expected:
                print(f"⚠️  {meal_type.title()} count mismatch: expected {expected}, got {actual}")
        
        return all_passed

    def test_get_today_suggestions(self):
        """Test getting today's meal suggestions"""
        return self.run_test(
            "Get Today's Suggestions",
            "GET",
            "today",
            200,
            check_response=lambda r: (
                "breakfast" in r and "lunch" in r and "dinner" in r and "day_of_week" in r
            )
        )

    def test_get_recommendation(self):
        """Test meal recommendation endpoint"""
        meal_types = ["breakfast", "lunch", "dinner"]
        all_passed = True
        
        for meal_type in meal_types:
            success, response = self.run_test(
                f"Get {meal_type.title()} Recommendation",
                "POST",
                "recommend",
                200,
                data={"meal_type": meal_type},
                check_response=lambda r: "meal" in r and "reason" in r
            )
            if not success:
                all_passed = False
        
        return all_passed

    def test_meal_data_structure(self, meals_data):
        """Test that meals have all required fields"""
        if not meals_data or len(meals_data) == 0:
            print("⚠️  Skipping meal data structure test - no meals available")
            return True
            
        required_fields = [
            "meal_name", "components", "prep_time_min", "complexity", 
            "cuisine", "base", "primary_meal_type", "jain_safe", "image_url"
        ]
        
        sample_meal = meals_data[0]
        missing_fields = []
        
        for field in required_fields:
            if field not in sample_meal:
                missing_fields.append(field)
        
        if missing_fields:
            print(f"❌ Missing required fields: {missing_fields}")
            return False
        else:
            print(f"✅ All required fields present in meal data")
            return True

    def test_day_of_week_recommendations(self):
        """Test day-of-week recommendation logic"""
        days = ["monday", "tuesday", "friday", "saturday", "sunday"]
        all_passed = True
        
        for day in days:
            success, response = self.run_test(
                f"Get {day.title()} Breakfast Recommendation",
                "POST",
                "recommend",
                200,
                data={"meal_type": "breakfast", "day_of_week": day},
                check_response=lambda r: "meal" in r and "reason" in r
            )
            if success:
                reason = response.get("reason", "")
                meal = response.get("meal", {})
                complexity = meal.get("complexity", "")
                
                # Check day-specific logic
                if day in ["monday", "tuesday"] and "Easy" in reason:
                    print(f"   ✅ {day.title()}: Simple meal logic working - {reason}")
                elif day in ["friday", "saturday"] and ("Friday" in reason or "treat" in reason.lower()):
                    print(f"   ✅ {day.title()}: Fun meal logic working - {reason}")
                else:
                    print(f"   📝 {day.title()}: {reason}")
            else:
                all_passed = False
        
        return all_passed

def main():
    print("🍽️  Starting Meal App API Tests")
    print("=" * 50)
    
    # Setup
    tester = MealAppAPITester()
    
    # Test sequence
    print("\n📋 Running API Tests...")
    
    # 1. Test root endpoint
    tester.test_root_endpoint()
    
    # 2. Seed database
    tester.test_seed_database()
    
    # 3. Test getting all meals and verify count
    success, meals_data = tester.test_get_all_meals()
    if success and meals_data:
        print(f"\n📊 Database contains {len(meals_data)} meals total")
        
        # Count by primary meal type
        breakfast_count = len([m for m in meals_data if m.get("primary_meal_type") == "Breakfast"])
        lunch_count = len([m for m in meals_data if m.get("primary_meal_type") == "Lunch"])
        dinner_count = len([m for m in meals_data if m.get("primary_meal_type") == "Dinner"])
        
        print(f"   Breakfast: {breakfast_count} meals")
        print(f"   Lunch: {lunch_count} meals") 
        print(f"   Dinner: {dinner_count} meals")
        
        # Verify expected counts
        if breakfast_count == 13 and lunch_count == 19 and dinner_count == 18:
            print("✅ Meal counts match expected distribution")
        else:
            print("⚠️  Meal counts don't match expected (13 breakfast, 19 lunch, 18 dinner)")
    
    # 4. Test meal data structure
    if success:
        tester.test_meal_data_structure(meals_data)
    
    # 5. Test filtering by meal type
    tester.test_get_meals_by_type()
    
    # 6. Test today's suggestions
    tester.test_get_today_suggestions()
    
    # 7. Test day-of-week recommendations
    tester.test_day_of_week_recommendations()
    
    # 8. Test recommendations for all meal types
    tester.test_get_recommendation()
    
    # Print final results
    print("\n" + "=" * 50)
    print(f"📊 Final Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print("❌ Some tests failed")
        failed_tests = [t for t in tester.test_results if not t["success"]]
        print(f"\nFailed tests: {len(failed_tests)}")
        for test in failed_tests:
            print(f"  - {test['test']}")
        return 1

if __name__ == "__main__":
    sys.exit(main())