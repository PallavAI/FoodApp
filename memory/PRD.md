# Aaj Khane Main Kya Hai - Product Requirements Document

## Original Problem Statement
Build a food decision app that removes daily meal decision stress. The app focuses on solving the "everyday food decision problem" - the invisible friction that occurs when families/individuals need to decide what to eat.

## Core Requirements

### Functional
1. **Welcome/Onboarding**: Name + Email entry to personalize experience
2. **Meal Database**: 50+ Indian meals (Breakfast, Lunch, Dinner)
3. **Recommendation Engine V2**: Hybrid model (Behavior + Freshness + Diversity + Profile + Cross-day exclusion + Primary/Secondary type scoring)
4. **3-Day Meal Planning**: Plan meals for Today, Tomorrow, and Day+2 with lazy-loaded, unique recommendations
5. **Cross-Day Smart Engine**: No meal repeats across days (unless user is fixated on it 3+ times)
6. **Meal Library**: Browse all available meals with filters
7. **Meal History**: View past selections
8. **Admin Panel**: Hidden route at /admin for managing dishes + analytics
9. **Profile Setup**: 3-step onboarding wizard (Diet, Food Relationship, Cuisines)

## What's Been Implemented

### Recommendation Engine V2 (Apr 2026) - PRIMARY/SECONDARY FIX
- [x] Primary meal type gets +5 score boost, secondary-only gets -3 penalty
- [x] Ensures breakfast shows breakfast meals, lunch shows lunch meals, etc.

### Backend Refactoring (Feb 2026) - COMPLETE
- [x] Extracted 7 FastAPI routers from server.py into /routers/
- [x] server.py: 3094 -> 83 lines (97% reduction)
- [x] Shared code in database.py, models/schemas.py, utils/helpers.py

### Frontend Refactoring (Feb 2026) - COMPLETE
- [x] Extracted 6 page components from App.js into /pages/
- [x] App.js: 3593 -> ~190 lines (95% reduction)

### UI/UX Improvements (Apr 2026)
- [x] Selected meal card shows full stats (calories, protein, prep time)
- [x] Auto-enrichment of cached/history-restored meals with full backend data
- [x] "Plan your next day" CTA button after dinner card
- [x] Back arrow navigation on sub-pages (History, Profile, Library)
- [x] Day tabs show full dates ("Fri 10th Apr" instead of "Fri 10")
- [x] Reduced footer gap on home dashboard
- [x] Profile edit saves correctly (PUT→POST fix)

### 3-Day Planning (All 3 Phases Complete)
- [x] Phase 1: 3 tabs (Today, Tomorrow, Day+2)
- [x] Phase 2: Lazy-loaded recommendations per day, date-keyed localStorage
- [x] Phase 3: Cross-day exclusion, fixation override

### Core Features
- [x] Auth (login/register)
- [x] V2 Recommendation Engine (Behavior + Freshness + Diversity + Profile + Primary type priority)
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
│   │   ├── App.js             # ~190 lines: Navigation (with back arrow), Footer, routing
│   │   ├── pages/
│   │   │   ├── WelcomePage.js
│   │   │   ├── HomePage.js    # ~2200 lines (needs component extraction)
│   │   │   ├── HistoryPage.js
│   │   │   ├── LibraryPage.js
│   │   │   ├── ProfilePage.js
│   │   │   └── AdminPage.js
│   │   └── components/ui/
│   └── package.json
└── test_reports/
```

## Prioritized Backlog

### P1 (Next)
- [ ] Connect `member_dislikes` to recommendation engine
- [ ] Extract subcomponents from HomePage.js (HomeMealCard, DayTabs, ProfileSetup → /components/)

### P2 (Future)
- [ ] Train and A/B test ML model (collaborative filtering)
- [ ] Couple Mode, Weekly planning, Grocery list

## Credentials
- **Main App**: Any name + valid email
- **Admin Panel**: pallav.modi@gmail.com / Khuma83@

---
*Last Updated: Apr 2026 - Reco engine primary/secondary fix, profile save fix, UI improvements*
