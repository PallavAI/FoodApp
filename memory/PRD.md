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
- Prefers traditional Indian home-cooked meals

## Core Requirements

### Functional
1. **Welcome/Onboarding**: Simple name entry to personalize experience
2. **Meal Database**: Store Indian meals (Breakfast, Lunch, Dinner)
3. **Recommendation Engine**: Rule-based suggestions based on meal type & day
4. **Tinder-style Swipe**: Select meal type → Swipe through 3 options
5. **Meal Library**: Browse all available meals with filters

### Non-Functional
- Modern, minimal UI (Sukoon theme)
- Calm, supportive design
- Mobile responsive
- Fast load times

## What's Been Implemented ✅

### Welcome Page (v2)
- [x] Personalized name entry
- [x] 3 benefits showcase
- [x] localStorage persistence
- [x] Personalized greetings

### Tinder-style Flow
- [x] Meal type selector (Breakfast, Lunch, Dinner)
- [x] Swipeable meal cards (3 options)
- [x] Like/Skip functionality
- [x] **Meal Detail Page** with full info
- [x] "Keep Browsing" option
- [x] "Make This Today" selection

### Home Screen
- [x] Shows selected meals under each type
- [x] Green checkmarks on selected meals
- [x] "Today's Plan" summary at bottom
- [x] Can tap to change selections
- [x] Persists selections per day

### Backend (FastAPI + MongoDB)
- [x] Meal CRUD operations
- [x] Rule-based recommendation engine
- [x] Today's suggestions API
- [x] Database seeding with 16 Indian meals

### Frontend (React)
- [x] Welcome/Login page
- [x] Tinder-style swipe interface
- [x] Meal Detail Page
- [x] Meal Library with filter tabs
- [x] Responsive design
- [x] Sukoon (Peace) design system

### Database
- 16 meals seeded (6 breakfast, 5 lunch, 5 dinner)
- Each meal has: name, Hindi name, description, prep time, category, tags

## Prioritized Backlog

### P0 (Next Sprint)
- [ ] User preferences storage (dietary restrictions)
- [ ] Meal history tracking (avoid repetition)
- [ ] "Not today" button to skip suggestion

### P1 (Future)
- [ ] Weekly meal planning view
- [ ] Grocery list generation
- [ ] Favorite meals marking
- [ ] Add custom meals

### P2 (Nice to Have)
- [ ] Recipe details view
- [ ] Seasonal meal recommendations
- [ ] Festival-specific suggestions
- [ ] Family meal sharing

## Tech Stack
- **Frontend**: React, Tailwind CSS, Shadcn UI
- **Backend**: FastAPI, Python
- **Database**: MongoDB
- **Fonts**: Playfair Display + Manrope

## User Flow
1. Welcome Page → Enter name
2. Meal Type Selector → Choose Breakfast/Lunch/Dinner
3. Swipe Interface → Browse 3 options, swipe right to like
4. **Meal Detail Page** → See full info, "Keep Browsing" or "Make This Today"
5. Home Screen → Shows selected meal under that type with checkmark
6. Repeat for other meals or tap to change selection

## Success Metrics
- Daily food decisions feel quiet and predictable
- No decision fatigue at meal times
- If the day ends without a food argument, product has succeeded
