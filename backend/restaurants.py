from __future__ import annotations

from flask import Blueprint, jsonify, request, g

try:
    from backend.security import jwt_required
    from backend.storage import Repository, new_id, utc_now
except ModuleNotFoundError:
    from security import jwt_required
    from storage import Repository, new_id, utc_now


def _owns_restaurant(repo: Repository, restaurant_id: str, user_id: str) -> dict | None:
    restaurant = repo.get_restaurant(restaurant_id)
    if not restaurant or restaurant.get("owner_id") != user_id:
        return None
    return restaurant


def create_restaurants_blueprint(repo: Repository) -> Blueprint:
    bp = Blueprint("restaurants", __name__, url_prefix="/api/restaurants")

    @bp.get("")
    def list_restaurants():
        return jsonify({"restaurants": repo.list_restaurants()})

    @bp.post("")
    @jwt_required({"restaurant"})
    def create_restaurant():
        data = request.get_json(silent=True) or {}
        if not data.get("name") or not data.get("address"):
            return jsonify({"error": "name and address are required"}), 400
        restaurant = {
            "restaurant_id": new_id("rest"),
            "owner_id": g.current_user["sub"],
            "name": str(data["name"]).strip(),
            "description": str(data.get("description", "")).strip(),
            "cuisine": str(data.get("cuisine", "")).strip(),
            "address": str(data["address"]).strip(),
            "is_open": bool(data.get("is_open", True)),
            "created_at": utc_now(),
        }
        return jsonify({"restaurant": repo.create_restaurant(restaurant)}), 201

    @bp.get("/<restaurant_id>")
    def get_restaurant(restaurant_id: str):
        restaurant = repo.get_restaurant(restaurant_id)
        if not restaurant:
            return jsonify({"error": "Restaurant not found"}), 404
        restaurant["menu"] = repo.list_menu_items(restaurant_id)
        return jsonify({"restaurant": restaurant})

    @bp.post("/<restaurant_id>/menu")
    @jwt_required({"restaurant"})
    def create_menu_item(restaurant_id: str):
        restaurant = _owns_restaurant(repo, restaurant_id, g.current_user["sub"])
        if not restaurant:
            return jsonify({"error": "Restaurant not found or not owned by current user"}), 403
        data = request.get_json(silent=True) or {}
        if not data.get("name") or data.get("price") is None:
            return jsonify({"error": "name and price are required"}), 400
        try:
            price = float(data["price"])
        except (TypeError, ValueError):
            return jsonify({"error": "price must be numeric"}), 400
        if price < 0:
            return jsonify({"error": "price cannot be negative"}), 400
        item = {
            "menu_item_id": new_id("item"),
            "restaurant_id": restaurant_id,
            "name": str(data["name"]).strip(),
            "description": str(data.get("description", "")).strip(),
            "price": price,
            "is_available": bool(data.get("is_available", True)),
            "created_at": utc_now(),
        }
        return jsonify({"menu_item": repo.create_menu_item(item)}), 201

    @bp.get("/<restaurant_id>/menu")
    def list_menu(restaurant_id: str):
        if not repo.get_restaurant(restaurant_id):
            return jsonify({"error": "Restaurant not found"}), 404
        return jsonify({"menu_items": repo.list_menu_items(restaurant_id)})

    @bp.patch("/<restaurant_id>/menu/<menu_item_id>")
    @jwt_required({"restaurant"})
    def update_menu_item(restaurant_id: str, menu_item_id: str):
        restaurant = _owns_restaurant(repo, restaurant_id, g.current_user["sub"])
        item = repo.get_menu_item(menu_item_id)
        if not restaurant or not item or item.get("restaurant_id") != restaurant_id:
            return jsonify({"error": "Menu item not found or not owned by current user"}), 403
        data = request.get_json(silent=True) or {}
        if "price" in data:
            try:
                price = float(data["price"])
            except (TypeError, ValueError):
                return jsonify({"error": "price must be numeric"}), 400
            if price < 0:
                return jsonify({"error": "price cannot be negative"}), 400
            item["price"] = price
        for field in ("name", "description", "is_available"):
            if field in data:
                item[field] = data[field]
        item["updated_at"] = utc_now()
        return jsonify({"menu_item": repo.save_menu_item(item)})

    return bp
