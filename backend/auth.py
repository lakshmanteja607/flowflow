from __future__ import annotations

from flask import Blueprint, g, jsonify, request

try:
    from backend.security import ROLES, create_access_token, hash_password, jwt_required, verify_password
    from backend.storage import Repository, new_id, utc_now
except ModuleNotFoundError:
    from security import ROLES, create_access_token, hash_password, jwt_required, verify_password
    from storage import Repository, new_id, utc_now


def public_user(user: dict) -> dict:
    return {key: value for key, value in user.items() if key != "password_hash"}


def create_auth_blueprint(repo: Repository) -> Blueprint:
    bp = Blueprint("auth", __name__, url_prefix="/api/auth")

    @bp.post("/register")
    def register():
        data = request.get_json(silent=True) or {}
        required = {"name", "email", "password", "role"}
        missing = sorted(required - data.keys())
        if missing:
            return jsonify({"error": "Missing required fields", "fields": missing}), 400
        role = str(data["role"]).strip().lower()
        if role not in ROLES:
            return jsonify({"error": "role must be customer, restaurant, or delivery"}), 400
        password = str(data["password"])
        if len(password) < 8:
            return jsonify({"error": "password must be at least 8 characters"}), 400
        email = str(data["email"]).strip().lower()
        if not email or not str(data["name"]).strip():
            return jsonify({"error": "name and email are required"}), 400
        user = {
            "user_id": new_id("usr"),
            "name": str(data["name"]).strip(),
            "email": email,
            "password_hash": hash_password(password),
            "role": role,
            "phone": data.get("phone", ""),
            "created_at": utc_now(),
        }
        try:
            created = repo.create_user(user)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 409
        return jsonify({"user": public_user(created), "access_token": create_access_token(created)}), 201

    @bp.post("/login")
    def login():
        data = request.get_json(silent=True) or {}
        email = str(data.get("email", "")).strip().lower()
        password = str(data.get("password", ""))
        user = repo.get_user_by_email(email)
        if not user or not verify_password(password, user["password_hash"]):
            return jsonify({"error": "Invalid email or password"}), 401
        return jsonify({"user": public_user(user), "access_token": create_access_token(user)})

    @bp.get("/me")
    @jwt_required()
    def me():
        user = repo.get_user(g.current_user["sub"])
        if not user:
            return jsonify({"error": "User no longer exists"}), 404
        return jsonify({"user": public_user(user)})

    return bp
