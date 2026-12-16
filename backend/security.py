from __future__ import annotations

from datetime import datetime, timedelta, timezone
from functools import wraps
from typing import Callable

import jwt
from flask import current_app, g, jsonify, request
from werkzeug.security import check_password_hash, generate_password_hash

ROLES = {"customer", "restaurant", "delivery"}


def hash_password(password: str) -> str:
    return generate_password_hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return check_password_hash(password_hash, password)


def create_access_token(user: dict) -> str:
    now = datetime.now(timezone.utc)
    expires = now + timedelta(minutes=int(current_app.config["JWT_EXPIRES_MINUTES"]))
    payload = {
        "sub": user["user_id"],
        "email": user["email"],
        "role": user["role"],
        "iat": now,
        "exp": expires,
    }
    return jwt.encode(payload, current_app.config["JWT_SECRET"], algorithm="HS256")


def jwt_required(allowed_roles: set[str] | None = None) -> Callable:
    def decorator(view: Callable) -> Callable:
        @wraps(view)
        def wrapped(*args, **kwargs):
            header = request.headers.get("Authorization", "")
            if not header.startswith("Bearer "):
                return jsonify({"error": "Bearer token required"}), 401
            token = header.removeprefix("Bearer ").strip()
            try:
                claims = jwt.decode(token, current_app.config["JWT_SECRET"], algorithms=["HS256"])
            except jwt.ExpiredSignatureError:
                return jsonify({"error": "Token expired"}), 401
            except jwt.InvalidTokenError:
                return jsonify({"error": "Invalid token"}), 401
            if allowed_roles and claims.get("role") not in allowed_roles:
                return jsonify({"error": "Insufficient permissions"}), 403
            g.current_user = claims
            return view(*args, **kwargs)

        return wrapped

    return decorator
