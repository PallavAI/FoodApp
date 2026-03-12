# Aaj Khane Main Kya Hai - Product Requirements Document

## Original Problem Statement
Build a food decision app that removes daily meal decision stress. The app focuses on solving the "everyday food decision problem" - the invisible friction that occurs when families/individuals need to decide what to eat.

### Product Philosophy
- Food is meant to nourish the body
- Decision simplicity is meant to nourish the mind
- Emotional ease is meant to nourish relationships
- The app should feel like relief, not technology

## User Persona
**Single Indian individual** who:
- Faces daily "what to cook/eat" decision fatigue
- Wants peaceful, predictable meal suggestions
- Values simplicity over complexity
- Prefers traditional Indian vegetarian meals

## Core Requirements

### Functional
1. **Welcome/Onboarding**: Name + Email entry to personalize experience
2. **Meal Database**: 51 Indian vegetarian meals (Breakfast, Lunch, Dinner)
3. **Recommendation Engine**: Day-of-week based suggestions
4. **Personalization Engine**: Track user preferences from actions
5. **Tinder-style Swipe**: Select meal type → Swipe through options
6. **Meal Library**: Browse all available meals with filters
7. **Meal History**: View past selections by date

### Non-Functional
- Modern, minimal UI (Sukoon theme)
- Calm, supportive design
- Mobile responsive
- Fast load times

## What's Been Implemented ✅

### Authentication
- [x] Name and Email login/registration
- [x] localStorage session persistence
- [x] Case-insensitive email handling
- [x] Welcome back vs new user messages

### Meal Database (51 meals)
- [x] 17 Breakfast meals
- [x] 16 Lunch meals  
- [x] 18 Dinner meals
- [x] All with images, prep time, complexity, cuisine, base type
- [x] "Veg" tag for Jain-safe meals

### Tinder-style Flow
- [x] Meal type selector (Breakfast, Lunch, Dinner)
- [x] Swipeable meal cards (3 options at a time)
- [x] Like/Skip buttons with visual feedback
- [x] Meal Detail Page with full info
- [x] "Keep Browsing" option
- [x] "Make This Today" selection
- [x] "Show More Options" button (2 refreshes max)
- [x] "No More Options" screen

### Home Screen (Today's Plan)
- [x] Shows selected meals under each type
- [x] Green checkmarks on selected meals
- [x] "Today's Plan" summary at bottom
- [x] Can tap to change selections
- [x] Persists selections per day (resets at midnight)

### Day-of-Week Recommendation Engine
- [x] Monday/Tuesday: Simple, easy meals
- [x] Wednesday: Balanced meals
- [x] Thursday: Slight variety
- [x] Friday/Saturday: Fun, elaborate meals
- [x] Sunday: Comfort, family meals
- [x] Context-aware reasons for suggestions

### Personalization Engine (Phase 1 - Action Tracking) ✅
- [x] **SKIP action tracking**: Records when user skips a meal
- [x] **LIKE action tracking**: Records when user likes a meal
- [x] **SELECT action tracking**: Records when user selects a meal
- [x] **User preferences computation**: 
  - Preferred cuisines (weighted by action type)
  - Preferred bases (Rice, Roti, Other)
  - Preferred complexity (Easy, Medium)
  - Liked/Skipped meal lists
- [x] **Scoring weights**: SELECT=3, LIKE=2, SKIP=-1
- [x] **Data captured**: user_email, meal_id, meal_name, meal_type, cuisine, base, complexity, day_of_week, timestamp

### Personalization Engine (Phase 2 - Smart Recommendations) ✅
- [x] **Combined scoring algorithm**: Day-of-Week + User Preferences + Variety Protection
- [x] **Liked meals boosted**: +4 points for previously liked/selected meals
- [x] **Skipped meals penalized**: -3 points for previously skipped meals
- [x] **Cuisine preference bonus**: +1 to +3 based on rank
- [x] **Base preference bonus**: +1 to +2 based on rank
- [x] **Personalized reasons**: "You loved this before!", "Based on your taste for {cuisine}"
- [x] **"For you" badge**: Displayed when user has preference history
- [x] **Sparkle icon**: Visual indicator for personalized recommendations
- [x] **GET /api/meals/personalized endpoint**: Returns sorted meals with scores and reasons

### Meal Variety Protection ✅
- [x] **Recent history tracking**: Checks last 7 days of meal selections
- [x] **Today penalty**: -8 points for meals selected today (avoid repeating same day)
- [x] **1-2 days ago penalty**: -4 points (recently had, suggest variety)
- [x] **3-4 days ago penalty**: -2 points (small variety nudge)
- [x] **5+ days ago**: No penalty (enough variety elapsed)
- [x] **Variety reasons**: "Had this today", "Had this recently"
- [x] **Smart balance**: Even favorite meals get pushed down if eaten recently

### New Dish Discovery ✅
- [x] **New dish boost**: +5 points for dishes added in last 7 days, +3 for 8-14 days
- [x] **"Haven't tried" boost**: +2 points for dishes user has never seen
- [x] **Exploration slot**: Guarantees at least one new/unseen dish in top 3
- [x] **Seen meals tracking**: `POST /api/seen` tracks which meals user has been shown
- [x] **Visual indicators**: 
  - Orange "NEW" badge for new dishes
  - Purple "Try this!" badge for exploration dishes
- [x] **Personalized reasons**: "New this week!", "Recently added", "Haven't tried this yet"
- [x] **has_new_dishes flag**: API response indicates if new dishes exist

### Meal History
- [x] Saves selected meals to history with date
- [x] History page shows past selections grouped by date
- [x] Today/Yesterday labels for recent dates
- [x] Updates existing entry if selecting for same date/meal_type

### Learning Banner (UX) ✅
- [x] **Soft educational banner**: "Every swipe teaches me your taste. The more you use, the better I get!"
- [x] **Shows for first 7 days** only (then auto-hides)
- [x] **Dismissible**: X button to close
- [x] **Persists dismissal**: Uses localStorage to remember user's choice
- [x] **Design**: Soft primary/10 background, sparkle icon, positioned below greeting

### ML Foundation (Infrastructure) ✅
- [x] **Data Models**: UserTasteProfile, MealPopularity, RecommendationLog, MLConfig
- [x] **Status Endpoint**: `GET /api/ml/status` - Shows ML readiness and progress
- [x] **User Profile**: `GET /api/ml/user/{email}/profile` - Computes taste profile from actions
- [x] **Meal Popularity**: `GET /api/ml/meals/popularity` - Global popularity stats for cold-start
- [x] **Recommendation Logging**: `POST /api/ml/log` - Log recommendations for A/B testing
- [x] **A/B Test Stats**: `GET /api/ml/ab/stats` - Compare rules vs ML performance
- [x] **Training Data Export**: `GET /api/ml/export/training-data` - Anonymized data for ML training
- [x] **Thresholds**: 500 users, 15 actions/user, 70% confidence to enable ML
- [x] **Current engine**: Rules-based (ML not yet enabled, collecting data)

### Navigation & UI
- [x] Navigation bar: Today, History, All Meals
- [x] Logout functionality
- [x] Responsive design
- [x] Toast notifications
- [x] **Logo navigation fix**: Clicking logo/app name from meal selection returns to home (meal type selector)

## API Endpoints

### Authentication
- `POST /api/auth/login` - Login/Register user

### Meals
- `GET /api/meals` - Get all meals (with optional meal_type filter)
- `GET /api/meals/personalized` - Get meals sorted by personalization score
- `GET /api/meals/{meal_id}` - Get specific meal
- `POST /api/meals` - Create new meal

### Recommendations
- `POST /api/recommend` - Get meal recommendation
- `GET /api/today` - Get today's suggestions for all types

### History
- `POST /api/history` - Save meal selection to history
- `GET /api/history/{user_email}` - Get user's meal history

### Actions (Personalization)
- `POST /api/actions` - Save user action (like/skip/select)
- `GET /api/actions/{user_email}/preferences` - Get computed preferences
- `POST /api/seen` - Track meals shown to user (for discovery)

### ML Foundation
- `GET /api/ml/status` - ML system status and readiness
- `GET /api/ml/user/{email}/profile` - User's computed taste profile
- `GET /api/ml/meals/popularity` - Global meal popularity stats
- `POST /api/ml/log` - Log recommendation for A/B testing
- `POST /api/ml/log/{id}/outcome` - Update recommendation outcome
- `GET /api/ml/ab/stats` - A/B test statistics (rules vs ML)
- `GET /api/ml/export/training-data` - Export anonymized training data

### Database
- `POST /api/seed` - Seed meal database

## Tech Stack
- **Frontend**: React, Tailwind CSS, Shadcn UI, Framer Motion
- **Backend**: FastAPI, Python, Pydantic
- **Database**: MongoDB (Motor async driver)
- **Fonts**: Playfair Display + Manrope

## Prioritized Backlog

### P0 (Complete) ✅
- [x] Action tracking (like/skip/select)
- [x] User preferences computation
- [x] Meal history tracking

### P1 (Complete) ✅
- [x] **Personalization Scoring (Phase 2)**: Use action data to boost/penalize recommendations
- [x] Personalized recommendation reasons ("You loved this before!")
- [x] Show preference-based recommendations first
- [x] "For you" badge for personalized results
- [x] **Meal Variety Protection**: Avoid showing recently eaten meals

### P2 (Future)
- [ ] ML-powered recommendations
- [ ] "Couple Mode" for meal planning for two
- [ ] Saved dietary preferences in user profile
- [ ] Share "Today's Plan" via WhatsApp
- [ ] Weekly meal planning view
- [ ] Grocery list generation

## Test Coverage
- 43 backend API tests (100% pass)
- Full frontend E2E tests (100% pass)
- Test files: `/app/backend/tests/test_api.py`, `/app/backend/tests/test_personalization_phase2.py`

## Data Models

### Meal
```json
{
  "meal_id": "poha",
  "meal_name": "Poha",
  "components": "Rice flakes + peanuts",
  "prep_time_min": 15,
  "complexity": "Easy",
  "jain_safe": true,
  "primary_meal_type": "Breakfast",
  "secondary_meal_type": null,
  "cuisine": "Indian",
  "base": "Rice",
  "notes": "Light morning fuel",
  "image_url": "https://..."
}
```

### User Action
```json
{
  "user_email": "user@example.com",
  "action_type": "like|skip|select",
  "meal_id": "poha",
  "meal_name": "Poha",
  "meal_type": "breakfast",
  "cuisine": "Indian",
  "base": "Rice",
  "complexity": "Easy",
  "day_of_week": "wednesday",
  "timestamp": "2025-02-18T12:30:00Z"
}
```

### User Preferences (Computed)
```json
{
  "preferred_cuisines": ["Indian", "South Indian"],
  "preferred_bases": ["Rice", "Roti"],
  "preferred_complexity": ["Easy"],
  "liked_meal_ids": ["poha", "idli-chutney-sambar"],
  "skipped_meal_ids": ["upma"],
  "total_actions": 5
}
```

## Success Metrics
- Daily food decisions feel quiet and predictable
- No decision fatigue at meal times
- If the day ends without a food argument, product has succeeded

---
*Last Updated: December 2025 - New Recommendation Model V2 (Behavior + Freshness + Diversity)*
