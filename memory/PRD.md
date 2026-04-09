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
5. **3-Day Meal Planning**: Plan meals for Today, Tomorrow, and Day+2
6. **Meal Library**: Browse all available meals with filters
7. **Meal History**: View past selections (integrated into home tabs)
8. **Admin Panel**: Hidden route at /admin for managing dishes + user analytics
9. **Profile Setup**: 3-step onboarding wizard (Diet, Food Relationship, Cuisines)

### Non-Functional
- Modern, minimal UI (Sukoon theme)
- Mobile-first responsive design (390px primary viewport)
- Fast load times, lazy-loaded tab content

## What's Been Implemented

### 3-Day Planning (In Progress)
- [x] **Phase 1: Tab UI Foundation** — 4 horizontal tabs (Today, Tomorrow, Day+2, History) on home page
- [x] Today tab works as existing meal planning (Top Pick cards for B/L/D)
- [x] Tomorrow/Day+2 tabs show placeholder (ready for Phase 2)
- [x] History tab shows past meals or empty state with "See all" link
- [x] Header text changes per tab (greeting/planning/history)
- [x] Navigation bar simplified to 3 items: Plan, All Meals, Profile
- [ ] **Phase 2: Multi-day Planning** — Lazy-load recommendations for future days, per-day meal storage
- [ ] **Phase 3: Cross-day Smart Engine** — Deduplication across days, fixation override

### Authentication
- [x] Name and Email login/registration
- [x] localStorage session persistence

### Recommendation Engine V2
- [x] Behavior Score (likes, progressive skips)
- [x] Freshness Score (recency)
- [x] Diversity Filter for variety in top 5
- [x] Profile preference boost

### Admin Panel (Complete)
- [x] Hidden route at /admin with JWT auth
- [x] Analytics Dashboard + Add Dish form

### Personalization & Profile
- [x] Profile Setup Screen: 3-step onboarding
- [x] Profile Page at /profile with edit capability
- [x] Profile Edit → Home Redirect with selective recommendation refresh

### UI/UX
- [x] Welcome/onboarding screen
- [x] Home Page with Top Pick cards per meal type
- [x] Swipe-based meal selection page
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
- `POST /api/admin/dishes` - Add new dish
- `GET /api/admin/analytics` - User analytics

### History & Actions
- `POST /api/history` - Save meal selection
- `GET /api/history/{user_email}` - Get user history
- `POST /api/actions` - Save user action

### Members & Profile
- `GET /api/member/by-email/{email}` - Get member
- `POST /api/member/{member_id}/profile` - Save preferences

## Tech Stack
- **Frontend**: React, Tailwind CSS, Shadcn UI, lucide-react
- **Backend**: FastAPI, Python, Pydantic, pymongo
- **Database**: MongoDB
- **Auth**: JWT (admin panel)

## Prioritized Backlog

### P0 (In Progress)
- [ ] Phase 2: Multi-day planning (lazy-load recommendations for tomorrow/day+2, per-day meal storage)
- [ ] Phase 3: Cross-day smart engine (dedup across days, fixation override for 3-4x repeat picks)

### P1 (Next)
- [ ] Connect `member_dislikes` to recommendation engine
- [ ] Train and A/B test ML model (collaborative filtering)

### P2 (Future)
- [ ] "Couple Mode" for meal planning for two
- [ ] Weekly meal planning view
- [ ] Grocery list generation

### Refactoring (Recommended)
- [ ] Break App.js (~3500 lines) into separate page components
- [ ] Split server.py (~3064 lines) into FastAPI routers

## Credentials
- **Main App**: Any name + valid email
- **Admin Panel**: pallav.modi@gmail.com / Khuma83@

---
*Last Updated: April 2026 - Phase 1 (3-Day Tab UI) Complete*
