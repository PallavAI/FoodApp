# KhanaFix Recommendation Engine - Complete Technical Document

## Overview

The recommendation engine works in **two layers**:
1. **Backend (Scoring Layer)** — Scores all matching meals using a hybrid algorithm, returns a ranked list of 5 diverse meals
2. **Frontend (Display Layer)** — Shows the #1 meal, handles skip/select/undo flow, manages same-day and cross-day dedup

---

## BACKEND: Scoring Engine (V2)

### Endpoint
`GET /api/meals/personalized?meal_type=breakfast&user_email=xxx&exclude_meal_ids=id1,id2`

### Step 1: Query Matching Meals
Fetches all meals where `primary_meal_type` OR `secondary_meal_type` matches the requested type.
- Example: Requesting `breakfast` returns meals with primary="Breakfast" AND meals with secondary="Breakfast"

### Step 2: User Classification
- **New User**: < 5 total actions (likes + skips + selects). Gets soft day hints.
- **Returning User**: 5+ actions. Gets full behavior-based scoring.

### Step 3: Cross-Day Exclusion
Meals selected/shown on OTHER planning days are excluded from this day's results.
- **Exception — Fixation Override**: If a user has selected a meal 3+ times historically, it bypasses exclusion (they genuinely want it).

### Step 4: Scoring (Each meal gets a total score)

#### A. Primary vs Secondary Type Score (All users)
| Condition | Score |
|-----------|-------|
| Meal's `primary_meal_type` matches requested type | **+5** |
| Only `secondary_meal_type` matches (not primary) | **-3** |

> This ensures breakfast shows breakfast-first meals. A "Lunch" meal that can also be eaten for breakfast will rank much lower.

#### B. Behavior Score (Returning users only, 5+ interactions)
| Condition | Score |
|-----------|-------|
| User previously **selected** this meal | **+5** |
| User previously **liked** this meal | **+3** |
| Meal's cuisine matches user's #1 preferred cuisine | **+2** |
| Meal's base matches user's #1 preferred base | **+1** |
| User **skipped** this meal 1 time | **-2** |
| User **skipped** this meal 2-4 times | **-4** |
| User **skipped** this meal 5+ times | **-6** |

> Skip penalty is progressive — the more a user skips a meal, the harder it gets penalized.

#### C. Soft Day Hints (New users only, < 5 interactions)
| Day | Hint | Boosted Meals | Score |
|-----|------|---------------|-------|
| Monday, Tuesday | "light" | Poha, Upma, Idli, Sandwiches, Dalia, Uttapam, Seviyan | **+2** |
| Wednesday, Thursday | None (neutral) | No boost | 0 |
| Friday, Saturday | "indulgent" | Biryani, Paneer Butter Masala, Pav Bhaji, Pizza, Manchurian, Dosa, Puri | **+2** |
| Sunday | "comfort" | Rajma Rice, Dal Fry, Kadhi, Khichdi, Aloo Paratha, Chole Paratha, Palak Paneer | **+2** |

> Once a user crosses 5 interactions, day hints are completely ignored and pure behavior takes over.

#### D. Freshness Score (All users)
| Condition | Score |
|-----------|-------|
| User has **never seen** this meal | **+3** |
| User hasn't seen this meal in **7+ days** | **+2** |
| User **ate** this meal today | **-10** |
| User ate this meal **1-2 days ago** | **-5** |
| User ate this meal **3-4 days ago** | **-2** |
| User ate this meal **5+ days ago** | **+1** |

> Strong recency penalty prevents the same meal from appearing repeatedly. New meals get a discovery bonus.

#### E. Profile Preference Boost (All users with completed profile)
Based on the 3-step onboarding answers:

| Profile Setting | Condition | Score |
|----------------|-----------|-------|
| Food relationship = "keeping_it_light" | Meal calories <= 320 | **+1** |
| Food relationship = "watching_sugar" | Meal diabetic_score >= 4 | **+2** |
| Food relationship = "food_is_joy" | Meal complexity = "Medium" | **+1** |
| Preferred cuisines includes meal's cuisine | Always | **+1** |

### Step 5: Sort by Total Score
All meals sorted by score (highest first). Ties broken randomly.

### Step 6: Diversity Filter (Top 5)
Instead of just returning the top 5 by score, the engine ensures **variety in the base type**:

1. **First pass**: Pick the highest-scoring meal from each base type (Rice, Roti, Other) — guarantees 3 diverse picks
2. **Second pass**: Fill remaining 2 slots with the next highest-scoring meals regardless of base
3. **Re-sort**: Final 5 sorted by score again

> This prevents the user from seeing 5 rice dishes even if rice dishes have the highest scores.

### Step 7: Return
Returns all scored meals (top 5 diversified + rest sorted by score) with:
- `meal`: Full meal object
- `score`: Total score
- `reason`: Human-readable recommendation reason
- `is_personalized`: Whether behavior data was used
- `is_exploration`: Whether this is a never-seen meal

---

## FRONTEND: Display Logic

### 3-Day Planning Structure
- **Today** / **Tomorrow** / **Day After** tabs, each keyed by date string (e.g., "2026-04-10")
- Meals selected on each day are stored in `localStorage` under `mealPlans[dateStr]`
- When a new day starts, previous selections automatically shift (Friday's selections stay under "2026-04-10")

### Meal Fetching Flow (Per Day)
1. Meals for each type (breakfast, lunch, dinner) are fetched **sequentially** (not in parallel)
2. **Same-day dedup**: After fetching breakfast's top pick, that meal ID is added to an exclusion set. Lunch fetch includes it as `exclude_meal_ids`, so the same meal can't appear for both breakfast and lunch on the same day.
3. **Cross-day dedup**: All meals selected/shown on OTHER days are passed as `exclude_meal_ids` to prevent repeats across days.

### Card States
Each meal type card has two states:

**Unselected State (Recommendation)**:
- Shows the **#1 ranked meal** from the backend
- Full image card with meal name, calories, protein, prep time
- Two action buttons: Skip (X) and Select (checkmark)

**Selected State (Confirmed)**:
- Same full image card but with green border and checkmark badge
- Shows meal name + stats (calories, protein, prep time)
- One action button: Change (to re-open selection)

### Skip/Select/Undo Flow (Swipe Interface)
When user clicks Skip on a card OR clicks Change on a selected card:
1. Opens the **Meal Selection Page** (swipe view)
2. Shows all 5 recommended meals one at a time as cards
3. **Skip (X)**: Moves to next card, records a "skip" action in backend
4. **Select (checkmark)**: Confirms this meal, saves to history, returns to dashboard
5. **Undo (pill button)**: Goes back to previous card (appears after first skip)
6. If all 5 are skipped, offers "Get More Suggestions" (fetches a fresh batch, up to 2 refreshes)

### Data Enrichment
When a returning user logs in:
1. Previous selections are restored from `meal_history` API
2. If cached data (from localStorage) is missing nutrition fields, an enrichment effect auto-fetches full details from `/api/meals/{meal_id}`

### Day Rollover
- Tabs are generated fresh from `new Date()` on each render
- Friday's selections (stored under "2026-04-10") persist when Friday becomes "today"
- Old dates (before today) are cleaned from localStorage on app load
- Old selections live permanently in `meal_history` MongoDB collection (visible on History page)

---

## KEY DATABASE FIELDS USED BY THE ENGINE

| Field | Type | Used For |
|-------|------|----------|
| `meal_id` | string | Unique identifier, used in history/actions |
| `primary_meal_type` | string | Main meal type (Breakfast/Lunch/Dinner) — gets +5 boost |
| `secondary_meal_type` | string/null | Secondary type — gets -3 penalty |
| `base` | string | "Rice", "Roti", or "Other" — used in diversity filter |
| `cuisine` | string | "Indian", "South Indian", etc. — used in preference matching |
| `complexity` | string | "Easy", "Medium" — used in profile boost |
| `calories` | int | Used in "keeping_it_light" profile boost (<=320 kcal) |
| `diabetic_score` | int (1-5) | Used in "watching_sugar" profile boost (>=4) |
| `jain_safe` | bool | Available for future dietary filtering |
| `ingredients` | list[string] | Displayed on meal detail page |
| `steps` | list[string] | Displayed on meal detail page |

---

## SCORE RANGE EXAMPLES

**Best case (returning user, perfect match)**:
+5 (primary type) +5 (previously selected) +2 (preferred cuisine) +1 (preferred base) +3 (never seen) +2 (profile boost) = **+18**

**Worst case (heavily skipped, recently eaten)**:
+5 (primary type) -6 (skipped 5+ times) -10 (eaten today) -3 (secondary only) = **-14**

**Typical new user meal**:
+5 (primary type) +2 (day hint) +3 (never seen) = **+10**

---

## HOW NEW MEALS INTEGRATE

When you add new meals to the database:
1. They automatically get **+3 "never seen"** bonus for all users (freshness boost)
2. They participate in the **diversity filter** based on their `base` type
3. If they match a user's preferred cuisine, they get an additional **+1 to +2**
4. For new users, if they're in the `MEAL_CATEGORIES` lists, they get **+2 day hint** on matching days
5. The `primary_meal_type` field is critical — set it to the meal's MAIN type to get the +5 boost

> **Tip for adding meals**: Ensure a good mix of `base` types (Rice/Roti/Other) so the diversity filter has enough variety to work with. Currently the database is rice-heavy for lunch, so adding more Roti-based lunch meals will immediately improve recommendation diversity.
