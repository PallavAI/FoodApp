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
2. **Meal Database**: 51+ Indian vegetarian meals (Breakfast, Lunch, Dinner)
3. **Recommendation Engine V2**: Hybrid model (Behavior + Freshness + Diversity + Profile preferences)
4. **Personalization Engine**: Track user actions (likes, skips, selections)
5. **Button-based Meal Selection**: Select meal type, browse 5 options per batch
6. **Meal Library**: Browse all available meals with filters
7. **Meal History**: View past selections by date
8. **Admin Panel**: Hidden route at /admin for managing dishes + user analytics
9. **Profile Setup**: 3-step onboarding wizard (Diet, Food Relationship, Cuisines)
10. **Profile Edit → Home Redirect**: After editing profile, redirect to home with only unselected meals refreshed

### Non-Functional
- Modern, minimal UI (Sukoon theme)
- Calm, supportive design
- Mobile responsive
- Fast load times

## What's Been Implemented

### Authentication
- [x] Name and Email login/registration
- [x] localStorage session persistence
- [x] Case-insensitive email handling

### Recommendation Engine V2
- [x] Behavior Score (likes, progressive skips)
- [x] Freshness Score (recency)
- [x] Diversity Filter for variety in top 5
- [x] Soft Day Hint for new users
- [x] Profile preference boost (dietary, cuisines)

### Admin Panel (Complete)
- [x] Hidden route at /admin
- [x] Admin login with JWT auth (pallav.modi@gmail.com only)
- [x] Tab-based UI: Analytics | Add Dish
- [x] Analytics Dashboard with user metrics
- [x] Add Dish form with image upload
- [x] Token persistence and logout

### Image System
- [x] Relative URL paths (/api/images/...)
- [x] Local image priority over DB URLs
- [x] Admin-uploaded images served from backend/static/images/

### Personalization & Profile
- [x] Action tracking (like/skip/select)
- [x] User preferences computation
- [x] Members collection for preference storage
- [x] Member dislikes collection with validation
- [x] Profile Setup Screen: 3-step onboarding
- [x] Profile Page at /profile: View and edit saved preferences
- [x] Profile Edit → Home Redirect: After editing, navigate to / with refreshPicks flag
- [x] Selective recommendation refresh: Only unselected meals get new picks after profile edit
- [x] Selected meals preserved through profile edit flow

### UI/UX
- [x] Welcome/onboarding screen for new users
- [x] Profile Setup wizard (shown once, after welcome)
- [x] Home Page with Top Pick cards per meal type
- [x] Plan Complete summary card with nutrition totals
- [x] 5 recommendations per batch
- [x] Nutrition tags on cards and meal detail
- [x] Full recipe display (ingredients + steps)
- [x] Mobile responsive layout
- [x] Open Graph meta tags for social sharing
- [x] WhatsApp share button

## API Endpoints

### Authentication
- `POST /api/auth/login`

### Meals
- `GET /api/meals` - Get all meals
- `GET /api/meals/personalized` - V2 engine recommendations
- `GET /api/meals/{meal_id}` - Get specific meal

### Admin
- `POST /api/admin/login` - Admin authentication
- `GET /api/admin/verify` - Verify admin token
- `POST /api/admin/dishes` - Add new dish
- `GET /api/admin/dishes` - List all dishes
- `GET /api/admin/analytics` - User analytics

### History & Actions
- `POST /api/history` - Save meal selection
- `GET /api/history/{user_email}` - Get user history
- `POST /api/actions` - Save user action
- `GET /api/actions/{user_email}/preferences` - Get preferences

### Members & Profile
- `GET /api/member/by-email/{email}` - Get member by user email
- `POST /api/member/{member_id}/profile` - Save preferences
- `POST /api/member/{member_id}/dislikes` - Add ingredient dislike
- `DELETE /api/member/{member_id}/dislikes/{ingredient}` - Remove dislike

## Tech Stack
- **Frontend**: React, Tailwind CSS, Shadcn UI, lucide-react
- **Backend**: FastAPI, Python, Pydantic, pymongo
- **Database**: MongoDB
- **Auth**: JWT (admin panel)
- **Domain**: khanafix.com

## Prioritized Backlog

### P0 (Next)
- [ ] Connect `member_dislikes` to recommendation engine (filter out meals with disliked ingredients)

### P1 (Upcoming)
- [ ] Train and A/B test ML model (collaborative filtering)

### P2 (Future)
- [ ] "Couple Mode" for meal planning for two
- [ ] Weekly meal planning view
- [ ] Grocery list generation
- [ ] Share "Today's Plan" via WhatsApp (formatted card)

### Refactoring (Recommended)
- [ ] Break App.js (~3325 lines) into separate page components
- [ ] Split server.py (~3064 lines) into FastAPI routers

## Credentials
- **Main App**: Any name + valid email
- **Admin Panel**: pallav.modi@gmail.com / Khuma83@

---
*Last Updated: April 2026 - Profile Edit → Home Redirect feature complete*
