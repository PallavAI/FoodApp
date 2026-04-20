# KhanaFix - Food Recommendation App PRD

## Original Problem Statement
A food recommendation app called "KhanaFix" to reduce daily meal decision fatigue. Features multi-day planning, personalized recommendations, and an admin panel for meal management.

## Core Architecture
- **Frontend**: React + TailwindCSS + Shadcn/UI + craco (for @/ aliases)
- **Backend**: FastAPI + PyMongo (Motor async) + MongoDB
- **AI**: GPT-5.2 (text generation via emergentintegrations) — used for meal detail generation only

## What's Been Implemented

### Core Features (Complete)
- V2 Recommendation Engine (behavior + freshness + diversity + primary_meal_type strict filtering)
- Strict diet filtering (Veg/Non-Veg/Egg/Vegan) — Veg users NEVER see Non-Veg/Egg
- Multi-day tabs (Today, Tomorrow, Day+2) with same-day deduplication
- User onboarding, profile setup, dietary preferences
- Swipe interface with "Undo" button
- Meal history tracking
- Paginated Library page with search and diet filters
- App versioning (V2) with localStorage auto-clear
- Social sharing OG meta tags

### Admin Panel (Complete)
- Secure login with MongoDB-persisted tokens (survives deploys)
- Analytics dashboard with user activity tracking
- Manual single dish addition with image upload
- **Bulk Upload Pipeline (Revamped Apr 13, 2026)**

### Bulk Upload Pipeline (Current Flow)
**Step 1**: Upload Excel → parse meals → duplicate detection
**Step 2**: AI generates meal details only (GPT-5.2: ingredients, steps, calories, diet type, etc.) + self-review
**Step 3**: Manual image upload per meal (JPG/PNG accepted, PNG auto-converted to JPG, max 800px, quality 85)
**Step 4**: Review & Save — only meals with BOTH details + image can be saved to DB

### Production Deployment Fixes (Apr 13, 2026)
- CORS: Explicitly allows khanafix.com + all Emergent domains
- Admin tokens persisted in MongoDB (no more 401 after redeploy)
- 401 auto-recovery in frontend (forces re-login on expired token)

## In Progress
- None

## Recently Completed
- **Recommendation Engine V3 — New Profiling + Scoring (Apr 20, 2026)**: 
  - 4-step onboarding: Diet → Age+Food Goal → Base Preference → Dinner Style
  - 7-tier scoring engine: Food Goal (+4/-3) > Age×Calorie (+2/-2) > Base Pref (+2/-1) > Dinner Style (+3/-2) > Primary Meal Type (+2/0) > Freshness (-10/+3) > Behavior (+5/-6)
  - Old food_relationship/preferred_cuisines backward compat maintained
  - "Not today" soft-skip: Clock button between Skip and Like. Saves as neutral action (no skip penalty)
  - Diversity filter: 5-point threshold (won't force low-scoring base types into top 5)
- **meal_nature field (Apr 19, 2026)**: All 54 meals classified Light/Balanced/Indulgent. Wired into engine + bulk upload auto-classification.
- **Admin Manage Meals Panel (Apr 14, 2026)**: Edit/Deactivate/Delete meals + image replace. Tabular layout with status filters.
- **MealDetailPage (Apr 14, 2026)**: Library cards clickable, detail page, "Make this today" bottom sheet, navigates to Home.

## Prioritized Backlog
- P0: Wire MealDetailPage (route + Library navigation + "Make this today" bottom sheet)
- P1: Connect member_dislikes to recommendation engine
- P2: Extract subcomponents from HomePage.js (~2300 lines)
- P3: Train & A/B test ML model
- P4: Couple Mode
- P5: Weekly planning / Grocery list

## Key Credentials
- Admin: pallav.modi@gmail.com / Khuma83@
- Test user: Any email like test210@gmail.com

## Key Endpoints
- `GET /api/meals` — paginated, with search + diet filters
- `GET /api/meals/personalized` — strict diet filtering
- `POST /api/admin/bulk-upload` — parse Excel
- `POST /api/admin/bulk-generate-details` — GPT-5.2 detail gen
- `POST /api/admin/bulk-upload-image` — manual image upload (PNG→JPG)
- `POST /api/admin/bulk-insert` — save to DB
