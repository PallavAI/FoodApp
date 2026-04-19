from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorGridFSBucket
from pathlib import Path
from dotenv import load_dotenv
import os
import hashlib

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# GridFS bucket for images
image_bucket = AsyncIOMotorGridFSBucket(db, bucket_name="meal_images")

# Admin credentials
ADMIN_EMAIL = "pallav.modi@gmail.com"
ADMIN_PASSWORD_HASH = hashlib.sha256("Khuma83@".encode()).hexdigest()
admin_tokens = {}  # In-memory cache, backed by MongoDB


async def save_admin_token(token: str, email: str):
    """Save admin token to both memory and MongoDB for persistence across restarts."""
    from datetime import datetime, timezone
    admin_tokens[token] = {"email": email}
    await db.admin_tokens.update_one(
        {"token": token},
        {"$set": {"token": token, "email": email, "created_at": datetime.now(timezone.utc)}},
        upsert=True,
    )


async def verify_admin_token(token: str) -> bool:
    """Check token in memory first, then fall back to MongoDB."""
    if token in admin_tokens:
        return True
    doc = await db.admin_tokens.find_one({"token": token}, {"_id": 0})
    if doc:
        admin_tokens[token] = {"email": doc["email"]}  # re-cache
        return True
    return False


async def get_admin_email(token: str) -> str:
    """Get admin email from token."""
    if token in admin_tokens:
        return admin_tokens[token]["email"]
    doc = await db.admin_tokens.find_one({"token": token}, {"_id": 0})
    if doc:
        admin_tokens[token] = {"email": doc["email"]}
        return doc["email"]
    return ""
