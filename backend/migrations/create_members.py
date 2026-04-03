"""
Migration: Create 'members' collection.
For each existing user, create exactly 1 default member.

Member schema:
  id          UUID
  user_id     reference to users.id
  name        copied from users.name
  age_group   ADULT (default)
  dietary_type VEGETARIAN (mapped from users.dietary_type)
  health_tags  copied from users.health_conditions
  created_at   now
"""

import os
import uuid
from datetime import datetime, timezone
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv('/app/backend/.env')

client = MongoClient(os.environ['MONGO_URL'])
db = client[os.environ['DB_NAME']]

# Mapping: users.dietary_type -> members.dietary_type
DIETARY_MAP = {
    "regular": "VEGETARIAN",
    "jain": "VEGETARIAN",
    "vegan": "VEGETARIAN",
    "eggetarian": "EGGETARIAN",
    "non_veg": "NON_VEG",
}


def run_migration():
    users = list(db.users.find({}, {"_id": 0}))
    print(f"Found {len(users)} users")

    created = 0
    skipped = 0

    for user in users:
        user_id = user.get("id")
        if not user_id:
            print(f"  SKIP (no id): {user.get('email', '?')}")
            skipped += 1
            continue

        # Check if member already exists for this user
        existing = db.members.find_one({"user_id": user_id})
        if existing:
            print(f"  EXISTS: {user.get('name', '?')} ({user.get('email', '?')})")
            skipped += 1
            continue

        # Map dietary_type
        raw_dietary = user.get("dietary_type", "regular").lower().strip()
        dietary_type = DIETARY_MAP.get(raw_dietary, "VEGETARIAN")

        # Map health_conditions -> health_tags
        health_tags = list(user.get("health_conditions", []))

        member = {
            "id": str(uuid.uuid4()),
            "user_id": user_id,
            "name": user.get("name", "Unknown"),
            "age_group": "ADULT",
            "dietary_type": dietary_type,
            "health_tags": health_tags,
            "created_at": datetime.now(timezone.utc),
        }

        db.members.insert_one(member)
        created += 1
        print(f"  CREATED: {member['name']} (user_id={user_id[:8]}..., dietary={dietary_type})")

    # Create index on user_id for fast lookups
    db.members.create_index("user_id", unique=True)

    print(f"\nMigration complete: {created} members created, {skipped} skipped")
    print(f"Total members in DB: {db.members.count_documents({})}")


if __name__ == "__main__":
    run_migration()
