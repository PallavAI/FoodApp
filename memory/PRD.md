# KhanaFix - Product Requirements Document

## Original Problem Statement
Build a food decision app that removes daily meal decision stress for Indian vegetarian families. The app focuses on solving the "everyday food decision problem" — the invisible friction of deciding what to eat.

## Core Requirements
1. **Welcome/Onboarding**: Name + Email, 3-step profile (diet, food relationship, cuisines)
2. **Meal Database**: 50+ Indian meals with full schema (ingredients, recipe, nutrition)
3. **Recommendation Engine V2**: Hybrid model (Behavior + Freshness + Diversity + Profile + Primary/Secondary type + Same-day dedup)
4. **3-Day Meal Planning**: Today, Tomorrow, Day+2 with cross-day exclusion
5. **Admin Panel**: Analytics, Add Dish, Bulk Upload (GPT-5.2 + GPT Image 1)
6. **Meal Library, History, Profile editing**

## What's Been Implemented

### Bulk Upload Feature (Apr 2026) - COMPLETE
- [x] Excel file upload + parsing
- [x] GPT-5.2 auto-generates full meal schema from basic info
- [x] GPT Image 1 generates food images
- [x] Editable review screen for each meal
- [x] Image regeneration with custom prompts
- [x] Batch generation (all details / all images)
- [x] Bulk insert into database

### Recommendation Engine V2 (Apr 2026) - COMPLETE
- [x] Primary meal type +5 boost, secondary -3 penalty
- [x] Same-day dedup (sequential fetch, each type excludes previous picks)
- [x] Cross-day exclusion with fixation override
- [x] Behavior, Freshness, Profile, Diversity scoring

### UI/UX Improvements (Apr 2026) - COMPLETE
- [x] Selected meal card with stats (calories, protein, prep time)
- [x] Auto-enrichment of cached meals
- [x] "Plan your next day" CTA button
- [x] Back arrow navigation on sub-pages
- [x] Full date labels ("Fri 10th Apr")
- [x] Undo button (pill) in swipe interface
- [x] Profile edit saves correctly (PUT→POST fix)
- [x] Post-profile-edit refresh works (no crash)

### V2 Launch Tools (Apr 2026) - COMPLETE
- [x] APP_VERSION flag for client-side cache clear
- [x] Admin "V2 Reset All" button
- [x] Nutrition data in seed for new databases
- [x] Recommendation engine doc + dataset export

### Architecture (Feb 2026) - COMPLETE
- [x] Backend: 8 FastAPI routers (auth, meals, history, actions, admin, ml, members, bulk_upload)
- [x] Frontend: 7 page components (Home, Welcome, History, Library, Profile, Admin, BulkUploadPanel)

## Code Architecture
```
/app/
├── backend/
│   ├── server.py
│   ├── database.py
│   ├── models/schemas.py
│   ├── utils/helpers.py
│   ├── routers/ (auth, meals, history, actions, admin, ml, members, bulk_upload)
│   ├── static/images/
│   └── .env (MONGO_URL, DB_NAME, EXTERNAL_URL, EMERGENT_LLM_KEY)
├── frontend/
│   ├── src/
│   │   ├── App.js (~210 lines)
│   │   ├── pages/ (HomePage, WelcomePage, HistoryPage, LibraryPage, ProfilePage, AdminPage, BulkUploadPanel)
│   │   └── components/ui/
│   └── package.json
└── test_reports/
```

## Prioritized Backlog
### P1
- [ ] Connect member_dislikes to recommendation engine
- [ ] Extract subcomponents from HomePage.js (~2200 lines)

### P2
- [ ] ML model training & A/B testing
- [ ] Couple Mode, Weekly planning, Grocery list

## Credentials
- **Main App**: Any name + valid email
- **Admin Panel**: pallav.modi@gmail.com / Khuma83@

## 3rd Party Integrations
- OpenAI GPT-5.2 (text generation for bulk meal details) via Emergent LLM Key
- OpenAI GPT Image 1 (food image generation) via Emergent LLM Key

---
*Last Updated: Apr 2026 - Bulk upload feature complete*
