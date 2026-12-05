import re
from datetime import datetime, timezone

from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from pymongo.errors import DuplicateKeyError

from .auth_utils import create_token, hash_password, verify_password
from .http import error, read_json
from .mongo import get_db

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")


@csrf_exempt
@require_POST
def register(request):
    data = read_json(request)
    if data is None:
        return error("Invalid JSON body", 400)
    username = str(data.get("username", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if not (2 <= len(username) <= 60):
        return error("Name must be between 2 and 60 characters", 422)
    if not EMAIL_RE.match(email):
        return error("Enter a valid email address", 422)
    if not (8 <= len(password) <= 128):
        return error("Password must be between 8 and 128 characters", 422)

    db = get_db()
    if db.users.find_one({"email": email}):
        return error("An account with this email already exists", 409)
    try:
        result = db.users.insert_one(
            {
                "username": username,
                "email": email,
                "password_hash": hash_password(password),
                "created_at": datetime.now(timezone.utc),
            }
        )
    except DuplicateKeyError:
        return error("An account with this email already exists", 409)
    return JsonResponse({"message": "Account created", "user_id": str(result.inserted_id)}, status=201)


@csrf_exempt
@require_POST
def login(request):
    data = read_json(request)
    if data is None:
        return error("Invalid JSON body", 400)
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    user = get_db().users.find_one({"email": email})
    if not user or not verify_password(password, user["password_hash"]):
        return error("Incorrect email or password", 401)
    return JsonResponse(
        {
            "access_token": create_token(str(user["_id"])),
            "token_type": "bearer",
            "user": {
                "id": str(user["_id"]),
                "username": user["username"],
                "full_name": user["username"],
                "email": user["email"],
            },
        }
    )
