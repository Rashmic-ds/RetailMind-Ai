"""Authentication, bcrypt password hashing, JWT tokens, and RBAC helpers."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Callable

import bcrypt
import jwt
from flask import g, jsonify, request

from backend.config import Config
from backend.db import query_one


def hash_password(plain_password: str) -> str:
    return bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt(rounds=10)).decode("utf-8")


def verify_password(plain_password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed.encode("utf-8"))
    except Exception:
        return False


def create_token(user: dict) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user["user_id"]),
        "email": user["email"],
        "name": user["full_name"],
        "role": user["role"],
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=Config.JWT_EXPIRY_HOURS)).timestamp()),
    }
    return jwt.encode(payload, Config.JWT_SECRET, algorithm="HS256")


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, Config.JWT_SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None


def _extract_token() -> str | None:
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        return auth_header[7:].strip()
    token_param = request.args.get("token")
    if token_param:
        return token_param.strip()
    return None


def require_auth(fn: Callable) -> Callable:
    @wraps(fn)
    def wrapper(*args, **kwargs):
        token = _extract_token()
        if not token:
            return jsonify({"error": "Authentication required. Please sign in."}), 401
        payload = decode_token(token)
        if not payload:
            return jsonify({"error": "Session expired or invalid token. Please sign in again."}), 401
        user = query_one(
            "SELECT user_id, full_name, email, role, department, is_active, last_login_at, created_at "
            "FROM users WHERE user_id = %s",
            (int(payload["sub"]),),
        )
        if not user or not user["is_active"]:
            return jsonify({"error": "User account not found or disabled."}), 401
        g.current_user = user
        return fn(*args, **kwargs)

    return wrapper


def require_roles(*allowed_roles: str) -> Callable:
    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        @require_auth
        def wrapper(*args, **kwargs):
            user = g.current_user
            if user["role"] not in allowed_roles:
                return jsonify({
                    "error": f"Insufficient permissions. Required role: {', '.join(allowed_roles)}."
                }), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator
