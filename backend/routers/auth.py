from fastapi import APIRouter
from database import db
from models.schemas import User, UserLogin, UserResponse, Member

router = APIRouter()


@router.post("/auth/login", response_model=UserResponse)
async def login_or_register(user_input: UserLogin):
    """Login existing user or register new user"""
    is_new = False
    existing_user = await db.users.find_one({"email": user_input.email.lower()}, {"_id": 0})

    if existing_user:
        user_id = existing_user["id"]
        user_name = existing_user["name"]
        user_email = existing_user["email"]
    else:
        is_new = True
        new_user = User(email=user_input.email.lower(), name=user_input.name)
        doc = new_user.model_dump()
        doc["created_at"] = doc["created_at"].isoformat()
        await db.users.insert_one(doc)
        user_id = new_user.id
        user_name = new_user.name
        user_email = new_user.email

    member = await db.members.find_one({"user_id": user_id}, {"_id": 0})
    if not member:
        new_member = Member(user_id=user_id, name=user_name)
        member_doc = new_member.model_dump()
        member_doc["created_at"] = member_doc["created_at"].isoformat()
        member_doc["updated_at"] = member_doc["updated_at"].isoformat()
        await db.members.insert_one(member_doc)
        member = member_doc

    # Auto-fix: if user has history but preferences_completed is False, fix it
    prefs_done = member.get("preferences_completed", False)
    if not prefs_done and not is_new:
        history_count = await db.meal_history.count_documents({"user_email": user_email})
        if history_count > 0:
            prefs_done = True
            await db.members.update_one(
                {"user_id": user_id},
                {"$set": {"preferences_completed": True}},
            )

    return UserResponse(
        id=user_id,
        email=user_email,
        name=user_name,
        is_new=is_new,
        member_id=member.get("id", ""),
        preferences_completed=prefs_done,
    )
