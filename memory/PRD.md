# Aaj Khane Main Kya Hai - Product Requirements Document

## Original Problem Statement
Build a food decision app that removes daily meal decision stress. The app focuses on solving the "everyday food decision problem" - the invisible friction that occurs when families/individuals need to decide what to eat.

## Core Requirements

### Functional
1. **Welcome/Onboarding**: Name + Email entry to personalize experience
2. **Meal Database**: 51+ Indian vegetarian meals (Breakfast, Lunch, Dinner)
3. **Recommendation Engine V2**: Hybrid model (Behavior + Freshness + Diversity + Profile preferences)
4. **3-Day Meal Planning**: Plan meals for Today, Tomorrow, and Day+2 with lazy-loaded recommendations
5. **Meal Library**: Browse all available meals with filters
6. **Meal History**: View past selections (integrated into home tabs)
7. **Admin Panel**: Hidden route at /admin for managing dishes + user analytics
8. **Profile Setup**: 3-step onboarding wizard (Diet, Food Relationship, Cuisines)

## What's Been Implemented

### 3-Day Planning (Phase 1 + 2 Complete)
- [x] 4 horizontal tabs on home page: Today, Tomorrow, Day+2, History
- [x] Today tab auto-loads recommendations on login
- [x] Tomorrow/Day+2 tabs lazy-load recommendations only when clicked
- [x] Independent meal selections per day (date-keyed localStorage: `mealPlans`)
- [x] Cross-day deduplication: top picks avoid meals selected on other days
- [x] Dynamic headers/banners per tab ("Today's picks" / "Picks for Fri, 10 Apr")
- [x] Day summary (MealDisplaySection) with per-day label and WhatsApp share
- [x] Select/Skip/Change/Info all work on any day tab
- [x] History tab shows past meals or empty state with "See all" link
- [x] Navigation simplified to 3 items: Plan, All Meals, Profile
- [ ] **Phase 3: Cross-day Smart Engine** — Backend dedup + fixation override

### Authentication
- [x] Name and Email login/registration, localStorage session persistence

### Recommendation Engine V2
- [x] Behavior Score, Freshness Score, Diversity Filter, Profile preference boost

### Admin Panel
- [x] Hidden route at /admin with JWT auth, Analytics + Add Dish

### Personalization & Profile
- [x] 3-step onboarding, Profile edit with home redirect + selective refresh

### UI/UX
- [x] Mobile-first responsive, OG meta tags, Welcome screen

## Prioritized Backlog

### P0 (Next)
- [ ] Phase 3: Cross-day smart engine (backend dedup across days, fixation override for 3-4x repeat picks)

### P1
- [ ] Connect `member_dislikes` to recommendation engine
- [ ] Train and A/B test ML model

### P2 (Future)
- [ ] Couple Mode, Weekly planning, Grocery list

### Refactoring
- [ ] Break App.js (~3575 lines) into page components
- [ ] Split server.py (~3064 lines) into FastAPI routers

## Credentials
- **Main App**: Any name + valid email
- **Admin Panel**: pallav.modi@gmail.com / Khuma83@

---
*Last Updated: April 2026 - Phase 2 (Multi-day Planning) Complete*
