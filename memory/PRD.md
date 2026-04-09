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

### Frontend Refactoring (Feb 2026) - COMPLETE
- [x] **Phase 1**: Extracted HistoryPage, LibraryPage, ProfilePage, AdminPage from App.js (iteration_22: 14/14 tests passed)
- [x] **Phase 2**: Extracted WelcomePage and HomePage (with ALL sub-components) from App.js (iteration_23: 19/19 tests passed)
- [x] App.js: 3593 -> 156 lines (96% reduction)
- [x] 6 standalone page files in /pages/ directory
- [x] Zero regressions across 33 total tests

### 3-Day Planning (All 3 Phases Complete)
- [x] Phase 1: 4 horizontal tabs (Today, Tomorrow, Day+2, History) on home page
- [x] Phase 2: Lazy-loaded recommendations per day, independent meal selections, date-keyed localStorage
- [x] Phase 3: Cross-day exclusion (backend `exclude_meal_ids` param), fixation override

### Authentication
- [x] Name and Email login/registration, localStorage session persistence

### Recommendation Engine V2 + Cross-Day
- [x] Behavior Score, Freshness Score, Diversity Filter, Profile preference boost
- [x] Cross-day exclusion via `exclude_meal_ids` parameter

### Admin Panel
- [x] Hidden route at /admin with JWT auth, Analytics + Add Dish

### Personalization & Profile
- [x] 3-step onboarding, Profile edit with home redirect + selective refresh

### UI/UX
- [x] Mobile-first responsive, OG meta tags, Welcome screen, WhatsApp share

## Code Architecture
```
/app/
├── backend/
│   ├── server.py        # Main FastAPI app (~3093 lines, needs router separation)
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── App.js              # 156 lines: Navigation, Footer, routing
│   │   ├── pages/
│   │   │   ├── WelcomePage.js   # 189 lines: Login/welcome
│   │   │   ├── HomePage.js      # 2058 lines: Meal planning, recommendations, swipe UI
│   │   │   ├── HistoryPage.js   # 139 lines: Meal history
│   │   │   ├── LibraryPage.js   # 122 lines: Browse all meals
│   │   │   ├── ProfilePage.js   # 273 lines: User profile + preferences
│   │   │   └── AdminPage.js     # 325 lines: Admin login, analytics, add dish
│   │   └── components/ui/       # Shadcn UI components
│   └── package.json
└── test_reports/
    └── iteration_{18-23}.json
```

## API Endpoints
- `POST /api/auth/login` - Login/register
- `GET /api/meals/personalized?meal_type=X&user_email=Y&exclude_meal_ids=Z` - V2 recommendations
- `GET /api/meals` - All meals
- `POST /api/history` - Save meal selection
- `GET /api/history/{email}` - Get history
- `POST /api/actions` - Save user action
- `POST /api/admin/login` - Admin auth
- `GET /api/admin/analytics` - Analytics
- `POST /api/admin/dishes` - Add dish

## Prioritized Backlog

### P1 (Next)
- [ ] Break server.py (~3093 lines) into FastAPI routers
- [ ] Connect `member_dislikes` to recommendation engine
- [ ] Train and A/B test ML model (collaborative filtering)

### P2 (Future)
- [ ] Couple Mode, Weekly planning, Grocery list

## Credentials
- **Main App**: Any name + valid email
- **Admin Panel**: pallav.modi@gmail.com / Khuma83@

---
*Last Updated: Feb 2026 - Full frontend refactoring complete (App.js: 3593 -> 156 lines)*
