"""
Migration script: Add nutrition data, diabetic scores, ingredients, and recipe steps
to all existing meals in the database.

Serving size: ~300g per person (1 standard plate)
Calorie/protein values are approximate based on standard Indian home cooking.
Diabetic score: 1=Avoid, 2=Occasional, 3=Okay, 4=Good, 5=Best
"""

import os
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv('/app/backend/.env')

client = MongoClient(os.environ['MONGO_URL'])
db = client[os.environ['DB_NAME']]

# Nutrition + Recipe data for all meals
# Format: meal_id -> {calories, protein, diabetic_score, ingredients, steps}
MEAL_DATA = {
    "poha": {
        "calories": 280,
        "protein": 6,
        "diabetic_score": 3,
        "ingredients": [
            "2 cups thick poha (flattened rice)",
            "1 medium onion, chopped",
            "1 medium potato, diced small",
            "2 green chillies, chopped",
            "10-12 curry leaves",
            "1 tsp mustard seeds",
            "1/2 tsp turmeric powder",
            "2 tbsp peanuts",
            "2 tbsp oil",
            "Salt to taste",
            "1 tbsp lemon juice",
            "Fresh coriander for garnish"
        ],
        "steps": [
            "Wash poha in water, drain and set aside for 5 minutes. Add turmeric and salt, mix gently.",
            "Heat oil in a pan, add mustard seeds. When they splutter, add peanuts and fry until golden.",
            "Add curry leaves, green chillies, and chopped onion. Saute until onion turns translucent.",
            "Add diced potato, cover and cook on low heat for 5-7 minutes until potato is soft.",
            "Add the soaked poha, mix gently without breaking. Cook for 2-3 minutes on low heat.",
            "Squeeze lemon juice, garnish with fresh coriander. Serve hot."
        ]
    },
    "upma": {
        "calories": 260,
        "protein": 7,
        "diabetic_score": 3,
        "ingredients": [
            "1 cup semolina (rava/suji)",
            "1 medium onion, chopped",
            "1 small carrot, diced",
            "1/4 cup green peas",
            "2 green chillies, chopped",
            "1 tsp mustard seeds",
            "1 tsp urad dal",
            "8-10 curry leaves",
            "2 tbsp oil or ghee",
            "2.5 cups water",
            "Salt to taste",
            "1 tbsp lemon juice"
        ],
        "steps": [
            "Dry roast semolina on low heat for 3-4 minutes until slightly golden and fragrant. Set aside.",
            "Heat oil, add mustard seeds and urad dal. When they splutter, add curry leaves and green chillies.",
            "Add onion, saute until translucent. Add carrot and peas, cook for 2 minutes.",
            "Add water and salt, bring to a boil.",
            "Lower the flame and slowly add roasted semolina while stirring continuously to avoid lumps.",
            "Cover and cook on low heat for 2-3 minutes. Add lemon juice, mix and serve hot."
        ]
    },
    "idli-chutney-sambar": {
        "calories": 230,
        "protein": 8,
        "diabetic_score": 4,
        "ingredients": [
            "2 cups idli batter (rice + urad dal)",
            "For Coconut Chutney: 1/2 cup grated coconut, 2 green chillies, 1 tbsp roasted chana dal, salt",
            "For Sambar: 1/2 cup toor dal, 1 drumstick, 1 small onion, 1 tomato",
            "1 tbsp sambar powder",
            "1 tsp mustard seeds, curry leaves",
            "Small lemon-sized tamarind",
            "Salt to taste"
        ],
        "steps": [
            "Grease idli mould, pour batter into each cavity. Steam for 10-12 minutes until done.",
            "For chutney: Blend coconut, green chillies, roasted chana dal with little water. Temper with mustard seeds and curry leaves.",
            "For sambar: Pressure cook toor dal (3 whistles). Soak tamarind in warm water, extract juice.",
            "Cook chopped vegetables in tamarind water with sambar powder and salt.",
            "Add cooked dal, simmer for 10 minutes. Temper with mustard seeds, curry leaves, and dry red chilli.",
            "Serve 3-4 idlis with coconut chutney and hot sambar."
        ]
    },
    "vegetable-sandwich": {
        "calories": 310,
        "protein": 9,
        "diabetic_score": 3,
        "ingredients": [
            "4 slices bread (brown/white)",
            "1 medium potato, boiled and mashed",
            "1 small onion, sliced thin",
            "1 tomato, sliced",
            "1 cucumber, sliced",
            "2 tbsp green chutney (mint-coriander)",
            "1 tbsp butter",
            "Salt, pepper, chaat masala to taste"
        ],
        "steps": [
            "Apply butter on one side and green chutney on the other side of each bread slice.",
            "Layer mashed potato, onion rings, tomato slices, and cucumber slices.",
            "Sprinkle salt, pepper, and chaat masala.",
            "Cover with second bread slice, press gently.",
            "Toast on a sandwich maker or tawa until golden and crispy on both sides.",
            "Cut diagonally and serve hot with ketchup."
        ]
    },
    "aloo-paratha-dahi": {
        "calories": 420,
        "protein": 10,
        "diabetic_score": 2,
        "ingredients": [
            "2 cups whole wheat flour",
            "2 large potatoes, boiled and mashed",
            "2 green chillies, finely chopped",
            "1 tsp cumin powder",
            "1/2 tsp red chilli powder",
            "1/2 tsp amchur (dry mango powder)",
            "Fresh coriander, chopped",
            "Ghee for cooking",
            "Salt to taste",
            "1 cup fresh curd"
        ],
        "steps": [
            "Knead wheat flour with water and salt into a soft dough. Rest for 15 minutes.",
            "Mix mashed potato with green chillies, cumin powder, red chilli, amchur, coriander, and salt.",
            "Divide dough into balls. Roll one ball, place potato filling in center, seal and roll gently.",
            "Cook on hot tawa with ghee on both sides until golden brown spots appear.",
            "Repeat for remaining parathas.",
            "Serve hot with fresh curd and pickle."
        ]
    },
    "tomato-cucumber-sandwich": {
        "calories": 290,
        "protein": 8,
        "diabetic_score": 3,
        "ingredients": [
            "4 slices bread",
            "1 large tomato, sliced",
            "1 cucumber, sliced",
            "2 cheese slices",
            "1 tbsp butter",
            "Salt, pepper, oregano to taste"
        ],
        "steps": [
            "Butter the bread slices on one side.",
            "Layer tomato slices, cucumber slices, and cheese on the bread.",
            "Sprinkle salt, pepper, and oregano.",
            "Close with second slice, toast on tawa or sandwich maker until cheese melts.",
            "Cut and serve hot."
        ]
    },
    "avocado-toast": {
        "calories": 300,
        "protein": 7,
        "diabetic_score": 4,
        "ingredients": [
            "2 slices whole grain bread",
            "1 ripe avocado",
            "1/2 lemon, juiced",
            "1 small tomato, diced",
            "Salt, pepper, red chilli flakes to taste",
            "Optional: pumpkin seeds or sesame seeds"
        ],
        "steps": [
            "Toast the bread slices until golden and crispy.",
            "Mash avocado with lemon juice, salt, and pepper.",
            "Spread mashed avocado generously on toast.",
            "Top with diced tomato and sprinkle chilli flakes and seeds.",
            "Serve immediately."
        ]
    },
    "aloo-parantha": {
        "calories": 380,
        "protein": 8,
        "diabetic_score": 2,
        "ingredients": [
            "2 cups whole wheat flour",
            "2 large potatoes, boiled and mashed",
            "2 green chillies, chopped",
            "1 tsp cumin powder",
            "1/2 tsp garam masala",
            "Fresh coriander, chopped",
            "Ghee for cooking",
            "Salt to taste"
        ],
        "steps": [
            "Knead wheat flour into soft dough with water and salt. Rest 15 minutes.",
            "Mix mashed potato with all spices, chillies, and coriander.",
            "Take a dough ball, roll, stuff with potato mix, seal and roll again gently.",
            "Cook on hot tawa with ghee until golden on both sides.",
            "Serve hot with butter, pickle, or curd."
        ]
    },
    "paneer-parantha": {
        "calories": 400,
        "protein": 14,
        "diabetic_score": 3,
        "ingredients": [
            "2 cups whole wheat flour",
            "200g paneer, grated",
            "1 green chilli, chopped",
            "1/2 tsp cumin powder",
            "1/4 tsp garam masala",
            "Fresh coriander, chopped",
            "Ghee for cooking",
            "Salt to taste"
        ],
        "steps": [
            "Knead flour with water and salt into soft dough. Rest 15 minutes.",
            "Mix grated paneer with spices, chilli, coriander, and salt.",
            "Roll dough ball, place paneer filling, seal edges and roll gently.",
            "Cook on hot tawa with ghee until golden brown on both sides.",
            "Serve hot with curd or pickle."
        ]
    },
    "healthy-veggie-burger": {
        "calories": 350,
        "protein": 10,
        "diabetic_score": 3,
        "ingredients": [
            "2 burger buns",
            "2 medium potatoes, boiled and mashed",
            "1/4 cup green peas, mashed",
            "1/4 cup breadcrumbs",
            "1 tsp ginger-garlic paste",
            "1 tsp garam masala",
            "Lettuce, tomato, onion slices",
            "2 tbsp mayonnaise or green chutney",
            "Oil for shallow frying",
            "Salt to taste"
        ],
        "steps": [
            "Mix mashed potato, peas, breadcrumbs, ginger-garlic paste, garam masala, and salt.",
            "Shape into round patties. Shallow fry until golden and crispy on both sides.",
            "Slice buns, toast lightly on tawa.",
            "Spread mayo or green chutney on buns.",
            "Place patty, add lettuce, tomato, and onion slices.",
            "Close bun and serve with ketchup."
        ]
    },
    "bread-pizza": {
        "calories": 320,
        "protein": 10,
        "diabetic_score": 2,
        "ingredients": [
            "4 bread slices",
            "3 tbsp pizza sauce or tomato ketchup",
            "1/2 cup grated mozzarella cheese",
            "1 small capsicum, diced",
            "1 small onion, diced",
            "1 small tomato, diced",
            "Oregano, chilli flakes",
            "1 tbsp butter"
        ],
        "steps": [
            "Apply butter on one side of bread, pizza sauce on the other.",
            "Top the sauce side with diced vegetables and grated cheese.",
            "Sprinkle oregano and chilli flakes.",
            "Place on tawa, cover with lid and cook on low heat for 5 minutes until cheese melts.",
            "Alternatively, bake in oven at 180°C for 8-10 minutes.",
            "Serve hot."
        ]
    },
    "uttapam": {
        "calories": 250,
        "protein": 7,
        "diabetic_score": 4,
        "ingredients": [
            "2 cups dosa batter",
            "1 small onion, finely chopped",
            "1 small tomato, finely chopped",
            "2 green chillies, chopped",
            "1/4 cup capsicum, diced",
            "Fresh coriander, chopped",
            "Oil for cooking",
            "Salt to taste",
            "Coconut chutney for serving"
        ],
        "steps": [
            "Add salt to dosa batter and mix well. Batter should be thick (thicker than dosa batter).",
            "Heat tawa, spread batter in a thick circle (not thin like dosa).",
            "Immediately top with onion, tomato, capsicum, chillies, and coriander. Press gently.",
            "Drizzle oil around edges, cover and cook on medium heat for 3-4 minutes.",
            "Flip carefully, cook other side for 2 minutes.",
            "Serve hot with coconut chutney."
        ]
    },
    "seviyan": {
        "calories": 220,
        "protein": 5,
        "diabetic_score": 3,
        "ingredients": [
            "1.5 cups thin vermicelli (seviyan)",
            "1 small onion, sliced",
            "1 small carrot, diced",
            "1/4 cup green peas",
            "1/4 cup peanuts",
            "1 tsp mustard seeds",
            "8-10 curry leaves",
            "2 green chillies",
            "2 tbsp oil",
            "2 cups water",
            "Salt and lemon juice to taste"
        ],
        "steps": [
            "Dry roast vermicelli on low heat for 2-3 minutes until light golden. Set aside.",
            "Heat oil, add mustard seeds. When they splutter, add peanuts, curry leaves, and green chillies.",
            "Add onion, saute until soft. Add carrot and peas, cook for 2 minutes.",
            "Add water and salt, bring to a boil.",
            "Add roasted vermicelli, stir gently. Cover and cook on low for 3-4 minutes until water is absorbed.",
            "Add lemon juice, fluff with fork and serve hot."
        ]
    },
    "jeera-rice-aloo-tamatar": {
        "calories": 380,
        "protein": 7,
        "diabetic_score": 2,
        "ingredients": [
            "1 cup basmati rice",
            "1 tsp cumin seeds (jeera)",
            "1 tbsp ghee",
            "2 medium potatoes, cubed",
            "2 tomatoes, pureed",
            "1 tsp ginger-garlic paste",
            "1/2 tsp turmeric, 1 tsp red chilli powder",
            "1 tsp cumin-coriander powder",
            "Salt to taste",
            "Fresh coriander for garnish"
        ],
        "steps": [
            "Wash and soak rice for 20 minutes. Heat ghee, add cumin seeds. Add rice, stir, add 2 cups water and salt. Cook until done.",
            "For aloo tamatar: Heat oil, add cumin seeds and ginger-garlic paste.",
            "Add tomato puree, turmeric, red chilli, and cumin-coriander powder. Cook until oil separates.",
            "Add potato cubes and 1/2 cup water. Cover and cook until potatoes are soft (10-12 minutes).",
            "Garnish with fresh coriander.",
            "Serve jeera rice with aloo tamatar curry."
        ]
    },
    "dal-tadka-jeera-rice-bhindi-fry": {
        "calories": 420,
        "protein": 14,
        "diabetic_score": 3,
        "ingredients": [
            "1/2 cup toor dal",
            "1 cup basmati rice, 1 tsp cumin seeds, 1 tbsp ghee",
            "200g bhindi (okra), chopped",
            "1 onion, 2 tomatoes, 1 tsp ginger-garlic paste",
            "1/2 tsp turmeric, 1 tsp red chilli powder",
            "For tadka: ghee, cumin, garlic, dry red chilli, hing",
            "Salt to taste",
            "Fresh coriander"
        ],
        "steps": [
            "Pressure cook dal with turmeric and salt (3 whistles). Mash well.",
            "For tadka: Heat ghee, add cumin, garlic, dry red chilli, hing. Pour over dal, simmer 5 minutes.",
            "Cook jeera rice: Heat ghee, add cumin, then rice and water. Cook until fluffy.",
            "For bhindi fry: Heat oil, add chopped bhindi. Cook on high without stirring for 5 minutes until crispy.",
            "Add salt, red chilli powder, amchur. Toss and cook 2 more minutes.",
            "Serve dal tadka and bhindi fry with jeera rice."
        ]
    },
    "chole-plain-rice": {
        "calories": 410,
        "protein": 12,
        "diabetic_score": 2,
        "ingredients": [
            "1 cup kabuli chana (chickpeas), soaked overnight",
            "1 cup basmati rice",
            "2 onions, 2 tomatoes, 1 tbsp ginger-garlic paste",
            "2 tbsp chole masala",
            "1 tsp cumin seeds",
            "1 bay leaf, 2 cardamom",
            "2 tbsp oil",
            "1 tea bag (for dark color)",
            "Salt to taste"
        ],
        "steps": [
            "Pressure cook soaked chickpeas with tea bag and salt (5-6 whistles). Drain, discard tea bag.",
            "Cook plain basmati rice separately.",
            "Heat oil, add cumin, bay leaf, cardamom. Add onion, cook until golden.",
            "Add ginger-garlic paste, cook 1 minute. Add tomatoes, cook until mushy.",
            "Add chole masala, turmeric, red chilli powder. Add cooked chickpeas and 1 cup water.",
            "Simmer for 15-20 minutes until gravy thickens. Serve with rice."
        ]
    },
    "vegetable-pulao-boondi-raita": {
        "calories": 370,
        "protein": 8,
        "diabetic_score": 2,
        "ingredients": [
            "1 cup basmati rice, soaked",
            "1 carrot, 1/4 cup peas, 1/4 cup beans, diced",
            "1 onion, sliced",
            "Whole spices: bay leaf, cinnamon, cardamom, cloves",
            "1 tsp ginger-garlic paste",
            "2 tbsp ghee",
            "For raita: 1 cup curd, 2 tbsp boondi, cumin powder, salt"
        ],
        "steps": [
            "Heat ghee, add whole spices. Add sliced onion, cook until golden.",
            "Add ginger-garlic paste, then all vegetables. Saute 2 minutes.",
            "Add soaked rice, stir gently. Add 2 cups water and salt.",
            "Cover and cook on low heat until rice is done (12-15 minutes).",
            "For raita: Soak boondi in water for 5 minutes, squeeze. Mix with curd, cumin powder, and salt.",
            "Fluff pulao with fork, serve with boondi raita."
        ]
    },
    "lauki-chana-dal-phulka": {
        "calories": 340,
        "protein": 13,
        "diabetic_score": 4,
        "ingredients": [
            "1/2 cup chana dal",
            "1 medium lauki (bottle gourd), peeled and diced",
            "1 onion, 1 tomato, 1 tsp ginger-garlic paste",
            "1/2 tsp turmeric, 1 tsp red chilli powder",
            "1 tsp cumin seeds",
            "2 cups whole wheat flour for phulka",
            "Salt to taste",
            "Fresh coriander, ghee"
        ],
        "steps": [
            "Pressure cook chana dal and lauki together with turmeric and salt (3 whistles).",
            "Heat oil, add cumin seeds, onion, and ginger-garlic paste. Cook until golden.",
            "Add tomato, red chilli powder. Cook until soft.",
            "Add cooked dal-lauki mixture, simmer for 10 minutes.",
            "For phulka: Knead flour into soft dough. Roll thin circles, cook on tawa, puff on direct flame.",
            "Serve hot dal with phulka and a touch of ghee."
        ]
    },
    "mix-veg-curry-paratha": {
        "calories": 400,
        "protein": 10,
        "diabetic_score": 3,
        "ingredients": [
            "1 cup mixed vegetables (potato, peas, carrot, beans), diced",
            "1 onion, 1 tomato",
            "1 tsp ginger-garlic paste",
            "1/2 tsp turmeric, 1 tsp red chilli, 1 tsp garam masala",
            "2 cups whole wheat flour",
            "Ghee for cooking paratha",
            "Salt to taste",
            "Fresh coriander"
        ],
        "steps": [
            "Heat oil, add cumin, onion, ginger-garlic paste. Cook until golden.",
            "Add tomato and spices, cook until oil separates.",
            "Add diced vegetables and 1/2 cup water. Cover and cook until vegetables are tender.",
            "Garnish with coriander.",
            "For paratha: Knead dough, roll, apply ghee, fold, roll again. Cook with ghee on tawa.",
            "Serve hot curry with layered paratha."
        ]
    },
    "paneer-bhurji-paratha": {
        "calories": 430,
        "protein": 16,
        "diabetic_score": 3,
        "ingredients": [
            "200g paneer, crumbled",
            "1 onion, finely chopped",
            "1 tomato, chopped",
            "2 green chillies, chopped",
            "1/2 tsp turmeric, 1 tsp cumin powder",
            "2 cups whole wheat flour for paratha",
            "Ghee, butter",
            "Salt to taste",
            "Fresh coriander"
        ],
        "steps": [
            "Heat butter, add cumin seeds and green chillies.",
            "Add onion, cook until soft. Add tomato, cook until mushy.",
            "Add turmeric, cumin powder, salt. Add crumbled paneer.",
            "Cook for 3-4 minutes on medium heat. Garnish with coriander.",
            "Make parathas: Knead dough, roll and cook with ghee on tawa.",
            "Serve paneer bhurji with hot parathas."
        ]
    },
    "ghiya-tomato-curry-rice": {
        "calories": 360,
        "protein": 8,
        "diabetic_score": 3,
        "ingredients": [
            "1 medium ghiya (bottle gourd), peeled and diced",
            "2 tomatoes, pureed",
            "1 tsp ginger-garlic paste",
            "1/2 tsp turmeric, 1 tsp red chilli powder",
            "1 tsp cumin seeds",
            "1 cup basmati rice",
            "2 tbsp oil",
            "Salt to taste"
        ],
        "steps": [
            "Heat oil, add cumin seeds and ginger-garlic paste.",
            "Add tomato puree, turmeric, and red chilli powder. Cook until oil separates.",
            "Add diced ghiya, salt, and 1/2 cup water. Cover and cook until soft (10-12 minutes).",
            "Cook basmati rice separately.",
            "Serve ghiya tomato curry with steamed rice."
        ]
    },
    "veg-roll-paneer-mix-veg-green-chutney": {
        "calories": 360,
        "protein": 12,
        "diabetic_score": 3,
        "ingredients": [
            "2 large rotis or tortillas",
            "150g paneer, cut into strips",
            "1/2 cup mixed vegetables (capsicum, onion, cabbage), sliced",
            "1 tsp pav bhaji masala",
            "2 tbsp green chutney (mint-coriander)",
            "1 tbsp oil or butter",
            "Salt and chaat masala to taste"
        ],
        "steps": [
            "Heat oil, saute paneer strips until lightly golden. Season with salt and pav bhaji masala. Set aside.",
            "In same pan, stir-fry sliced vegetables for 2-3 minutes. Keep slightly crunchy.",
            "Warm rotis on tawa.",
            "Spread green chutney on roti, layer with paneer and vegetables.",
            "Sprinkle chaat masala, roll tightly and wrap in foil.",
            "Cut in half and serve."
        ]
    },
    "idli-sambar-coconut-chutney": {
        "calories": 250,
        "protein": 9,
        "diabetic_score": 4,
        "ingredients": [
            "2 cups idli batter",
            "For Sambar: 1/2 cup toor dal, mixed vegetables, 1 tbsp sambar powder, tamarind",
            "For Chutney: 1/2 cup grated coconut, 2 green chillies, 1 tbsp chana dal",
            "Mustard seeds, curry leaves for tempering",
            "Salt to taste"
        ],
        "steps": [
            "Steam idli batter in greased moulds for 10-12 minutes.",
            "Cook toor dal in pressure cooker. Prepare tamarind extract.",
            "Cook vegetables in tamarind water with sambar powder. Add dal, simmer.",
            "Temper with mustard seeds, curry leaves, dry red chilli.",
            "Blend coconut chutney ingredients with water. Temper with mustard seeds.",
            "Serve 4 idlis with sambar and coconut chutney."
        ]
    },
    "chole-kaddu-sabzi-puri": {
        "calories": 480,
        "protein": 12,
        "diabetic_score": 1,
        "ingredients": [
            "1 cup chickpeas, soaked overnight",
            "200g kaddu (pumpkin), diced",
            "1 cup whole wheat flour for puri",
            "2 onions, 2 tomatoes",
            "2 tbsp chole masala",
            "1/2 tsp turmeric, jaggery",
            "Oil for deep frying puris",
            "Salt to taste"
        ],
        "steps": [
            "Pressure cook chickpeas (5-6 whistles). Make chole curry with onion-tomato masala.",
            "For kaddu sabzi: Cook diced pumpkin with turmeric, salt, and a pinch of jaggery until soft and slightly sweet.",
            "For puri: Knead wheat flour with salt and oil into stiff dough. Roll small circles.",
            "Deep fry puris in hot oil until puffed and golden.",
            "Serve chole, kaddu sabzi, and hot puris together."
        ]
    },
    "pav-bhaji-jain-style": {
        "calories": 400,
        "protein": 9,
        "diabetic_score": 2,
        "ingredients": [
            "4 pav buns",
            "3 medium potatoes, boiled and mashed",
            "1/2 cup green peas",
            "1 capsicum, finely chopped",
            "2 tomatoes, pureed",
            "3 tbsp pav bhaji masala",
            "3 tbsp butter",
            "Salt, lemon juice to taste",
            "Chopped onion and coriander for garnish"
        ],
        "steps": [
            "Boil and mash potatoes. Boil peas separately.",
            "Heat butter, add capsicum and cook for 2 minutes.",
            "Add tomato puree and pav bhaji masala. Cook until oil separates.",
            "Add mashed potato and peas. Mix well, add water to desired consistency.",
            "Mash everything together, simmer for 10 minutes. Add lemon juice.",
            "Toast pav buns with butter on tawa. Serve bhaji garnished with onion, coriander, and lemon."
        ]
    },
    "veg-fried-rice-paneer-manchurian-gravy": {
        "calories": 450,
        "protein": 14,
        "diabetic_score": 2,
        "ingredients": [
            "1 cup basmati rice, cooked and cooled",
            "200g paneer, cubed",
            "1 cup mixed vegetables, diced fine",
            "2 tbsp soy sauce, 1 tbsp chilli sauce",
            "1 tbsp cornflour",
            "2 tbsp maida (for manchurian batter)",
            "Spring onions, garlic, ginger",
            "2 tbsp oil",
            "Salt and pepper to taste"
        ],
        "steps": [
            "Fried rice: Heat oil, add chopped garlic and vegetables. Stir-fry on high heat 2-3 minutes.",
            "Add cold cooked rice, soy sauce, salt, pepper. Toss well on high flame. Garnish with spring onions.",
            "Manchurian balls: Mix paneer with cornflour, maida, salt. Shape into balls, deep fry until golden.",
            "For gravy: Saute ginger-garlic, add soy sauce, chilli sauce, 1 cup water, cornflour slurry.",
            "Add fried paneer balls to gravy, simmer 2 minutes.",
            "Serve fried rice with paneer manchurian gravy."
        ]
    },
    "veggie-burger-potato-wedges": {
        "calories": 420,
        "protein": 9,
        "diabetic_score": 2,
        "ingredients": [
            "2 burger buns",
            "2 potatoes (1 for patty, 1 for wedges)",
            "1/4 cup breadcrumbs, 1/4 cup mixed vegetables",
            "Lettuce, tomato, onion slices",
            "2 tbsp mayo or chutney",
            "1 tsp pav bhaji masala",
            "Oil for frying",
            "Salt, pepper, paprika"
        ],
        "steps": [
            "Wedges: Cut potato into wedges, toss with oil, salt, pepper, paprika. Bake at 200°C for 25 minutes or fry.",
            "Patty: Mix mashed potato with veggies, breadcrumbs, masala. Shape and shallow fry until crispy.",
            "Toast buns with butter.",
            "Assemble: bun + mayo + lettuce + patty + tomato + onion + bun.",
            "Serve with crispy potato wedges and ketchup."
        ]
    },
    "rajma-rice": {
        "calories": 420,
        "protein": 14,
        "diabetic_score": 2,
        "ingredients": [
            "1 cup rajma (kidney beans), soaked overnight",
            "1 cup basmati rice",
            "2 onions, 2 tomatoes",
            "1 tbsp ginger-garlic paste",
            "2 tsp rajma masala or garam masala",
            "1 tsp cumin seeds",
            "2 tbsp oil",
            "Salt to taste",
            "Fresh coriander, butter"
        ],
        "steps": [
            "Pressure cook soaked rajma with salt (6-7 whistles until very soft).",
            "Heat oil, add cumin, onions. Cook until golden. Add ginger-garlic paste.",
            "Add tomatoes, cook until mushy. Add rajma masala, turmeric, red chilli.",
            "Add cooked rajma with its water. Simmer for 20 minutes until gravy is thick and creamy.",
            "Cook basmati rice separately.",
            "Serve rajma topped with butter and coriander alongside rice."
        ]
    },
    "kadhi-jeera-rice": {
        "calories": 350,
        "protein": 10,
        "diabetic_score": 3,
        "ingredients": [
            "1 cup curd (yogurt)",
            "2 tbsp besan (gram flour)",
            "1 cup basmati rice, 1 tsp cumin seeds, 1 tbsp ghee",
            "For pakodi: 1/2 cup besan, 1 onion chopped, salt",
            "1/2 tsp turmeric, 1/2 tsp red chilli",
            "For tadka: ghee, cumin, mustard, curry leaves, dry red chilli, hing",
            "Salt to taste"
        ],
        "steps": [
            "Whisk curd with besan, turmeric, salt, and 3 cups water until smooth.",
            "Boil this mixture on medium heat, stirring continuously to prevent lumps. Simmer 20 minutes.",
            "For pakodi: Mix besan, onion, salt. Drop small spoonfuls into hot oil, fry until golden. Add to kadhi.",
            "For tadka: Heat ghee, add all tempering ingredients. Pour over kadhi.",
            "Cook jeera rice: Heat ghee, add cumin seeds, then rice and water.",
            "Serve hot kadhi over jeera rice."
        ]
    },
    "tawa-pulao-curd": {
        "calories": 380,
        "protein": 8,
        "diabetic_score": 2,
        "ingredients": [
            "2 cups cooked basmati rice",
            "1 onion, 1 capsicum, 1 tomato, chopped",
            "1/4 cup peas",
            "2 tbsp pav bhaji masala",
            "2 tbsp butter",
            "1 tbsp lemon juice",
            "1 cup fresh curd",
            "Salt to taste",
            "Fresh coriander"
        ],
        "steps": [
            "Heat butter on tawa, add chopped onion and capsicum. Saute on high heat.",
            "Add peas and tomato, cook for 2 minutes.",
            "Add pav bhaji masala and salt. Mix well.",
            "Add cooked rice, toss everything together on high heat for 3-4 minutes.",
            "Add lemon juice, garnish with coriander.",
            "Serve tawa pulao hot with a bowl of fresh curd."
        ]
    },
    "aloo-gobi-paratha": {
        "calories": 390,
        "protein": 9,
        "diabetic_score": 3,
        "ingredients": [
            "1 medium cauliflower, cut into florets",
            "2 medium potatoes, diced",
            "1 onion, 1 tomato",
            "1 tsp cumin seeds, 1/2 tsp turmeric",
            "1 tsp garam masala, 1 tsp red chilli powder",
            "2 cups whole wheat flour for paratha",
            "Ghee, salt to taste"
        ],
        "steps": [
            "Heat oil, add cumin seeds and chopped onion. Cook until golden.",
            "Add potatoes and cauliflower, turmeric, salt. Cover and cook on low for 12-15 minutes.",
            "Add tomato, red chilli, garam masala. Cook until dry and vegetables are tender.",
            "For paratha: Knead dough, roll, apply ghee, fold and roll again. Cook on tawa with ghee.",
            "Serve aloo gobi with hot parathas."
        ]
    },
    "veg-biryani-raita": {
        "calories": 430,
        "protein": 10,
        "diabetic_score": 2,
        "ingredients": [
            "1 cup basmati rice, soaked",
            "1 cup mixed vegetables (beans, carrot, peas, potato)",
            "1 large onion, sliced and fried golden",
            "1 cup curd, 1 tsp biryani masala",
            "Whole spices: bay leaf, cinnamon, cardamom, star anise",
            "Saffron soaked in warm milk",
            "Ghee, mint, coriander leaves",
            "For raita: curd, cucumber, cumin powder"
        ],
        "steps": [
            "Marinate vegetables in curd, biryani masala, salt for 15 minutes.",
            "Par-boil rice with whole spices until 70% done. Drain.",
            "In heavy pot, layer: ghee → fried onions → marinated vegetables → rice → saffron milk → mint → coriander.",
            "Seal with tight lid (use dough if needed). Cook on very low heat for 20-25 minutes (dum).",
            "For raita: Mix curd with grated cucumber, cumin powder, salt.",
            "Open biryani, gently mix. Serve with raita."
        ]
    },
    "paneer-butter-masala-naan": {
        "calories": 500,
        "protein": 16,
        "diabetic_score": 2,
        "ingredients": [
            "250g paneer, cubed",
            "2 onions, 2 tomatoes, 10 cashews",
            "1 tbsp ginger-garlic paste",
            "3 tbsp butter, 2 tbsp cream",
            "1 tsp garam masala, 1 tsp red chilli powder",
            "1 tsp kasuri methi",
            "For naan: 2 cups maida, 1/2 cup curd, 1 tsp sugar, 1/2 tsp baking soda",
            "Salt to taste"
        ],
        "steps": [
            "Saute onions, tomatoes, cashews in butter. Cool and blend into smooth paste.",
            "Heat butter, add ginger-garlic paste. Add the blended paste, cook until oil separates.",
            "Add red chilli, garam masala, salt. Add 1/2 cup water, simmer.",
            "Add paneer cubes, cream, kasuri methi. Cook 5 minutes.",
            "For naan: Knead maida with curd, sugar, baking soda, salt. Rest 2 hours. Roll and cook on tawa or tandoor.",
            "Serve paneer butter masala with hot buttered naan."
        ]
    },
    "veg-pulao-boondi-raita": {
        "calories": 370,
        "protein": 8,
        "diabetic_score": 2,
        "ingredients": [
            "1 cup basmati rice",
            "1 cup mixed vegetables",
            "1 onion, whole spices",
            "1 tbsp ghee",
            "For raita: 1 cup curd, 2 tbsp boondi, cumin, salt"
        ],
        "steps": [
            "Heat ghee, add whole spices and sliced onion. Cook until golden.",
            "Add vegetables, saute 2 minutes. Add soaked rice and water.",
            "Cook on low heat until rice is done.",
            "Soak boondi, squeeze, mix with curd and cumin.",
            "Serve pulao with boondi raita."
        ]
    },
    "dum-aloo-jeera-rice": {
        "calories": 400,
        "protein": 8,
        "diabetic_score": 2,
        "ingredients": [
            "8-10 baby potatoes, boiled and peeled",
            "1 cup curd, 2 onions, 2 tomatoes",
            "1 tsp ginger-garlic paste",
            "1 tsp garam masala, 1/2 tsp turmeric, 1 tsp red chilli",
            "1 cup basmati rice, 1 tsp cumin, 1 tbsp ghee",
            "2 tbsp oil",
            "Salt to taste"
        ],
        "steps": [
            "Prick boiled potatoes with fork. Shallow fry until golden. Set aside.",
            "In same oil, add cumin, onion paste, ginger-garlic. Cook until golden.",
            "Add tomato puree, spices. Cook until oil separates.",
            "Add whisked curd slowly, stir. Add fried potatoes and 1 cup water.",
            "Cover and simmer on low heat (dum) for 15-20 minutes.",
            "Cook jeera rice. Serve dum aloo with rice."
        ]
    },
    "moong-dal-khichdi-ghee-curd": {
        "calories": 340,
        "protein": 12,
        "diabetic_score": 4,
        "ingredients": [
            "1/2 cup rice",
            "1/2 cup moong dal (split green gram)",
            "1/2 tsp turmeric",
            "1 tsp cumin seeds",
            "2 tbsp ghee",
            "1 cup fresh curd",
            "Salt to taste",
            "Pickle for serving"
        ],
        "steps": [
            "Wash rice and moong dal together. Soak for 15 minutes.",
            "Pressure cook with turmeric, salt, and 3 cups water (3 whistles).",
            "Heat ghee, add cumin seeds. Pour this tadka over the khichdi.",
            "Mix well — consistency should be soft and mushy.",
            "Serve hot with generous ghee on top, curd on the side, and pickle."
        ]
    },
    "veg-manchurian-fried-rice": {
        "calories": 430,
        "protein": 9,
        "diabetic_score": 2,
        "ingredients": [
            "1 cup basmati rice, cooked and cooled",
            "1 cup mixed vegetables (cabbage, carrot, beans), grated",
            "3 tbsp cornflour, 2 tbsp maida",
            "2 tbsp soy sauce, 1 tbsp chilli sauce",
            "Spring onions, garlic, ginger",
            "Oil for frying",
            "Salt and pepper"
        ],
        "steps": [
            "Manchurian: Mix grated vegetables with cornflour, maida, salt. Shape into balls, deep fry.",
            "For gravy: Saute ginger-garlic, add sauces, water, cornflour slurry. Simmer.",
            "Add fried balls to gravy just before serving.",
            "Fried rice: Heat oil, add garlic and chopped vegetables. Stir-fry on high heat.",
            "Add cold rice, soy sauce, salt, pepper. Toss well.",
            "Serve fried rice with manchurian gravy."
        ]
    },
    "palak-paneer-phulka": {
        "calories": 380,
        "protein": 15,
        "diabetic_score": 4,
        "ingredients": [
            "250g paneer, cubed",
            "2 large bunches spinach (palak), blanched",
            "1 onion, 2 green chillies, 1 tsp ginger-garlic paste",
            "1/2 tsp cumin seeds, 1/2 tsp garam masala",
            "2 tbsp cream or butter",
            "2 cups whole wheat flour for phulka",
            "Salt to taste"
        ],
        "steps": [
            "Blanch spinach in boiling water for 2 minutes. Transfer to ice water. Blend into smooth paste.",
            "Heat butter, add cumin, onion, ginger-garlic paste. Cook until soft.",
            "Add spinach puree, garam masala, salt. Cook for 5 minutes.",
            "Add paneer cubes and cream. Simmer 3-4 minutes.",
            "Make phulka: Roll thin rotis, cook on tawa, puff on direct flame.",
            "Serve palak paneer with hot phulka."
        ]
    },
    "lauki-kofta-curry-jeera-rice": {
        "calories": 410,
        "protein": 11,
        "diabetic_score": 3,
        "ingredients": [
            "1 medium lauki, grated",
            "1/2 cup besan, 1 tsp cornflour",
            "1 onion, 2 tomatoes for gravy",
            "1 tsp ginger-garlic paste",
            "1 tsp garam masala, 1/2 tsp turmeric",
            "1 cup basmati rice, 1 tsp cumin, ghee",
            "Oil for frying koftas",
            "Salt to taste"
        ],
        "steps": [
            "Squeeze water from grated lauki. Mix with besan, cornflour, salt, spices. Shape into small balls.",
            "Deep fry kofta balls until golden. Set aside.",
            "For gravy: Blend onion-tomato. Cook in oil with spices until thick.",
            "Add water to adjust consistency. Simmer for 10 minutes.",
            "Add koftas to gravy just before serving (they get soggy if left long).",
            "Cook jeera rice. Serve kofta curry with rice."
        ]
    },
    "masala-paratha-dahi-pickle": {
        "calories": 370,
        "protein": 9,
        "diabetic_score": 3,
        "ingredients": [
            "2 cups whole wheat flour",
            "1 tsp red chilli powder, 1 tsp cumin powder",
            "1/2 tsp ajwain (carom seeds)",
            "Fresh coriander, green chillies",
            "Ghee for cooking",
            "1 cup fresh curd",
            "Pickle (mango/lime)",
            "Salt to taste"
        ],
        "steps": [
            "Mix flour with all spices, chopped coriander, green chillies, and salt.",
            "Knead into soft dough with water. Rest for 15 minutes.",
            "Roll into circles, cook on hot tawa with ghee until golden on both sides.",
            "Serve with fresh curd and pickle."
        ]
    },
    "aloo-paratha-sabzi": {
        "calories": 400,
        "protein": 9,
        "diabetic_score": 2,
        "ingredients": [
            "2 cups whole wheat flour",
            "3 potatoes, boiled and mashed",
            "For stuffing: green chillies, cumin, amchur, coriander",
            "For sabzi: 2 potatoes cubed, turmeric, red chilli, cumin seeds",
            "Ghee for cooking",
            "Salt to taste"
        ],
        "steps": [
            "Make aloo paratha: Stuff rolled dough with spiced mashed potato. Roll and cook with ghee.",
            "For aloo sabzi: Heat oil, add cumin seeds and cubed potatoes.",
            "Add turmeric, red chilli, salt. Cook covered until potatoes are soft.",
            "Add amchur or lemon juice at the end.",
            "Serve parathas with dry aloo sabzi."
        ]
    },
    "dalia-upma-tomato-soup": {
        "calories": 280,
        "protein": 9,
        "diabetic_score": 5,
        "ingredients": [
            "1 cup broken wheat (dalia)",
            "1 onion, 1 carrot, 1/4 cup peas",
            "1 tsp mustard seeds, curry leaves",
            "For soup: 4 tomatoes, 1 onion, garlic, basil",
            "1 tbsp butter",
            "Salt, pepper to taste"
        ],
        "steps": [
            "Dry roast dalia for 3-4 minutes. Set aside.",
            "Heat oil, add mustard seeds, curry leaves, onion, vegetables. Saute.",
            "Add 2.5 cups water and salt. When it boils, add dalia. Cook covered on low for 12-15 minutes.",
            "For soup: Boil tomatoes and onion. Blend smooth. Strain.",
            "Heat butter, add tomato mixture, salt, pepper. Simmer 5 minutes.",
            "Serve dalia upma alongside hot tomato soup."
        ]
    },
    "chole-paratha": {
        "calories": 420,
        "protein": 13,
        "diabetic_score": 2,
        "ingredients": [
            "1 cup chickpeas, soaked overnight",
            "2 onions, 2 tomatoes",
            "2 tbsp chole masala, 1 tsp ginger-garlic paste",
            "2 cups whole wheat flour for paratha",
            "Ghee for cooking",
            "Salt, coriander, lemon"
        ],
        "steps": [
            "Pressure cook chickpeas (5-6 whistles).",
            "Make masala: Cook onions, add tomatoes and spices. Add chickpeas and water.",
            "Simmer 15-20 minutes until thick.",
            "Make parathas with ghee on tawa.",
            "Serve chole with hot parathas, onion rings, and lemon."
        ]
    },
    "pav-bhaji": {
        "calories": 400,
        "protein": 9,
        "diabetic_score": 2,
        "ingredients": [
            "4 pav buns",
            "3 potatoes, 1 cup cauliflower, 1/2 cup peas",
            "2 onions, 3 tomatoes, 1 capsicum",
            "3 tbsp pav bhaji masala",
            "3 tbsp butter",
            "Lemon, chopped onion, coriander for garnish"
        ],
        "steps": [
            "Boil potatoes, cauliflower, and peas. Mash well.",
            "Heat butter, add chopped onion and capsicum. Cook until soft.",
            "Add tomatoes and pav bhaji masala. Cook until mushy.",
            "Add mashed vegetables, water. Mash and simmer for 15 minutes.",
            "Toast pav with butter on tawa.",
            "Serve bhaji with butter, lemon, onion, and coriander alongside toasted pav."
        ]
    },
    "dal-fry-jeera-rice-salad": {
        "calories": 380,
        "protein": 13,
        "diabetic_score": 3,
        "ingredients": [
            "1/2 cup toor dal",
            "1 cup basmati rice, cumin, ghee",
            "1 onion, 2 tomatoes, ginger-garlic paste",
            "1/2 tsp turmeric, 1 tsp red chilli",
            "For tadka: ghee, cumin, garlic, dry red chilli, hing",
            "For salad: cucumber, tomato, onion, lemon, salt"
        ],
        "steps": [
            "Pressure cook dal with turmeric and salt. Mash well.",
            "Make tadka: Heat ghee, add cumin, garlic, dry chilli, hing. Add onion, tomato. Cook and pour over dal.",
            "Simmer dal for 10 minutes.",
            "Cook jeera rice with ghee and cumin.",
            "Make fresh salad: Slice cucumber, tomato, onion. Add salt and lemon juice.",
            "Serve dal fry with jeera rice and salad."
        ]
    },
    "veggie-pizza-homemade-tawa": {
        "calories": 380,
        "protein": 12,
        "diabetic_score": 2,
        "ingredients": [
            "For dough: 1 cup maida, 1/2 cup wheat flour, 1 tsp yeast, 1 tsp sugar",
            "3 tbsp pizza sauce",
            "1 cup grated mozzarella",
            "1 capsicum, 1 onion, 1 tomato, olives",
            "Oregano, chilli flakes",
            "1 tbsp olive oil"
        ],
        "steps": [
            "Dissolve yeast and sugar in warm water. Mix with flour, salt, oil. Knead soft dough. Rest 1 hour.",
            "Roll dough into circle. Place on heated tawa.",
            "Cook base on low heat for 3-4 minutes. Flip.",
            "Spread pizza sauce, add vegetables and cheese.",
            "Cover tawa with lid, cook on very low heat for 8-10 minutes until cheese melts.",
            "Sprinkle oregano and chilli flakes. Slice and serve."
        ]
    },
    "vegetable-noodles-manchurian": {
        "calories": 400,
        "protein": 8,
        "diabetic_score": 2,
        "ingredients": [
            "200g noodles (hakka noodles)",
            "1 cup mixed vegetables, grated (for manchurian)",
            "1 cup vegetables, julienned (for noodles)",
            "3 tbsp cornflour, 2 tbsp maida",
            "2 tbsp soy sauce, 1 tbsp chilli sauce, 1 tbsp vinegar",
            "Garlic, ginger, spring onions",
            "Oil for frying"
        ],
        "steps": [
            "Boil noodles, drain, toss with oil. Set aside.",
            "Manchurian: Mix grated vegetables with cornflour, maida. Shape balls, deep fry.",
            "Make sauce: Saute ginger-garlic, add sauces, water, cornflour slurry.",
            "Add fried balls to sauce.",
            "Noodles: Heat oil, add garlic, julienned vegetables. Add noodles and soy sauce. Toss on high heat.",
            "Serve noodles with manchurian."
        ]
    },
    "masala-dosa-coconut-chutney-sambar": {
        "calories": 350,
        "protein": 9,
        "diabetic_score": 3,
        "ingredients": [
            "2 cups dosa batter",
            "For potato masala: 3 potatoes, 1 onion, mustard seeds, turmeric, curry leaves",
            "For chutney: 1/2 cup coconut, 2 green chillies, chana dal",
            "For sambar: toor dal, mixed vegetables, sambar powder, tamarind",
            "Oil for dosa",
            "Salt to taste"
        ],
        "steps": [
            "Potato masala: Boil and mash potatoes. Temper mustard seeds, curry leaves, onion. Add potato, turmeric, salt.",
            "Heat tawa, spread dosa batter thin. Drizzle oil, cook until crispy.",
            "Place potato masala on dosa, fold.",
            "Make coconut chutney and sambar as usual (see idli recipe).",
            "Serve crispy masala dosa with chutney and sambar."
        ]
    },
    "cheese-corn-toast-tomato-soup": {
        "calories": 340,
        "protein": 11,
        "diabetic_score": 3,
        "ingredients": [
            "4 bread slices",
            "1/2 cup sweet corn kernels",
            "1/2 cup grated cheese",
            "1 small capsicum, diced fine",
            "For soup: 4 tomatoes, 1 onion, 2 garlic cloves",
            "1 tbsp butter",
            "Salt, pepper, oregano"
        ],
        "steps": [
            "Mix corn, cheese, capsicum, salt, pepper. Spread on bread slices.",
            "Toast on tawa or in oven until cheese melts and bread is crispy.",
            "For soup: Boil tomatoes, onion, garlic until soft. Blend smooth. Strain.",
            "Heat butter, add tomato mixture, salt, pepper. Simmer 5 minutes.",
            "Sprinkle oregano on toast.",
            "Serve cheese corn toast with hot tomato soup."
        ]
    },
    "paneer-tikka-wrap": {
        "calories": 380,
        "protein": 15,
        "diabetic_score": 3,
        "ingredients": [
            "200g paneer, cubed",
            "2 tortillas or large rotis",
            "1/4 cup curd, 1 tsp tikka masala",
            "1 capsicum, 1 onion, cut into chunks",
            "2 tbsp mint chutney",
            "Lettuce leaves",
            "Lemon juice, chaat masala",
            "Salt to taste"
        ],
        "steps": [
            "Marinate paneer and vegetables in curd, tikka masala, salt, lemon for 30 minutes.",
            "Cook marinated paneer and vegetables on tawa or grill until charred.",
            "Warm tortillas on tawa.",
            "Spread mint chutney on tortilla, add lettuce leaves.",
            "Place grilled paneer tikka and vegetables.",
            "Sprinkle chaat masala, roll tight. Cut in half and serve."
        ]
    }
}

def run_migration():
    meals_collection = db["meals"]
    updated = 0
    not_found = 0
    
    for meal_id, data in MEAL_DATA.items():
        result = meals_collection.update_one(
            {"meal_id": meal_id},
            {"$set": {
                "calories": data["calories"],
                "protein": data["protein"],
                "diabetic_score": data["diabetic_score"],
                "ingredients": data["ingredients"],
                "steps": data["steps"]
            }}
        )
        if result.modified_count > 0:
            updated += 1
            print(f"  Updated: {meal_id} ({data['calories']} kcal, {data['protein']}g protein, diabetic={data['diabetic_score']})")
        elif result.matched_count > 0:
            print(f"  Already up to date: {meal_id}")
        else:
            not_found += 1
            print(f"  NOT FOUND: {meal_id}")
    
    # Also update users collection to ensure profile fields exist
    users_result = meals_collection.database["users"].update_many(
        {"dietary_type": {"$exists": False}},
        {"$set": {
            "dietary_type": "regular",
            "calorie_preference": "any",
            "health_conditions": []
        }}
    )
    print(f"\n  Updated {users_result.modified_count} users with profile fields")
    
    print(f"\nMigration complete: {updated} meals updated, {not_found} not found")
    print(f"Total meals in MEAL_DATA: {len(MEAL_DATA)}")
    
    # Verify
    total_meals = meals_collection.count_documents({})
    with_calories = meals_collection.count_documents({"calories": {"$gt": 0}})
    with_recipe = meals_collection.count_documents({"steps": {"$exists": True, "$ne": []}})
    print(f"\nDB Status: {total_meals} total meals, {with_calories} with calories, {with_recipe} with recipes")

if __name__ == "__main__":
    run_migration()
