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
1. **Meal Database**: Store Indian meals (Breakfast, Lunch, Dinner)
2. **Recommendation Engine**: Rule-based suggestions based on:
   - Meal type (breakfast/lunch/dinner)
   - Day of week
   - Meal category (light/medium/heavy)
   - Prep time
3. **Today's Suggestions**: Show 3 meals for the day
4. **Meal Library**: Browse all available meals

### Non-Functional
- Modern, minimal UI
- Calm, supportive design (Sukoon theme)
- Mobile responsive
- Fast load times

## What's Been Implemented ✅

### Backend (FastAPI + MongoDB)
- [x] Meal CRUD operations
- [x] Rule-based recommendation engine
- [x] Today's suggestions API
- [x] Database seeding with 16 Indian meals
- [x] Day-of-week aware recommendations

### Frontend (React)
- [x] Home page with daily suggestions
- [x] Meal Library with filter tabs
- [x] Refresh individual meals
- [x] "Decide for me" quick action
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

## Success Metrics
- Daily food decisions feel quiet and predictable
- No decision fatigue at meal times
- If the day ends without a food argument, product has succeeded
