"""
Migration: Build canonical_ingredients_array on meals collection.
Extracts core ingredient keywords from the recipe ingredients.
This array is used for member_dislikes validation.
"""

import os
import re
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv('/app/backend/.env')

client = MongoClient(os.environ['MONGO_URL'])
db = client[os.environ['DB_NAME']]

# Core ingredient keywords to extract from recipe text
# These are the actual food items a user might want to dislike
INGREDIENT_KEYWORDS = {
    # Vegetables
    "onion", "potato", "tomato", "carrot", "peas", "capsicum", "cabbage",
    "cauliflower", "spinach", "beans", "corn", "cucumber", "lettuce",
    "drumstick", "bhindi", "lauki", "kaddu", "mushroom", "brinjal",
    "beetroot", "radish",
    # Spices & aromatics
    "green_chilli", "garlic", "ginger", "curry_leaves", "coriander",
    "mustard_seeds", "cumin", "turmeric",
    # Dairy
    "paneer", "curd", "ghee", "butter", "cheese", "cream", "milk",
    # Grains & flour
    "rice", "wheat_flour", "semolina", "poha", "maida", "bread",
    "noodles", "vermicelli", "dosa_batter", "idli_batter", "besan",
    "dalia", "oats",
    # Legumes
    "toor_dal", "chana_dal", "moong_dal", "urad_dal", "rajma",
    "chickpeas", "peanuts", "cashews", "sprouts",
    # Others
    "coconut", "tamarind", "avocado", "lemon", "mozzarella",
    "soy_sauce", "cornflour", "jaggery", "pizza_sauce",
    "pav", "tortilla", "burger_bun", "naan",
}

# Mapping from text patterns to normalized keywords
PATTERN_MAP = {
    r"onion": "onion",
    r"potato|aloo": "potato",
    r"tomato": "tomato",
    r"carrot": "carrot",
    r"green[\s_]*peas|peas": "peas",
    r"capsicum|bell[\s_]*pepper": "capsicum",
    r"cabbage": "cabbage",
    r"cauliflower|gobi": "cauliflower",
    r"spinach|palak": "spinach",
    r"beans": "beans",
    r"sweet[\s_]*corn|corn[\s_]*kernel": "corn",
    r"cucumber": "cucumber",
    r"lettuce": "lettuce",
    r"drumstick": "drumstick",
    r"bhindi|okra": "bhindi",
    r"lauki|bottle[\s_]*gourd|ghiya": "lauki",
    r"kaddu|pumpkin": "kaddu",
    r"green[\s_]*chilli": "green_chilli",
    r"garlic": "garlic",
    r"ginger": "ginger",
    r"curry[\s_]*leaves": "curry_leaves",
    r"coriander": "coriander",
    r"mustard[\s_]*seeds": "mustard_seeds",
    r"cumin|jeera": "cumin",
    r"turmeric|haldi": "turmeric",
    r"paneer": "paneer",
    r"curd|yogurt|dahi": "curd",
    r"ghee": "ghee",
    r"butter(?![\s_]*milk)": "butter",
    r"mozzarella|grated[\s_]*cheese|cheese[\s_]*slice": "cheese",
    r"cream": "cream",
    r"milk": "milk",
    r"basmati[\s_]*rice|plain[\s_]*rice|cooked[\s_]*rice|cold[\s_]*rice|rice": "rice",
    r"wheat[\s_]*flour|whole[\s_]*wheat|atta": "wheat_flour",
    r"semolina|rava|suji": "semolina",
    r"poha|flattened[\s_]*rice": "poha",
    r"maida": "maida",
    r"bread[\s_]*slice|bread": "bread",
    r"noodles|hakka": "noodles",
    r"vermicelli|seviyan": "vermicelli",
    r"dosa[\s_]*batter": "dosa_batter",
    r"idli[\s_]*batter": "idli_batter",
    r"besan|gram[\s_]*flour": "besan",
    r"broken[\s_]*wheat|dalia": "dalia",
    r"toor[\s_]*dal": "toor_dal",
    r"chana[\s_]*dal": "chana_dal",
    r"moong[\s_]*dal": "moong_dal",
    r"urad[\s_]*dal": "urad_dal",
    r"rajma|kidney[\s_]*bean": "rajma",
    r"chickpea|chana|kabuli": "chickpeas",
    r"peanut": "peanuts",
    r"cashew": "cashews",
    r"sprout": "sprouts",
    r"coconut": "coconut",
    r"tamarind": "tamarind",
    r"avocado": "avocado",
    r"lemon|lime": "lemon",
    r"soy[\s_]*sauce": "soy_sauce",
    r"cornflour|corn[\s_]*flour": "cornflour",
    r"jaggery|gur": "jaggery",
    r"pizza[\s_]*sauce": "pizza_sauce",
    r"pav[\s_]*bun|pav": "pav",
    r"tortilla": "tortilla",
    r"burger[\s_]*bun": "burger_bun",
    r"naan": "naan",
}


def extract_ingredients(ingredients_list):
    """Extract normalized ingredient keywords from recipe ingredient strings."""
    found = set()
    text = " ".join(ingredients_list).lower()
    
    for pattern, keyword in PATTERN_MAP.items():
        if re.search(pattern, text):
            found.add(keyword)
    
    return sorted(found)


def run_migration():
    meals = list(db.meals.find({}, {"_id": 0}))
    print(f"Processing {len(meals)} meals...\n")
    
    all_ingredients = set()
    
    for meal in meals:
        ingredients_list = meal.get("ingredients", [])
        extracted = extract_ingredients(ingredients_list)
        all_ingredients.update(extracted)
        
        # Update meal with canonical_ingredients_array
        db.meals.update_one(
            {"meal_id": meal["meal_id"]},
            {"$set": {"canonical_ingredients_array": extracted}}
        )
        print(f"  {meal['meal_name']}: {extracted}")
    
    print(f"\n=== INGREDIENT UNIVERSE ({len(all_ingredients)} unique) ===")
    for ing in sorted(all_ingredients):
        # Count how many meals contain this ingredient
        count = db.meals.count_documents({"canonical_ingredients_array": ing})
        print(f"  {ing}: {count} meals")
    
    print(f"\nMigration complete: {len(meals)} meals updated with canonical_ingredients_array")


if __name__ == "__main__":
    run_migration()
