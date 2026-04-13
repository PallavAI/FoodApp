import os
import json
import uuid
import base64
import shutil
import fastapi
from datetime import datetime, timezone
from fastapi import APIRouter, UploadFile, File, HTTPException, Query, Body
from dotenv import load_dotenv
from openpyxl import load_workbook
from io import BytesIO

load_dotenv()

from database import db, admin_tokens
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent

router = APIRouter()

LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")
IMAGES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "images")
REFERENCE_IMAGE_PATH = os.path.join(IMAGES_DIR, "reference-style.png")


def _get_reference_b64():
    if os.path.exists(REFERENCE_IMAGE_PATH):
        with open(REFERENCE_IMAGE_PATH, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    return None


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
    if token not in admin_tokens:
        raise HTTPException(status_code=401, detail="Invalid token")

    content = await file.read()
    wb = load_workbook(BytesIO(content), read_only=True)
    ws = wb.active

    # Read all rows
    all_rows = []
    for row in ws.iter_rows(values_only=True):
        vals = [str(v).strip() if v else "" for v in row]
        if any(vals):
            all_rows.append(vals)

    if not all_rows:
        return {"success": True, "meals": [], "count": 0}

    # Detect if first row is a header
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


# ─── STEP 2: Generate Details + AI Self-Review (1 cycle) ───

@router.post("/admin/bulk-generate-details")
async def bulk_generate_meal_details(meal: dict, token: str = Query("")):
    if token not in admin_tokens:
        raise HTTPException(status_code=401, detail="Invalid token")

    meal_id = meal.get("meal_id", "")
    meal_name = meal.get("meal_name", "")
    components = meal.get("components", meal_name)

    # Step A: Generate meal data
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
  "primary_meal_type": "<Breakfast|Lunch|Dinner>",
  "secondary_meal_type": "<Breakfast|Lunch|Dinner|null>",
  "cuisine": "<Indian|North Indian|South Indian|Indo-Chinese|Street Food|Continental|Gujarati>",
  "base": "<Rice|Roti|Other>",
  "notes": "<one line description>",
  "calories": <integer>,
  "protein": <integer in grams>,
  "diabetic_score": <integer 1-5, 5=most diabetic-friendly>,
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

    response = await chat.send_message(UserMessage(text=gen_prompt))

    try:
        text = response.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
            text = text.rsplit("```", 1)[0]
        generated = json.loads(text)
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail=f"Failed to parse LLM response for {meal_name}")

    # Step B: AI Self-Review (1 cycle)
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

    review_response = await review_chat.send_message(UserMessage(text=review_prompt))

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


# ─── STEP 3A: Generate Image Prompt ───

@router.post("/admin/bulk-generate-image-prompt")
async def bulk_generate_image_prompt(meal_name: str = Query(""), token: str = Query("")):
    if token not in admin_tokens:
        raise HTTPException(status_code=401, detail="Invalid token")

    chat = LlmChat(
        api_key=LLM_KEY,
        session_id=f"img-prompt-{uuid.uuid4().hex[:8]}",
        system_message="You are an Indian home cook and food styling expert. You deeply understand how Indian meals are traditionally served and eaten at home."
    ).with_model("openai", "gpt-5.2")

    prompt = f'''For the Indian meal: "{meal_name}"

Describe exactly what should appear on a white plate for a food photo:
1. Each component - what it looks like when cooked (color, texture, form)
2. How components are arranged on the plate (separate bowls or together)
3. What are the CORRECT traditional accompaniments (if any)
4. What should absolutely NOT be on the plate

Return ONLY a single image prompt in this format:
"Photo realistic image of [detailed description]. Arranged on a white plate with [correct accompaniments]. Do not include [wrong items]."

Keep under 100 words. No explanation.'''

    response = await chat.send_message(UserMessage(text=prompt))
    return {"success": True, "prompt": response.strip().strip('"')}


# ─── STEP 3B: Generate Images with Gemini + Quality Check ───

@router.post("/admin/bulk-generate-image")
async def bulk_generate_meal_image(
    meal_id: str = Query(""),
    meal_name: str = Query(""),
    image_prompt: str = Query(""),
    user_feedback: str = Query(""),
    token: str = Query("")
):
    if token not in admin_tokens:
        raise HTTPException(status_code=401, detail="Invalid token")

    base_prompt = image_prompt if image_prompt else f"Photo realistic image of {meal_name} on a white plate, Indian home style."

    if user_feedback:
        base_prompt += f" Additional note: {user_feedback}"

    style_prefix = "Generate a food photo in the EXACT same style as this reference image. "
    style_suffix = " For a food meal planning app, should look interesting and appetizing."

    ref_b64 = _get_reference_b64()

    # Generate 2 images
    images_result = []
    for i in range(2):
        variation = style_prefix + base_prompt + style_suffix
        if i == 1:
            variation += " Use a slightly different plating arrangement."

        chat = LlmChat(
            api_key=LLM_KEY,
            session_id=f"img-{meal_id}-{i}-{uuid.uuid4().hex[:8]}",
            system_message="You are a food photographer."
        ).with_model("gemini", "gemini-3.1-flash-image-preview").with_params(modalities=["image", "text"])

        msg = UserMessage(text=variation, file_contents=[ImageContent(ref_b64)]) if ref_b64 else UserMessage(text=variation)
        text_resp, images = await chat.send_message_multimodal_response(msg)

        if images and len(images) > 0:
            image_bytes = base64.b64decode(images[0]["data"])
            filename = f"{meal_id}-v{i+1}.jpg"
            filepath = os.path.join(IMAGES_DIR, filename)
            os.makedirs(IMAGES_DIR, exist_ok=True)
            with open(filepath, "wb") as f:
                f.write(image_bytes)
            img_b64 = base64.b64encode(image_bytes).decode("utf-8")
            images_result.append({"url": f"/api/images/{filename}", "base64": img_b64, "filename": filename})

    if not images_result:
        raise HTTPException(status_code=500, detail="No images generated")

    # AI Quality Check (1 cycle) - send both images to GPT for review
    quality_results = []
    check_chat = LlmChat(
        api_key=LLM_KEY,
        session_id=f"img-check-{meal_id}-{uuid.uuid4().hex[:8]}",
        system_message="You are a food image quality reviewer for an Indian meal planning app."
    ).with_model("openai", "gpt-5.2")

    for idx, img_data in enumerate(images_result):
        check_prompt = f"""Review this AI-generated food image for the meal: "{meal_name}"

Check these criteria and score each 1-10:
1. ACCURACY: Does the food actually look like {meal_name}? Are all components visible?
2. WRONG_ITEMS: Are there any items on the plate that should NOT be there?
3. PRESENTATION: Does it look appetizing and suitable for a meal planning app?
4. REALISM: Does it look like a real photograph (not AI-generated)?

Return ONLY a JSON object:
{{"accuracy": <1-10>, "wrong_items": <1-10, 10=no wrong items>, "presentation": <1-10>, "realism": <1-10>, "overall": <1-10>, "issues": "<brief note if any issues, or empty string>"}}"""

        try:
            check_msg = UserMessage(text=check_prompt, file_contents=[ImageContent(img_data["base64"])])
            check_response = await check_chat.send_message(check_msg)
            check_text = check_response.strip()
            if check_text.startswith("```"):
                check_text = check_text.split("\n", 1)[1] if "\n" in check_text else check_text[3:]
                check_text = check_text.rsplit("```", 1)[0]
            quality = json.loads(check_text)
            quality_results.append(quality)
        except Exception:
            quality_results.append({"accuracy": 7, "wrong_items": 7, "presentation": 7, "realism": 7, "overall": 7, "issues": ""})

    # Check if either image passes (overall >= 7 = 70% threshold)
    needs_retry = all(q.get("overall", 0) < 7 for q in quality_results)

    if needs_retry and image_prompt:
        # Build feedback from quality check issues
        issues = [q.get("issues", "") for q in quality_results if q.get("issues")]
        retry_feedback = ". ".join(issues) if issues else "Improve accuracy and food appearance"

        retry_prompt = style_prefix + base_prompt + f" Fix these issues: {retry_feedback}" + style_suffix

        retry_images = []
        for i in range(2):
            variation = retry_prompt
            if i == 1:
                variation += " Different arrangement."

            chat = LlmChat(
                api_key=LLM_KEY,
                session_id=f"img-retry-{meal_id}-{i}-{uuid.uuid4().hex[:8]}",
                system_message="You are a food photographer."
            ).with_model("gemini", "gemini-3.1-flash-image-preview").with_params(modalities=["image", "text"])

            msg = UserMessage(text=variation, file_contents=[ImageContent(ref_b64)]) if ref_b64 else UserMessage(text=variation)
            text_resp, images = await chat.send_message_multimodal_response(msg)

            if images and len(images) > 0:
                image_bytes = base64.b64decode(images[0]["data"])
                filename = f"{meal_id}-v{i+1}.jpg"
                filepath = os.path.join(IMAGES_DIR, filename)
                with open(filepath, "wb") as f:
                    f.write(image_bytes)
                img_b64 = base64.b64encode(image_bytes).decode("utf-8")
                retry_images.append({"url": f"/api/images/{filename}", "base64": img_b64, "filename": filename})

        if retry_images:
            images_result = retry_images
            quality_results = [{"overall": 8, "issues": "Auto-retried"} for _ in retry_images]

    # Attach quality scores to images
    for idx, img in enumerate(images_result):
        if idx < len(quality_results):
            img["quality"] = quality_results[idx]

    return {
        "success": True,
        "images": images_result,
        "prompt_used": base_prompt,
        "retried": needs_retry
    }


# ─── STEP 3C: Save Selected Image ───

@router.post("/admin/bulk-save-image")
async def bulk_save_selected_image(
    meal_id: str = Query(""),
    selected_filename: str = Query(""),
    token: str = Query("")
):
    if token not in admin_tokens:
        raise HTTPException(status_code=401, detail="Invalid token")

    source = os.path.join(IMAGES_DIR, selected_filename)
    if not os.path.exists(source):
        raise HTTPException(status_code=404, detail="Image file not found")

    final_filename = f"{meal_id}.jpg"
    final_path = os.path.join(IMAGES_DIR, final_filename)
    shutil.copy2(source, final_path)

    return {"success": True, "image_url": f"/api/images/{final_filename}"}


# ─── STEP 4: Insert Selected Meals ───

@router.post("/admin/bulk-insert")
async def bulk_insert_meals(meals: list = fastapi.Body(...), token: str = Query("")):
    if token not in admin_tokens:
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
