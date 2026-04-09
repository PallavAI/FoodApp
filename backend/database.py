from motor.motor_asyncio import AsyncIOMotorClient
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

# Admin credentials
ADMIN_EMAIL = "pallav.modi@gmail.com"
ADMIN_PASSWORD_HASH = hashlib.sha256("Khuma83@".encode()).hexdigest()
admin_tokens = {}  # Simple in-memory token storage
