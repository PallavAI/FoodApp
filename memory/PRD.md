# KhanaFix - Food Recommendation App PRD

## Original Problem Statement
A food recommendation app called "KhanaFix" to reduce daily meal decision fatigue. Features multi-day planning, personalized recommendations, and an admin panel for meal management.

## Core Architecture
- **Frontend**: React + TailwindCSS + Shadcn/UI + craco (for @/ aliases)
- **Backend**: FastAPI + PyMongo (Motor async) + MongoDB
- **AI**: GPT-5.2 (text via emergentintegrations) + Gemini Nano Banana (images via emergentintegrations)

## What's Been Implemented

### Core Features (Complete)
- V2 Recommendation Engine (behavior + freshness + diversity + primary_meal_type strict filtering)
- Multi-day tabs (Today, Tomorrow, Day+2) with same-day deduplication
- User onboarding, profile setup, dietary preferences
- Meal detail page with nutritional stats, ingredients, cooking steps
- Swipe interface with "Undo" button
- Meal history tracking
- App versioning (V2) with localStorage auto-clear
- Social sharing OG meta tags

### Admin Panel (Complete)
- Secure login (pallav.modi@gmail.com / Khuma83@)
- Analytics dashboard with user activity tracking
- Manual single dish addition with image upload
- **NEW: AI-Powered Bulk Upload Pipeline (4-Step Wizard)**

### Bulk Upload Pipeline (Just Completed - Feb 2026)
**Step 1**: Upload Excel → parse meals → duplicate detection against DB
**Step 2**: GPT-5.2 generates meal details → AI self-review (1 cycle) → user can edit
**Step 3**: GPT-5.2 generates dish-accurate image prompt → Gemini Nano Banana generates 2 images → GPT-5.2 quality checks images → auto-retry if <70% → user picks 1 of 2
**Step 4**: Final review with checkboxes → user selects meals → "Add to DB"

Key Technical Details:
- Reference style image (`reference-style.png`) fed to Gemini for consistent food photography
- Two-step image generation: GPT-5.2 knows Indian food (writes accurate prompt) → Gemini creates the photo
- localStorage persistence for pipeline state recovery
- All 6 backend endpoints tested (21/21 tests passed)

## Key API Endpoints
- `GET /api/meals/personalized` - V2 recommendation engine
- `POST /api/admin/login` - Admin authentication
- `POST /api/admin/bulk-upload` - Excel parsing + duplicate check
- `POST /api/admin/bulk-generate-details` - GPT-5.2 meal data + self-review
- `POST /api/admin/bulk-generate-image-prompt` - GPT-5.2 image prompt
- `POST /api/admin/bulk-generate-image` - Gemini 2 images + quality check
- `POST /api/admin/bulk-save-image` - Save selected image
- `POST /api/admin/bulk-insert` - Insert selected meals to DB

## DB Schema
- `users`: { id, email, name }
- `members`: { id, user_id, dietary_type, health_tags, preferred_cuisines }
- `meals`: { id, meal_id, meal_name, primary_meal_type, base, cuisine, calories, protein, ingredients, steps, image_url }
- `meal_history`: { user_email, meal_id, date, meal_type }
- `user_actions`: { user_email, meal_id, action, timestamp }

## Credentials
- Main App: Any name + valid email (e.g., test210@gmail.com)
- Admin: pallav.modi@gmail.com / Khuma83@

## Upcoming Tasks (Prioritized)
- **P1**: Connect member_dislikes to recommendation engine
- **P2**: Refactor HomePage.js (~2200 lines) into subcomponents
- **P3**: Train & A/B test ML collaborative filtering model

## Future/Backlog
- P4: Couple Mode (meal planning for two)
- P5: Weekly planning / Grocery list generation
