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
3. **Recommendation Engine V2**: Hybrid model (Behavior + Freshness + Diversity)
4. **Personalization Engine**: Track user actions (likes, skips, selections)
5. **Button-based Meal Selection**: Select meal type, browse 5 options per batch
6. **Meal Library**: Browse all available meals with filters
7. **Meal History**: View past selections by date
8. **Admin Panel**: Hidden route at /admin for managing dishes + user analytics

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

### Admin Panel (Complete)
- [x] Hidden route at /admin
- [x] Admin login with JWT auth (pallav.modi@gmail.com only)
- [x] Tab-based UI: Analytics | Add Dish
- [x] **Analytics Dashboard:**
  - Summary cards: Total Users, Active, Dormant, Inactive, Avg Meals/User, Top Meal
  - User table with Name, Email, Meals, Actions, Last Active, Status badge
  - Expandable rows showing joined date, likes, skips, selected meal names
  - Refresh button
  - Status: Active (<=7 days), Dormant (8-30 days), Inactive (30+ days)
- [x] **Add Dish form** with image upload, all meal fields
- [x] Token persistence in localStorage
- [x] Logout functionality
- [x] Full data-testid coverage

### Image System
- [x] Relative URL paths (/api/images/...) - works on any domain
- [x] Local image priority over DB URLs
- [x] Admin-uploaded images served from backend/static/images/

### Performance Fixes
- [x] Removed 500ms polling interval (was causing browser crashes)
- [x] Seed DB once on app startup instead of every component mount

### Personalization & ML Foundation
- [x] Action tracking (like/skip/select)
- [x] User preferences computation
- [x] ML infrastructure endpoints (status, profile, popularity, A/B stats)
- [x] Training data export
- [x] Members collection (1:1 with users) for preference storage
- [x] Member dislikes collection with validation
- [x] **Profile Setup Screen**: 3-step onboarding ("I prefer", "My relationship with food", "Cuisines I love")
- [x] Profile preferences saved via `PUT /api/member/{member_id}/profile`
- [x] "Personalizing KhanaFix for you..." transition screen (2.5s)
- [x] Profile data feeds into V2 recommendation engine (soft nudge scoring)
- [x] Login auto-creates member records, returns `member_id` + `preferences_completed`
- [x] Returning users with completed profile skip profile setup correctly
- [x] **Profile Page** at `/profile`: Displays saved answers, edit triggers same 3-step wizard (pre-filled), personalizing transition after save

### UI/UX
- [x] Welcome/onboarding screen for new users
- [x] Profile Setup wizard (shown once, after welcome)
- [x] **Home Page Redesign (Card Layout)**: Square food image cards per meal type with (i) info, X skip, ✓ tick buttons. Selected state shows green tick + "Change" button. X opens Meal Selection Page (swipe). ✓ adds instantly. Meal Display Section at top shows partial/full selections with calories + protein.
- [x] Plan Complete summary card with nutrition totals
- [x] 5 recommendations per batch, "Fresh picks" after exhausting
- [x] Tap card for meal detail (no separate swipe screen needed)
- [x] Nutrition tags on cards and meal detail
- [x] Full recipe display (ingredients + steps)
- [x] Mobile responsive layout
- [x] Open Graph meta tags for social sharing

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
- `POST /api/admin/dishes` - Add new dish (multipart/form-data)
- `GET /api/admin/dishes` - List all dishes
- `GET /api/admin/analytics` - User analytics dashboard data

### History & Actions
- `POST /api/history` - Save meal selection
- `GET /api/history/{user_email}` - Get user history
- `POST /api/actions` - Save user action
- `GET /api/actions/{user_email}/preferences` - Get preferences
- `POST /api/seen` - Track shown meals

### Members & Profile
- `GET /api/member/by-email/{email}` - Get member by user email
- `POST /api/member/{member_id}/profile` - Save onboarding preferences
- `POST /api/member/{member_id}/dislikes` - Add ingredient dislike
- `DELETE /api/member/{member_id}/dislikes/{ingredient}` - Remove dislike
- `GET /api/member/{member_id}/dislikes` - Get all dislikes

## Tech Stack
- **Frontend**: React, Tailwind CSS, Shadcn UI, lucide-react
- **Backend**: FastAPI, Python, Pydantic, pymongo (Motor async)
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
- [ ] Share "Today's Plan" via WhatsApp
- [ ] Weekly meal planning view
- [ ] Grocery list generation

### Refactoring (Recommended)
- [ ] Break App.js (~2700 lines) into separate page components
- [ ] Split server.py (~3000 lines) into FastAPI routers

## Credentials
- **Main App**: Any name + valid email
- **Admin Panel**: pallav.modi@gmail.com / Khuma83@

---
*Last Updated: April 2026 - Profile Setup Screen Complete*
