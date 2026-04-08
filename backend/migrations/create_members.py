"""
Migration v2: Refine 'members' collection.
- Add preferences_completed (bool) and updated_at (datetime) to existing members
- Normalize health_tags: lowercase, underscores, consistent naming
- Ensure indexes: user_id (unique), id, dietary_type

Idempotent — safe to re-run.
"""

import os
import re
import uuid
from datetime import datetime, timezone
from pymongo import MongoClient, ASCENDING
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

# Normalize a health tag: lowercase, spaces→underscores, strip
HEALTH_TAG_ALIASES = {
    "high protein": "high_protein",
    "low sugar": "low_sugar",
    "low carb": "low_carb",
    "high fiber": "high_fiber",
    "low fat": "low_fat",
    "gluten free": "gluten_free",
    "lactose intolerant": "lactose_intolerant",
}

def normalize_tag(tag: str) -> str:
    tag = tag.strip().lower()
    if tag in HEALTH_TAG_ALIASES:
        return HEALTH_TAG_ALIASES[tag]
    # Generic: replace spaces/hyphens with underscores, remove special chars
    tag = re.sub(r'[\s\-]+', '_', tag)
    tag = re.sub(r'[^a-z0-9_]', '', tag)
    return tag


def run_migration():
    now = datetime.now(timezone.utc)
    users = list(db.users.find({}, {"_id": 0}))
    print(f"Found {len(users)} users")

    created = 0
    updated = 0
    skipped = 0

    for user in users:
        user_id = user.get("id")
        if not user_id:
            print(f"  SKIP (no id): {user.get('email', '?')}")
            skipped += 1
            continue

        existing = db.members.find_one({"user_id": user_id})

        if existing:
            # Update existing member: add new fields + normalize health_tags
            raw_tags = existing.get("health_tags", [])
            normalized_tags = list(dict.fromkeys(normalize_tag(t) for t in raw_tags if t))

            update_fields = {
                "health_tags": normalized_tags,
                "updated_at": now,
            }
            # Only set preferences_completed if not already present
            if "preferences_completed" not in existing:
                update_fields["preferences_completed"] = False

            db.members.update_one(
                {"user_id": user_id},
                {"$set": update_fields}
            )
            updated += 1
            print(f"  UPDATED: {existing.get('name', '?')} (tags: {raw_tags} -> {normalized_tags})")
        else:
            # Create new member
            raw_dietary = user.get("dietary_type", "regular").lower().strip()
            dietary_type = DIETARY_MAP.get(raw_dietary, "VEGETARIAN")
            raw_tags = user.get("health_conditions", [])
            normalized_tags = list(dict.fromkeys(normalize_tag(t) for t in raw_tags if t))

            member = {
                "id": str(uuid.uuid4()),
                "user_id": user_id,
                "name": user.get("name", "Unknown"),
                "age_group": "ADULT",
                "dietary_type": dietary_type,
                "health_tags": normalized_tags,
                "preferences_completed": False,
                "created_at": now,
                "updated_at": now,
            }
            db.members.insert_one(member)
            created += 1
            print(f"  CREATED: {member['name']} (user_id={user_id[:8]}...)")

    # Ensure indexes (use existing names if already created)
    print("\nEnsuring indexes...")
    existing_indexes = {i["name"] for i in db.members.list_indexes()}
    
    if "user_id_1" not in existing_indexes and "idx_user_id" not in existing_indexes:
        db.members.create_index("user_id", unique=True)
    
    if "id_1" not in existing_indexes and "idx_id" not in existing_indexes:
        db.members.create_index("id")
    else:
        # id index may not exist yet even if user_id does
        try:
            db.members.create_index("id", name="idx_id")
        except Exception:
            pass
    
    if "dietary_type_1" not in existing_indexes and "idx_dietary_type" not in existing_indexes:
        db.members.create_index("dietary_type")

    indexes = [i["name"] for i in db.members.list_indexes()]
    print(f"  Indexes: {indexes}")

    print(f"\nMigration complete: {created} created, {updated} updated, {skipped} skipped")
    print(f"Total members: {db.members.count_documents({})}")


if __name__ == "__main__":
    run_migration()
