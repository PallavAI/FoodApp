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
8. **Admin Panel**: Hidden route at /admin for managing dishes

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
- [x] Add new dish form with image upload
- [x] All form fields: name, components, meal type, cuisine, base, complexity, prep time, jain safe, notes
- [x] Image preview and removal
- [x] Token persistence in localStorage
- [x] Logout functionality
- [x] Full data-testid coverage

### Personalization & ML Foundation
- [x] Action tracking (like/skip/select)
- [x] User preferences computation
- [x] ML infrastructure endpoints (status, profile, popularity, A/B stats)
- [x] Training data export

### UI/UX
- [x] Welcome/onboarding screen for new users
- [x] Today's Plan at top of home screen
- [x] 5 meals per batch
- [x] Mobile responsive layout
- [x] Open Graph meta tags for social sharing
- [x] Logo navigation fix

## API Endpoints

### Authentication
- `POST /api/auth/login` - Login/Register user

### Meals
- `GET /api/meals` - Get all meals
- `GET /api/meals/personalized` - Personalized recommendations (V2 engine)
- `GET /api/meals/{meal_id}` - Get specific meal

### Admin
- `POST /api/admin/login` - Admin authentication
- `GET /api/admin/verify` - Verify admin token
- `POST /api/admin/dishes` - Add new dish (multipart/form-data)
- `GET /api/admin/dishes` - List all dishes

### History & Actions
- `POST /api/history` - Save meal selection
- `GET /api/history/{user_email}` - Get user history
- `POST /api/actions` - Save user action
- `GET /api/actions/{user_email}/preferences` - Get preferences
- `POST /api/seen` - Track shown meals

### ML Foundation
- `GET /api/ml/status` - ML readiness
- `GET /api/ml/user/{email}/profile` - Taste profile
- `GET /api/ml/meals/popularity` - Popularity stats
- `POST /api/ml/log` - Log recommendation
- `GET /api/ml/ab/stats` - A/B test stats
- `GET /api/ml/export/training-data` - Export training data

## Tech Stack
- **Frontend**: React, Tailwind CSS, Shadcn UI, lucide-react
- **Backend**: FastAPI, Python, Pydantic, pymongo
- **Database**: MongoDB
- **Auth**: JWT (admin panel)

## Prioritized Backlog

### P0 (Complete)
- [x] Core meal recommendation engine
- [x] Personalization tracking
- [x] Admin panel for dish management

### P1 (Upcoming)
- [ ] Train and A/B test ML model (collaborative filtering)

### P2 (Future)
- [ ] "Couple Mode" for meal planning for two
- [ ] Saved dietary preferences in user profile
- [ ] Share "Today's Plan" via WhatsApp
- [ ] Weekly meal planning view
- [ ] Grocery list generation

### Refactoring (Recommended)
- [ ] Break App.js into separate page components
- [ ] Split server.py into FastAPI routers

## Code Architecture
```
/app/
  backend/
    server.py          # Main FastAPI app with V2 reco engine & admin endpoints
    static/images/     # User-uploaded meal images
    tests/
      test_api.py
      test_admin_panel.py
  frontend/
    src/
      App.js           # Monolithic file (all components + routing)
      index.css
      components/ui/   # Shadcn UI components
    public/
      index.html       # OG meta tags
      social-preview.jpg
```

## Credentials
- **Main App**: Any name + valid email
- **Admin Panel**: pallav.modi@gmail.com / Khuma83@

---
*Last Updated: February 2026 - Admin Panel Complete*
