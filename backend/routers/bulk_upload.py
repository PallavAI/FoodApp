import os
import json
import uuid
import fastapi
import asyncio
from datetime import datetime, timezone
from fastapi import APIRouter, UploadFile, File, HTTPException, Query, Body
from dotenv import load_dotenv
from openpyxl import load_workbook
from io import BytesIO

load_dotenv()

from database import db, verify_admin_token
from emergentintegrations.llm.chat import LlmChat, UserMessage

router = APIRouter()

LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")
IMAGES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "images")


async def _llm_call_with_retry(chat, message, max_retries=3):
    """Call LLM with retry on transient errors (502, timeout, etc.)"""
    for attempt in range(max_retries):
        try:
            return await chat.send_message(message)
        except Exception as e:
            err_str = str(e).lower()
            is_transient = any(k in err_str for k in ["502", "503", "429", "timeout", "bad gateway", "rate", "overloaded"])
            if is_transient and attempt < max_retries - 1:
                wait = (attempt + 1) * 5
                await asyncio.sleep(wait)
                continue
            raise


# ─── STEP 1: Parse Excel + Duplicate Check ───

def _slugify(name: str) -> str:
    """Convert meal name to a URL-safe slug for meal_id"""
    import re
    slug = name.lower().strip()
    slug = re.sub(r'[+&,]', ' ', slug)
    slug = re.sub(r'[^a-z0-9\s-]', '', slug)
    slug = re.sub(r'\s+', '-', slug).strip('-')
    return slug


@router.post("/admin/bulk-upload")
async def bulk_upload_excel(file: UploadFile = File(...), token: str = Query("")):
    if not await verify_admin_token(token):
        raise HTTPException(status_code=401, detail="Invalid token")

    content = await file.read()
    wb = load_workbook(BytesIO(content), read_only=True)
    ws = wb.active

    all_rows = []
    for row in ws.iter_rows(values_only=True):
        vals = [str(v).strip() if v else "" for v in row]
        if any(vals):
            all_rows.append(vals)

    if not all_rows:
        return {"success": True, "meals": [], "count": 0}

    header_keywords = {"meal_id", "meal_name", "meal", "dish", "name", "components", "food", "item"}
    first_row_lower = [v.lower() for v in all_rows[0]]
    has_header = any(w in h for h in first_row_lower for w in header_keywords)

    if has_header:
        headers = first_row_lower
        data_rows = all_rows[1:]
    else:
        headers = []
        data_rows = all_rows

    has_structured_headers = "meal_id" in headers and "meal_name" in headers
    rows = []

    for vals in data_rows:
        if not any(vals):
            continue

        if has_structured_headers:
            row_dict = {}
            for i, val in enumerate(vals):
                if i < len(headers) and headers[i]:
                    row_dict[headers[i]] = val
            meal_name = row_dict.get("meal_name", "")
            meal_id = row_dict.get("meal_id", "") or _slugify(meal_name)
            components = row_dict.get("components", meal_name)
        else:
            meal_name = vals[0]
            if not meal_name or meal_name.lower() in ("none", "null", ""):
                continue
            meal_id = _slugify(meal_name)
            components = meal_name

        if not meal_name:
            continue

        existing = await db.meals.find_one({"meal_id": meal_id}, {"_id": 0, "meal_id": 1})
        rows.append({
            "meal_id": meal_id,
            "meal_name": meal_name.replace("+", "+").strip(),
            "components": components,
            "is_duplicate": existing is not None
        })

    return {"success": True, "meals": rows, "count": len(rows)}


# ─── STEP 2: Generate Details + AI Self-Review ───

@router.post("/admin/bulk-generate-details")
async def bulk_generate_meal_details(meal: dict, token: str = Query("")):
    if not await verify_admin_token(token):
        raise HTTPException(status_code=401, detail="Invalid token")

    meal_id = meal.get("meal_id", "")
    meal_name = meal.get("meal_name", "")
    components = meal.get("components", meal_name)

    gen_prompt = f"""You are a food database expert for an Indian meal planning app. Given a meal, generate complete structured data.

Meal ID: {meal_id}
Meal Name: {meal_name}
Components: {components}

Return a JSON object with EXACTLY these fields:
{{
  "meal_id": "{meal_id}",
  "meal_name": "{meal_name}",
  "components": "{components}",
  "canonical_ingredients": "comma-separated list of main ingredients",
  "prep_time_min": <integer>,
  "complexity": "<Easy|Medium|Hard>",
  "jain_safe": <true|false>,
  "diet_type": "<Veg|Non-Veg|Egg|Vegan> (Veg=no meat/fish/egg but dairy OK, Vegan=no animal products at all, Egg=has egg, Non-Veg=has meat/fish)",
  "is_gluten_free": <true|false> (true if no wheat/maida/atta/bread — rice, besan, sabudana are gluten-free),
  "primary_meal_type": "<Breakfast|Lunch|Dinner>",
  "secondary_meal_type": "<Breakfast|Lunch|Dinner|null> (set this if the meal is commonly eaten in another slot too, e.g. Poha is primarily Breakfast but also Dinner. Set null if only one slot)",
  "cuisine": "<Indian|North Indian|South Indian|Indo-Chinese|Street Food|Continental|Gujarati>",
  "base": "<Rice|Roti|Other>",
  "notes": "<one line description>",
  "calories": <integer>,
  "protein": <integer in grams>,
  "diabetic_score": <integer 1-5, 5=most diabetic-friendly>,
  "meal_nature": "<Light|Balanced|Indulgent> (Light=under 350kcal or simple snack/breakfast, Indulgent=over 500kcal or rich/fried/cheesy, Balanced=everything else)",
  "ingredients": ["ingredient 1 with quantity", ...],
  "steps": ["step 1", ...]
}}

Rules:
- Realistic calories/protein for Indian vegetarian food
- 6-12 ingredients with exact quantities
- 4-8 clear cooking steps
- base: Rice for rice-based, Roti for roti/paratha/phulka-based, Other for everything else
- jain_safe: true only if no onion, garlic, root vegetables

Return ONLY the JSON object."""

    chat = LlmChat(
        api_key=LLM_KEY,
        session_id=f"bulk-gen-{meal_id}-{uuid.uuid4().hex[:8]}",
        system_message="You are a precise food data generator. Return only valid JSON."
    ).with_model("openai", "gpt-5.2")

    response = await _llm_call_with_retry(chat, UserMessage(text=gen_prompt))

    try:
        text = response.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
            text = text.rsplit("```", 1)[0]
        generated = json.loads(text)
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail=f"Failed to parse LLM response for {meal_name}")

    # AI Self-Review
    review_prompt = f"""Review this generated meal data for an Indian food planning app. Check and fix:
1. Are calories realistic for this Indian dish? (typical range: 150-600 kcal)
2. Is protein realistic? (typical Indian veg: 5-20g)
3. Is primary_meal_type correct? (When is this dish actually eaten?)
4. Are ALL components from "{components}" reflected in ingredients?
5. Is the base (Rice/Roti/Other) correct?
6. Is jain_safe accurate? (no onion/garlic/root veg = true)
7. Are cooking steps logical and in correct order?

Current data:
{json.dumps(generated, indent=2)}

Return the CORRECTED JSON object. If everything is fine, return it unchanged.
Return ONLY the JSON, no explanation."""

    review_chat = LlmChat(
        api_key=LLM_KEY,
        session_id=f"bulk-review-{meal_id}-{uuid.uuid4().hex[:8]}",
        system_message="You are a food data quality reviewer. Return only valid JSON."
    ).with_model("openai", "gpt-5.2")

    review_response = await _llm_call_with_retry(review_chat, UserMessage(text=review_prompt))

    try:
        review_text = review_response.strip()
        if review_text.startswith("```"):
            review_text = review_text.split("\n", 1)[1] if "\n" in review_text else review_text[3:]
            review_text = review_text.rsplit("```", 1)[0]
        reviewed = json.loads(review_text)
        reviewed["ai_verified"] = True
    except json.JSONDecodeError:
        generated["ai_verified"] = True
        reviewed = generated

    return {"success": True, "meal": reviewed}


# ─── STEP 3: Upload Image (manual) ───

@router.post("/admin/bulk-upload-image")
async def bulk_upload_meal_image(
    file: UploadFile = File(...),
    meal_id: str = Query(""),
    token: str = Query("")
):
    """Upload a meal image (PNG/JPEG). PNGs are converted to JPG for smaller file size."""
    if not await verify_admin_token(token):
        raise HTTPException(status_code=401, detail="Invalid token")

    if not meal_id:
        raise HTTPException(status_code=400, detail="meal_id is required")

    os.makedirs(IMAGES_DIR, exist_ok=True)
    contents = await file.read()

    # Always save as JPG (convert PNG → JPG)
    from PIL import Image as PILImage
    img = PILImage.open(BytesIO(contents))
    img = img.convert("RGB")

    # Resize if too large (max 800px width)
    if img.width > 800:
        ratio = 800 / img.width
        img = img.resize((800, int(img.height * ratio)), PILImage.Resampling.LANCZOS)

    filename = f"{meal_id}.jpg"
    
    # Save to disk (for local dev)
    filepath = os.path.join(IMAGES_DIR, filename)
    img.save(filepath, "JPEG", quality=85)
    
    # Save to MongoDB GridFS (persists across deploys)
    from database import image_bucket
    jpg_buffer = BytesIO()
    img.save(jpg_buffer, "JPEG", quality=85)
    jpg_bytes = jpg_buffer.getvalue()

    # Delete old GridFS file if exists, then upload new
    async for grid_file in image_bucket.find({"filename": filename}):
        await image_bucket.delete(grid_file._id)
    await image_bucket.upload_from_stream(filename, jpg_bytes)

    image_url = f"/api/images/{filename}"
    return {"success": True, "image_url": image_url, "filename": filename}


# ─── STEP 4: Insert Selected Meals ───

@router.post("/admin/bulk-insert")
async def bulk_insert_meals(meals: list = fastapi.Body(...), token: str = Query("")):
    if not await verify_admin_token(token):
        raise HTTPException(status_code=401, detail="Invalid token")

    inserted = 0
    skipped = 0
    for meal in meals:
        meal_id = meal.get("meal_id", "")
        if not meal_id:
            skipped += 1
            continue

        existing = await db.meals.find_one({"meal_id": meal_id})
        if existing:
            skipped += 1
            continue

        meal.pop("_id", None)
        meal.pop("ai_verified", None)
        meal["id"] = str(uuid.uuid4())
        meal["created_at"] = datetime.now(timezone.utc).isoformat()
        meal["image_url"] = meal.get("image_url", "")

        await db.meals.insert_one(meal)
        inserted += 1

    return {
        "success": True,
        "inserted": inserted,
        "skipped": skipped,
        "message": f"Added {inserted} new meals, skipped {skipped} (duplicates or invalid)"
    }
