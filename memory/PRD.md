# Aaj Khane Main Kya Hai - Product Requirements Document

## Original Problem Statement
Build a food decision app that removes daily meal decision stress. The app focuses on solving the "everyday food decision problem" - the invisible friction that occurs when families/individuals need to decide what to eat.

## Core Requirements

### Functional
1. **Welcome/Onboarding**: Name + Email entry to personalize experience
2. **Meal Database**: 50+ Indian meals (Breakfast, Lunch, Dinner)
3. **Recommendation Engine V2**: Hybrid model (Behavior + Freshness + Diversity + Profile + Cross-day exclusion)
4. **3-Day Meal Planning**: Plan meals for Today, Tomorrow, and Day+2 with lazy-loaded, unique recommendations
5. **Cross-Day Smart Engine**: No meal repeats across days (unless user is fixated on it 3+ times)
6. **Meal Library**: Browse all available meals with filters
7. **Meal History**: View past selections
8. **Admin Panel**: Hidden route at /admin for managing dishes + analytics
9. **Profile Setup**: 3-step onboarding wizard (Diet, Food Relationship, Cuisines)

## What's Been Implemented

### Backend Refactoring (Feb 2026) - COMPLETE
- [x] Extracted 7 FastAPI routers from server.py into /routers/
- [x] server.py: 3094 -> 83 lines (97% reduction)
- [x] Shared code in database.py, models/schemas.py, utils/helpers.py
- [x] All 35 API endpoint tests passed (iteration_24)

### Frontend Refactoring (Feb 2026) - COMPLETE
- [x] Extracted 6 page components from App.js into /pages/
- [x] App.js: 3593 -> 156 lines (96% reduction)
- [x] 33 total frontend tests passed (iterations 22-23)

### 3-Day Planning (All 3 Phases Complete)
- [x] Phase 1: 4 horizontal tabs (Today, Tomorrow, Day+2, History)
- [x] Phase 2: Lazy-loaded recommendations per day, date-keyed localStorage
- [x] Phase 3: Cross-day exclusion, fixation override

### Core Features
- [x] Auth (login/register)
- [x] V2 Recommendation Engine (Behavior + Freshness + Diversity + Profile)
- [x] Admin Panel (JWT auth, analytics, add dish)
- [x] Profile/Onboarding, Meal Library, Meal History
- [x] Mobile-responsive UI, OG meta tags, WhatsApp share

## Code Architecture
```
/app/
├── backend/
│   ├── server.py              # 83 lines: App setup, middleware, router mounting
│   ├── database.py            # MongoDB connection + admin credentials
│   ├── models/schemas.py      # All Pydantic models
│   ├── utils/helpers.py       # Shared helpers
│   ├── routers/
│   │   ├── auth.py            # Auth endpoints
│   │   ├── meals.py           # Meals CRUD + V2 recommendations + seed
│   │   ├── history.py         # Meal history
│   │   ├── actions.py         # User actions + preferences
│   │   ├── admin.py           # Admin panel
│   │   ├── ml.py              # ML foundation
│   │   └── members.py         # Member profile + dislikes
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── App.js             # 156 lines: Navigation, Footer, routing
│   │   ├── pages/
│   │   │   ├── WelcomePage.js
│   │   │   ├── HomePage.js
│   │   │   ├── HistoryPage.js
│   │   │   ├── LibraryPage.js
│   │   │   ├── ProfilePage.js
│   │   │   └── AdminPage.js
│   │   └── components/ui/
│   └── package.json
└── test_reports/
    └── iteration_{18-24}.json
```

## Prioritized Backlog

### P1 (Next)
- [ ] Connect `member_dislikes` to recommendation engine
- [ ] Train and A/B test ML model (collaborative filtering)

### P2 (Future)
- [ ] Couple Mode, Weekly planning, Grocery list
- [ ] Further decompose HomePage.js (2058 lines) into smaller components

## Credentials
- **Main App**: Any name + valid email
- **Admin Panel**: pallav.modi@gmail.com / Khuma83@

---
## Recent Changes (Apr 2026)
- Reverted "Selected Meal" card to original full-image box design (was compact thumbnail+tags, user preferred original)

*Last Updated: Apr 2026*
