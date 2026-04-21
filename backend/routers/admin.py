from fastapi import APIRouter, HTTPException, Request
from database import db, ADMIN_EMAIL, ADMIN_PASSWORD_HASH, admin_tokens, ROOT_DIR, save_admin_token, verify_admin_token, get_admin_email, image_bucket
from models.schemas import AdminLogin
from fastapi import UploadFile, File, Form
from typing import Optional
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import secrets
import uuid

router = APIRouter()


@router.post("/admin/login")
async def admin_login(credentials: AdminLogin):
    """Admin login endpoint"""
    if credentials.email.lower() != ADMIN_EMAIL.lower():
        raise HTTPException(status_code=401, detail="Invalid credentials")

    password_hash = hashlib.sha256(credentials.password.encode()).hexdigest()
    if password_hash != ADMIN_PASSWORD_HASH:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = secrets.token_hex(32)
    await save_admin_token(token, credentials.email)

    return {"success": True, "token": token, "message": "Login successful"}


@router.get("/admin/verify")
async def admin_verify(token: str):
    """Verify admin token"""
    if not await verify_admin_token(token):
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    email = await get_admin_email(token)
    return {"success": True, "email": email}


@router.post("/admin/dishes")
async def admin_create_dish(
    meal_name: str = Form(...),
    components: str = Form(...),
    primary_meal_type: str = Form(...),
    secondary_meal_type: Optional[str] = Form(None),
    cuisine: str = Form("Indian"),
    base: str = Form("Other"),
    complexity: str = Form("Easy"),
    prep_time_min: int = Form(30),
    jain_safe: bool = Form(True),
    notes: str = Form(""),
    calories: int = Form(350),
    protein: int = Form(10),
    diabetic_score: int = Form(3),
    ingredients: str = Form(""),
    steps: str = Form(""),
    token: str = Form(...),
    image: UploadFile = File(...),
):
    """Create a new dish with image upload (Admin only)"""
    if not await verify_admin_token(token):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    valid_meal_types = {"Breakfast", "Lunch", "Dinner"}
    valid_bases = {"Rice", "Roti", "Other"}
    valid_complexity = {"Easy", "Medium"}
    valid_cuisines = {"Indian", "North Indian", "South Indian", "Indo-Chinese", "Continental"}

    primary_meal_type = primary_meal_type.strip().capitalize()
    if primary_meal_type not in valid_meal_types:
        raise HTTPException(status_code=400, detail=f"Primary meal type must be one of: {', '.join(valid_meal_types)}")

    if secondary_meal_type:
        secondary_meal_type = secondary_meal_type.strip().capitalize()
        if secondary_meal_type and secondary_meal_type not in valid_meal_types:
            raise HTTPException(status_code=400, detail=f"Secondary meal type must be one of: {', '.join(valid_meal_types)}")

    if base not in valid_bases:
        raise HTTPException(status_code=400, detail=f"Base must be one of: {', '.join(valid_bases)}")
    if complexity not in valid_complexity:
        raise HTTPException(status_code=400, detail=f"Complexity must be one of: {', '.join(valid_complexity)}")
    if cuisine not in valid_cuisines:
        raise HTTPException(status_code=400, detail=f"Cuisine must be one of: {', '.join(valid_cuisines)}")
    if not meal_name.strip():
        raise HTTPException(status_code=400, detail="Meal name is required")
    if not components.strip():
        raise HTTPException(status_code=400, detail="Components are required")

    meal_id = meal_name.strip().lower().replace(" ", "-").replace("+", "-").replace("&", "-")
    meal_id = "-".join(filter(None, meal_id.split("-")))

    existing = await db.meals.find_one({"$or": [
        {"meal_id": meal_id},
        {"meal_name": {"$regex": f"^{meal_name.strip()}$", "$options": "i"}},
    ]})
    if existing:
        raise HTTPException(status_code=400, detail=f"Dish '{meal_name}' already exists")

    images_dir = ROOT_DIR / "static" / "images"
    images_dir.mkdir(parents=True, exist_ok=True)

    file_ext = ".jpg"
    if image.filename:
        ext = Path(image.filename).suffix.lower()
        if ext in [".jpg", ".jpeg", ".png", ".webp"]:
            file_ext = ext

    image_filename = f"{meal_id}{file_ext}"
    image_path = images_dir / image_filename

    try:
        from PIL import Image as PILImage
        import io

        contents = await image.read()
        img = PILImage.open(io.BytesIO(contents))
        img = img.convert("RGB")

        if img.width > 800:
            ratio = 800 / img.width
            new_size = (800, int(img.height * ratio))
            img = img.resize(new_size, PILImage.Resampling.LANCZOS)

        image_filename = f"{meal_id}.jpg"
        image_path = images_dir / image_filename
        img.save(str(image_path), "JPEG", quality=85)
    except Exception:
        with open(image_path, "wb") as f:
            f.write(contents)

    image_url = f"/api/images/{image_filename}"

    canonical = "|".join([c.strip().lower() for c in components.replace("+", ",").replace("&", ",").split(",") if c.strip()])

    ingredients_list = [line.strip() for line in ingredients.split("\n") if line.strip()] if ingredients else []
    steps_list = [line.strip() for line in steps.split("\n") if line.strip()] if steps else []

    diabetic_score = max(1, min(5, diabetic_score))

    dish = {
        "id": str(uuid.uuid4()),
        "meal_id": meal_id,
        "meal_name": meal_name.strip(),
        "components": components.strip(),
        "canonical_ingredients": canonical,
        "primary_meal_type": primary_meal_type,
        "secondary_meal_type": secondary_meal_type if secondary_meal_type else None,
        "cuisine": cuisine,
        "base": base,
        "complexity": complexity,
        "prep_time_min": prep_time_min,
        "jain_safe": jain_safe,
        "notes": notes.strip(),
        "image_url": image_url,
        "calories": calories,
        "protein": protein,
        "diabetic_score": diabetic_score,
        "ingredients": ingredients_list,
        "steps": steps_list,
        "created_at": datetime.now(timezone.utc),
    }

    await db.meals.insert_one(dish)
    dish.pop("_id", None)
    dish["created_at"] = dish["created_at"].isoformat()

    return {"success": True, "message": f"Dish '{meal_name}' created successfully", "dish": dish}


@router.get("/admin/dishes")
async def admin_list_dishes(token: str):
    """List all dishes including deactivated (Admin only)"""
    if not await verify_admin_token(token):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    dishes = await db.meals.find({}, {"_id": 0}).to_list(500)
    return {"success": True, "count": len(dishes), "dishes": dishes}


@router.put("/admin/dishes/{meal_id}")
async def admin_edit_dish(meal_id: str, token: str, updates: dict):
    """Edit a meal's fields (Admin only)"""
    if not await verify_admin_token(token):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    existing = await db.meals.find_one({"meal_id": meal_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Meal not found")

    # Only allow updating safe fields
    allowed = {
        "meal_name", "components", "canonical_ingredients", "primary_meal_type",
        "secondary_meal_type", "cuisine", "base", "complexity", "prep_time_min",
        "jain_safe", "diet_type", "is_gluten_free", "notes", "calories", "protein",
        "diabetic_score", "ingredients", "steps", "meal_nature"
    }
    clean = {k: v for k, v in updates.items() if k in allowed}
    if not clean:
        raise HTTPException(status_code=400, detail="No valid fields to update")

    clean["updated_at"] = datetime.now(timezone.utc).isoformat()
    await db.meals.update_one({"meal_id": meal_id}, {"$set": clean})

    updated = await db.meals.find_one({"meal_id": meal_id}, {"_id": 0})
    return {"success": True, "meal": updated}


@router.patch("/admin/dishes/{meal_id}/toggle-active")
async def admin_toggle_active(meal_id: str, token: str):
    """Toggle a meal's active status (Admin only)"""
    if not await verify_admin_token(token):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    existing = await db.meals.find_one({"meal_id": meal_id}, {"_id": 0, "meal_id": 1, "is_active": 1})
    if not existing:
        raise HTTPException(status_code=404, detail="Meal not found")

    current = existing.get("is_active", True)
    new_status = not current
    await db.meals.update_one({"meal_id": meal_id}, {"$set": {"is_active": new_status}})

    return {"success": True, "meal_id": meal_id, "is_active": new_status}


@router.delete("/admin/dishes/{meal_id}")
async def admin_delete_dish(meal_id: str, token: str):
    """Permanently delete a meal and its image (Admin only)"""
    if not await verify_admin_token(token):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    existing = await db.meals.find_one({"meal_id": meal_id})
    if not existing:
        raise HTTPException(status_code=404, detail="Meal not found")

    # Delete image file
    import glob
    images_dir = ROOT_DIR / "static" / "images"
    for f in glob.glob(str(images_dir / f"{meal_id}*")):
        try:
            Path(f).unlink()
        except Exception:
            pass

    await db.meals.delete_one({"meal_id": meal_id})
    return {"success": True, "message": f"Deleted {existing.get('meal_name', meal_id)}"}



@router.get("/admin/missing-images")
async def admin_missing_images(token: str):
    """Check which meals have missing images (not in GridFS or disk)"""
    if not await verify_admin_token(token):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    # Get all GridFS filenames
    gridfs_files = set()
    async for f in image_bucket.find({}):
        gridfs_files.add(f.filename)

    # Check disk too
    images_dir = ROOT_DIR / "static" / "images"
    disk_files = set()
    if images_dir.exists():
        disk_files = {f.name for f in images_dir.glob("*.jpg")}

    all_available = gridfs_files | disk_files

    meals = await db.meals.find({}, {"_id": 0, "meal_id": 1, "meal_name": 1, "image_url": 1, "is_active": 1}).to_list(500)

    missing = []
    ok = []
    for m in meals:
        url = m.get("image_url", "")
        filename = url.split("/")[-1] if "/" in url else ""
        if not url or not filename or filename not in all_available:
            missing.append({"meal_id": m["meal_id"], "meal_name": m["meal_name"], "image_url": url, "is_active": m.get("is_active", True)})
        else:
            ok.append(m["meal_name"])

    return {
        "success": True,
        "total_meals": len(meals),
        "images_ok": len(ok),
        "images_missing": len(missing),
        "missing_meals": missing,
        "gridfs_count": len(gridfs_files),
        "disk_count": len(disk_files),
    }


@router.post("/admin/classify-meal-nature")
async def admin_classify_meal_nature(token: str):
    """Auto-classify meal_nature for all meals missing it"""
    if not await verify_admin_token(token):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    light_keywords = ['sandwich', 'toast', 'poha', 'upma', 'idli', 'dalia', 'seviyan', 'uttapam', 'soup', 'chiwda', 'khichdi', 'chilla', 'salad']
    indulgent_keywords = ['biryani', 'butter masala', 'pizza', 'fried rice', 'manchurian', 'noodles', 'naan', 'puri', 'kofta', 'paneer butter', 'pav bhaji', 'bhature', 'pasta', 'burger', 'wrap']

    meals = await db.meals.find(
        {"$or": [{"meal_nature": {"$exists": False}}, {"meal_nature": None}, {"meal_nature": ""}]},
        {"_id": 0, "meal_id": 1, "meal_name": 1, "calories": 1, "complexity": 1}
    ).to_list(500)

    updated = 0
    results = []
    for m in meals:
        name_lower = m.get("meal_name", "").lower()
        cal = m.get("calories", 350)
        complexity = m.get("complexity", "Easy")

        if any(k in name_lower for k in light_keywords):
            nature = "Light"
        elif cal <= 320:
            nature = "Light"
        elif any(k in name_lower for k in indulgent_keywords):
            nature = "Indulgent"
        elif cal >= 500:
            nature = "Indulgent"
        elif complexity == "Medium" and cal >= 450:
            nature = "Indulgent"
        else:
            nature = "Balanced"

        await db.meals.update_one({"meal_id": m["meal_id"]}, {"$set": {"meal_nature": nature}})
        results.append({"meal_name": m["meal_name"], "meal_nature": nature, "calories": cal})
        updated += 1

    return {"success": True, "updated": updated, "meals": results}


@router.delete("/admin/test-users")
async def admin_delete_test_users(token: str):
    """Delete test/dummy users and their associated data"""
    if not await verify_admin_token(token):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    test_keywords_pattern = "test|mobile|desktop|center|small|height|image|plan|verify|final|phone|playwright"

    all_users = await db.users.find({}, {"_id": 0, "email": 1, "name": 1}).to_list(1000)

    test_emails = []
    for u in all_users:
        email = u.get("email", "").lower()
        name = u.get("name", "").lower()
        if "example.com" in email:
            test_emails.append(u["email"])
        elif any(kw in name or kw in email for kw in test_keywords_pattern.split("|")):
            history_count = await db.meal_history.count_documents({"user_email": u["email"]})
            if history_count == 0:
                test_emails.append(u["email"])

    if not test_emails:
        return {"success": True, "deleted": 0, "message": "No test users found"}

    users_result = await db.users.delete_many({"email": {"$in": test_emails}})
    actions_result = await db.user_actions.delete_many({"user_email": {"$in": test_emails}})
    history_result = await db.meal_history.delete_many({"user_email": {"$in": test_emails}})

    return {
        "success": True,
        "deleted": users_result.deleted_count,
        "message": f"Removed {users_result.deleted_count} test users",
        "details": {
            "users_deleted": users_result.deleted_count,
            "actions_deleted": actions_result.deleted_count,
            "history_deleted": history_result.deleted_count,
        },
    }


@router.get("/admin/analytics")
async def admin_analytics(token: str):
    """Simple user analytics for admin dashboard"""
    if not await verify_admin_token(token):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    now = datetime.now(timezone.utc)

    users = await db.users.find({}, {"_id": 0}).to_list(1000)

    actions_pipeline = [
        {"$group": {
            "_id": "$user_email",
            "total_actions": {"$sum": 1},
            "last_active": {"$max": "$timestamp"},
            "likes": {"$sum": {"$cond": [{"$eq": ["$action_type", "like"]}, 1, 0]}},
            "skips": {"$sum": {"$cond": [{"$eq": ["$action_type", "skip"]}, 1, 0]}},
            "selects": {"$sum": {"$cond": [{"$eq": ["$action_type", "select"]}, 1, 0]}},
        }},
    ]
    action_stats = {doc["_id"]: doc async for doc in db.user_actions.aggregate(actions_pipeline)}

    history_pipeline = [
        {"$group": {
            "_id": "$user_email",
            "meals_selected": {"$sum": 1},
            "last_selection": {"$max": "$date"},
            "meal_names": {"$addToSet": "$meal_name"},
        }},
    ]
    history_stats = {doc["_id"]: doc async for doc in db.meal_history.aggregate(history_pipeline)}

    popular_pipeline = [
        {"$group": {"_id": "$meal_name", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
        {"$limit": 1},
    ]
    popular_meals = await db.meal_history.aggregate(popular_pipeline).to_list(1)
    most_popular = popular_meals[0]["_id"] if popular_meals else "N/A"

    user_analytics = []
    active_count = 0
    dormant_count = 0
    inactive_count = 0
    total_meals_selected = 0

    for user in users:
        email = user.get("email", "")
        name = user.get("name", "Unknown")
        created_at = user.get("created_at", "")

        a_stats = action_stats.get(email, {})
        h_stats = history_stats.get(email, {})

        total_actions = a_stats.get("total_actions", 0)
        meals_selected = h_stats.get("meals_selected", 0)
        meal_names = h_stats.get("meal_names", [])
        total_meals_selected += meals_selected

        last_active_str = a_stats.get("last_active", "")
        last_selection = h_stats.get("last_selection", "")

        last_active_dt = None
        for dt_str in [last_active_str, last_selection]:
            if dt_str:
                try:
                    if isinstance(dt_str, datetime):
                        last_active_dt = dt_str if dt_str.tzinfo else dt_str.replace(tzinfo=timezone.utc)
                    else:
                        parsed = datetime.fromisoformat(str(dt_str).replace("Z", "+00:00"))
                        if not parsed.tzinfo:
                            parsed = parsed.replace(tzinfo=timezone.utc)
                        if last_active_dt is None or parsed > last_active_dt:
                            last_active_dt = parsed
                except (ValueError, TypeError):
                    pass

        if last_active_dt:
            days_inactive = (now - last_active_dt).days
        else:
            try:
                if isinstance(created_at, datetime):
                    ca = created_at if created_at.tzinfo else created_at.replace(tzinfo=timezone.utc)
                else:
                    ca = datetime.fromisoformat(str(created_at).replace("Z", "+00:00"))
                    if not ca.tzinfo:
                        ca = ca.replace(tzinfo=timezone.utc)
                days_inactive = (now - ca).days
            except (ValueError, TypeError):
                days_inactive = 999

        if days_inactive <= 7:
            status = "active"
            active_count += 1
        elif days_inactive <= 30:
            status = "dormant"
            dormant_count += 1
        else:
            status = "inactive"
            inactive_count += 1

        user_analytics.append({
            "name": name,
            "email": email,
            "created_at": str(created_at)[:10] if created_at else "N/A",
            "total_actions": total_actions,
            "likes": a_stats.get("likes", 0),
            "skips": a_stats.get("skips", 0),
            "meals_selected": meals_selected,
            "meal_names": meal_names[:10],
            "last_active": last_active_dt.isoformat() if last_active_dt else "Never",
            "days_inactive": days_inactive,
            "status": status,
        })

    status_order = {"active": 0, "dormant": 1, "inactive": 2}
    user_analytics.sort(key=lambda u: (status_order.get(u["status"], 3), u["days_inactive"]))

    total_users = len(users)
    avg_meals = round(total_meals_selected / total_users, 1) if total_users > 0 else 0

    return {
        "success": True,
        "summary": {
            "total_users": total_users,
            "active": active_count,
            "dormant": dormant_count,
            "inactive": inactive_count,
            "avg_meals_per_user": avg_meals,
            "most_popular_meal": most_popular,
        },
        "users": user_analytics,
    }



@router.post("/admin/reset-users")
async def admin_reset_all_user_activity(token: str = ""):
    """Reset all user activity data for V2 launch. Keeps user accounts and member profiles intact."""
    if not await verify_admin_token(token):
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    history_result = await db.meal_history.delete_many({})
    actions_result = await db.user_actions.delete_many({})

    # Clear user_seen_meals if it exists
    seen_result_count = 0
    try:
        seen_result = await db.user_seen_meals.delete_many({})
        seen_result_count = seen_result.deleted_count
    except Exception:
        pass

    # Reset preferences_completed on members so they redo onboarding
    members_result = await db.members.update_many(
        {},
        {"$set": {"preferences_completed": False}}
    )

    return {
        "success": True,
        "message": "All user activity reset for V2 launch",
        "details": {
            "history_deleted": history_result.deleted_count,
            "actions_deleted": actions_result.deleted_count,
            "seen_meals_deleted": seen_result_count,
            "members_reset": members_result.modified_count,
        },
    }
