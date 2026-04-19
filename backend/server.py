from fastapi import FastAPI, APIRouter
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from starlette.middleware.cors import CORSMiddleware
from database import db, client, ROOT_DIR
from routers import auth, meals, history, actions, admin, ml, members, bulk_upload
import os
import logging

# Create the main app
app = FastAPI()

# Mount static files for serving images
static_dir = ROOT_DIR / "static"
if static_dir.exists():
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")


# Image serving endpoint
@api_router.get("/images/{image_name}")
async def serve_image(image_name: str):
    """Serve meal images — checks MongoDB GridFS first, then falls back to disk"""
    from fastapi import HTTPException
    from fastapi.responses import Response
    from database import image_bucket
    import io

    # Try GridFS first (persistent across deploys)
    try:
        grid_out = await image_bucket.open_download_stream_by_name(image_name)
        data = await grid_out.read()
        if data:
            return Response(
                content=data,
                media_type="image/jpeg",
                headers={"Cache-Control": "public, max-age=86400"},
            )
    except Exception:
        pass  # Not in GridFS, try disk

    # Fall back to disk (local dev / legacy images)
    image_path = ROOT_DIR / "static" / "images" / image_name
    if image_path.exists():
        return FileResponse(
            path=str(image_path),
            media_type="image/jpeg",
            headers={"Cache-Control": "public, max-age=86400"},
        )
    raise HTTPException(status_code=404, detail="Image not found")


@api_router.get("/")
async def root():
    return {"message": "Aaj Kya Khayenge - API"}


@api_router.get("/download/meals-csv")
async def download_meals_csv():
    """Download full meal database as CSV"""
    csv_path = ROOT_DIR / "static" / "images" / "meal_database.csv"
    if not csv_path.exists():
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="CSV not found")
    return FileResponse(
        path=str(csv_path),
        media_type="text/csv",
        filename="khanafix_meals.csv",
        headers={"Content-Disposition": "attachment; filename=khanafix_meals.csv"},
    )


# Include all routers
api_router.include_router(auth.router)
api_router.include_router(meals.router)
api_router.include_router(history.router)
api_router.include_router(actions.router)
api_router.include_router(admin.router)
api_router.include_router(ml.router)
api_router.include_router(members.router)
api_router.include_router(bulk_upload.router)

# Include the API router in the main app
app.include_router(api_router)


# Ensure indexes on startup
@app.on_event("startup")
async def ensure_indexes():
    await db.member_dislikes.create_index("member_id")
    await db.member_dislikes.create_index(
        [("member_id", 1), ("ingredient", 1)], unique=True
    )
    
    # Migrate disk images to GridFS (one-time on each deploy)
    from database import image_bucket
    images_dir = ROOT_DIR / "static" / "images"
    if images_dir.exists():
        migrated = 0
        for img_file in images_dir.glob("*.jpg"):
            filename = img_file.name
            # Check if already in GridFS
            existing = await image_bucket.find({"filename": filename}).to_list(1)
            if not existing:
                with open(img_file, "rb") as f:
                    await image_bucket.upload_from_stream(filename, f.read())
                    migrated += 1
        if migrated:
            logger.info(f"Migrated {migrated} images to GridFS")


cors_origins = os.environ.get("CORS_ORIGINS", "").strip().strip('"').strip("'")
if cors_origins and cors_origins != "*":
    allowed_origins = [o.strip() for o in cors_origins.split(",") if o.strip()]
else:
    allowed_origins = []

# Always include known production domains
for domain in ["https://khanafix.com", "https://www.khanafix.com"]:
    if domain not in allowed_origins:
        allowed_origins.append(domain)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=allowed_origins,
    allow_origin_regex=r"https://.*\.emergentagent\.com|https://.*\.emergent\.host|https://.*\.preview\.emergentagent\.com",
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
