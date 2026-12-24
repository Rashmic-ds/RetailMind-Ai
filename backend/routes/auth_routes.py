"""Authentication routes: login, register, me, forgot-password, change-password."""
from __future__ import annotations

import re
from flask import Blueprint, g, jsonify, request

from backend.auth import create_token, hash_password, require_auth, verify_password
from backend.db import execute, get_engine, query_one

bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@bp.post("/login")
def login():
    body = request.get_json(silent=True) or {}
    email = (body.get("email") or "").strip().lower()
    password = body.get("password") or ""
    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    user = query_one(
        "SELECT user_id, full_name, email, password_hash, role, department, is_active FROM users WHERE LOWER(email) = %s",
        (email,),
    )
    if not user or not user["is_active"] or not verify_password(password, user["password_hash"]):
        return jsonify({"error": "Invalid email or password."}), 401

    now_expr = "NOW()" if get_engine() == "postgresql" else "datetime('now')"
    execute(f"UPDATE users SET last_login_at = {now_expr} WHERE user_id = %s", (user["user_id"],))

    token = create_token(user)
    safe_user = {k: user[k] for k in ("user_id", "full_name", "email", "role", "department")}
    return jsonify({"token": token, "user": safe_user})


@bp.post("/register")
def register():
    body = request.get_json(silent=True) or {}
    full_name = (body.get("full_name") or "").strip()
    email = (body.get("email") or "").strip().lower()
    password = body.get("password") or ""
    department = (body.get("department") or "Retail Intelligence").strip()

    if len(full_name) < 2:
        return jsonify({"error": "Full name must be at least 2 characters."}), 400
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return jsonify({"error": "Please enter a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400

    existing = query_one("SELECT user_id FROM users WHERE LOWER(email) = %s", (email,))
    if existing:
        return jsonify({"error": "An account with this email already exists."}), 409

    phash = hash_password(password)
    uid = execute(
        "INSERT INTO users (full_name, email, password_hash, role, department) "
        "VALUES (%s, %s, %s, 'analyst', %s) RETURNING user_id",
        (full_name, email, phash, department),
        returning_id=True,
    )
    user = {"user_id": uid, "full_name": full_name, "email": email, "role": "analyst", "department": department}
    return jsonify({"token": create_token(user), "user": user}), 201


@bp.get("/me")
@require_auth
def me():
    return jsonify({"user": g.current_user})


@bp.post("/forgot-password")
def forgot_password():
    body = request.get_json(silent=True) or {}
    email = (body.get("email") or "").strip().lower()
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return jsonify({"error": "Please enter a valid email address."}), 400
    return jsonify({
        "message": "If an account exists for that email, a password reset link has been queued. For local demo access, use admin@retailmind.ai / Admin@123."
    })


@bp.post("/change-password")
@require_auth
def change_password():
    body = request.get_json(silent=True) or {}
    current_pw = body.get("current_password") or ""
    new_pw = body.get("new_password") or ""
    if len(new_pw) < 6:
        return jsonify({"error": "New password must be at least 6 characters."}), 400
    user = query_one("SELECT password_hash FROM users WHERE user_id = %s", (g.current_user["user_id"],))
    if not user or not verify_password(current_pw, user["password_hash"]):
        return jsonify({"error": "Current password is incorrect."}), 400
    execute(
        "UPDATE users SET password_hash = %s WHERE user_id = %s",
        (hash_password(new_pw), g.current_user["user_id"]),
    )
    return jsonify({"message": "Password updated successfully."})
