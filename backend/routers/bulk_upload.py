import os
import json
import uuid
import base64
import fastapi
from datetime import datetime, timezone
from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from dotenv import load_dotenv
from openpyxl import load_workbook
from io import BytesIO

load_dotenv()

from database import db, admin_tokens
from emergentintegrations.llm.chat import LlmChat, UserMessage
from emergentintegrations.llm.openai.image_generation import OpenAIImageGeneration

router = APIRouter()

LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")
IMAGES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "static", "images")


@router.post("/admin/bulk-upload")
async def bulk_upload_excel(file: UploadFile = File(...), token: str = Query("")):
    """Parse uploaded Excel file and return rows with basic meal info"""
    if token not in admin_tokens:
        raise HTTPException(status_code=401, detail="Invalid token")

    content = await file.read()
    wb = load_workbook(BytesIO(content), read_only=True)
    ws = wb.active

    headers = [str(cell.value).strip().lower() if cell.value else "" for cell in ws[1]]
    rows = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        row_dict = {}
        for i, val in enumerate(row):
            if i < len(headers) and headers[i]:
                row_dict[headers[i]] = str(val).strip() if val else ""
        if row_dict.get("meal_id") and row_dict.get("meal_name"):
            rows.append(row_dict)

    return {"success": True, "meals": rows, "count": len(rows)}


@router.post("/admin/bulk-generate-details")
async def bulk_generate_meal_details(meal: dict, token: str = Query("")):
    """Use GPT-5.2 to generate full meal schema from basic info"""
    if token not in admin_tokens:
        raise HTTPException(status_code=401, detail="Invalid token")

    meal_id = meal.get("meal_id", "")
    meal_name = meal.get("meal_name", "")
    components = meal.get("components", meal_name)

    prompt = f"""You are a food database expert for an Indian meal planning app. Given a meal, generate complete structured data.

Meal ID: {meal_id}
Meal Name: {meal_name}
Components: {components}

Return a JSON object with EXACTLY these fields:
{{
  "meal_id": "{meal_id}",
  "meal_name": "{meal_name}",
  "components": "{components}",
  "canonical_ingredients": "comma-separated list of main ingredients",
  "prep_time_min": <integer, total cooking time in minutes>,
  "complexity": "<Easy|Medium|Hard>",
  "jain_safe": <true|false>,
  "primary_meal_type": "<Breakfast|Lunch|Dinner>",
  "secondary_meal_type": "<Breakfast|Lunch|Dinner|null>",
  "cuisine": "<Indian|North Indian|South Indian|Indo-Chinese|Street Food|Continental|Gujarati>",
  "base": "<Rice|Roti|Other>",
  "notes": "<one line description>",
  "calories": <integer>,
  "protein": <integer in grams>,
  "diabetic_score": <integer 1-5, where 5 is most diabetic-friendly>,
  "ingredients": ["ingredient 1 with quantity", "ingredient 2 with quantity", ...],
  "steps": ["step 1", "step 2", ...]
}}

Rules:
- Be realistic with calories and protein values for Indian vegetarian food
- ingredients should have 6-12 items with exact quantities
- steps should have 4-8 clear cooking instructions
- primary_meal_type is the MAIN type this dish is eaten as
- secondary_meal_type is optional, set to null if not applicable
- base: Rice for rice-based, Roti for roti/paratha/phulka-based, Other for everything else
- jain_safe: true only if no onion, garlic, root vegetables

Return ONLY the JSON object, no markdown, no explanation."""

    chat = LlmChat(
        api_key=LLM_KEY,
        session_id=f"bulk-gen-{meal_id}-{uuid.uuid4().hex[:8]}",
        system_message="You are a precise food data generator. Return only valid JSON."
    ).with_model("openai", "gpt-5.2")

    response = await chat.send_message(UserMessage(text=prompt))

    # Parse the JSON from the response
    try:
        # Strip markdown code fences if present
        text = response.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
            text = text.rsplit("```", 1)[0]
        generated = json.loads(text)
    except json.JSONDecodeError:
        raise HTTPException(status_code=500, detail=f"Failed to parse LLM response for {meal_name}")

    return {"success": True, "meal": generated}


@router.post("/admin/bulk-generate-image")
async def bulk_generate_meal_image(
    meal_id: str = Query(""),
    meal_name: str = Query(""),
    custom_prompt: str = Query(""),
    token: str = Query("")
):
    """Generate a food image for a meal using GPT Image 1"""
    if token not in admin_tokens:
        raise HTTPException(status_code=401, detail="Invalid token")

    if custom_prompt:
        prompt = custom_prompt
    else:
        prompt = f"Professional food photography of {meal_name}, traditional Indian cuisine. Dark charcoal matte background, white ceramic plate with textured rim. Soft directional lighting from the left, shallow depth of field. Warm vibrant colors, slightly elevated three-quarter angle view. Small accompaniment bowls nearby. Fresh garnish with coriander. Rich saturated colors, appetizing texture detail, food magazine editorial quality. No text or watermarks."

    image_gen = OpenAIImageGeneration(api_key=LLM_KEY)
    images = await image_gen.generate_images(
        prompt=prompt,
        model="gpt-image-1",
        number_of_images=1
    )

    if not images or len(images) == 0:
        raise HTTPException(status_code=500, detail="No image generated")

    # Save to disk
    filename = f"{meal_id}.jpg"
    filepath = os.path.join(IMAGES_DIR, filename)
    os.makedirs(IMAGES_DIR, exist_ok=True)
    with open(filepath, "wb") as f:
        f.write(images[0])

    # Also return base64 for preview
    image_b64 = base64.b64encode(images[0]).decode("utf-8")

    return {
        "success": True,
        "image_url": f"/api/images/{filename}",
        "image_base64": image_b64,
        "prompt_used": prompt
    }


@router.post("/admin/bulk-insert")
async def bulk_insert_meals(meals: list = fastapi.Body(...), token: str = Query("")):
    """Insert multiple validated meals into the database"""
    if token not in admin_tokens:
        raise HTTPException(status_code=401, detail="Invalid token")

    inserted = 0
    skipped = 0
    for meal in meals:
        meal_id = meal.get("meal_id", "")
        if not meal_id:
            skipped += 1
            continue

        # Check if meal already exists
        existing = await db.meals.find_one({"meal_id": meal_id})
        if existing:
            skipped += 1
            continue

        # Clean and prepare
        meal.pop("_id", None)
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
