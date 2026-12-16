"""Order lifecycle constants, actor authorization, and Flask routes."""
from __future__ import annotations

from flask import Blueprint, g, jsonify, request

try:
    from backend.security import jwt_required
    from backend.storage import Repository, new_id, utc_now
except ModuleNotFoundError:
    from security import jwt_required
    from storage import Repository, new_id, utc_now

STATUSES = {"PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED", "CANCELLED"}
TRANSITIONS = {
    "PLACED": {"ACCEPTED", "CANCELLED"},
    "ACCEPTED": {"PREPARING", "CANCELLED"},
    "PREPARING": {"OUT_FOR_DELIVERY", "CANCELLED"},
    "OUT_FOR_DELIVERY": {"DELIVERED"},
    "DELIVERED": set(),
    "CANCELLED": set(),
}


def validate_transition(current: str, requested: str) -> None:
    if requested not in STATUSES:
        raise ValueError(f"Unknown order status: {requested}")
    if requested not in TRANSITIONS.get(current, set()):
        raise ValueError(f"Invalid order transition: {current} -> {requested}")


def can_change_status(order: dict, actor: dict, requested: str, restaurant: dict | None) -> tuple[bool, str]:
    role = actor["role"]
    if role == "customer":
        if actor["sub"] != order["customer_id"]:
            return False, "Customers can update only their own orders"
        if requested != "CANCELLED" or order["status"] not in {"PLACED", "ACCEPTED"}:
            return False, "Customers may cancel only placed or accepted orders"
        return True, ""
    if role == "restaurant":
        if not restaurant or restaurant.get("owner_id") != actor["sub"]:
            return False, "Restaurant users can update only their restaurant orders"
        if requested not in {"ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "CANCELLED"}:
            return False, "Restaurant users cannot perform that transition"
        return True, ""
    if role == "delivery":
        if actor["sub"] != order.get("delivery_partner_id"):
            return False, "Claim the order before updating it"
        if requested not in {"OUT_FOR_DELIVERY", "DELIVERED"}:
            return False, "Delivery partners can only move orders to delivery or delivered"
        return True, ""
    return False, "Unsupported actor role"


def _visible_order(repo: Repository, order: dict) -> dict:
    return dict(order)


def create_orders_blueprint(repo: Repository, publisher, max_items: int) -> Blueprint:
    bp = Blueprint("orders", __name__, url_prefix="/api/orders")

    @bp.get("")
    @jwt_required()
    def list_orders():
        return jsonify({"orders": [_visible_order(repo, item) for item in repo.list_orders_for_role(g.current_user["role"], g.current_user["sub"])]})

    @bp.post("")
    @jwt_required({"customer"})
    def create_order():
        data = request.get_json(silent=True) or {}
        restaurant_id = data.get("restaurant_id")
        raw_items = data.get("items") or []
        if not restaurant_id or not raw_items:
            return jsonify({"error": "restaurant_id and items are required"}), 400
        if len(raw_items) > max_items:
            return jsonify({"error": f"at most {max_items} items are allowed"}), 400
        restaurant = repo.get_restaurant(str(restaurant_id))
        if not restaurant:
            return jsonify({"error": "Restaurant not found"}), 404
        snapshots = []
        subtotal = 0.0
        for raw in raw_items:
            item = repo.get_menu_item(str(raw.get("menu_item_id", "")))
            if not item or item.get("restaurant_id") != restaurant_id or not item.get("is_available", True):
                return jsonify({"error": "Menu item not found or unavailable"}), 400
            try:
                quantity = int(raw.get("quantity", 1))
            except (TypeError, ValueError):
                return jsonify({"error": "quantity must be a positive integer"}), 400
            if quantity < 1:
                return jsonify({"error": "quantity must be a positive integer"}), 400
            price = float(item["price"])
            snapshots.append({"menu_item_id": item["menu_item_id"], "name": item["name"], "price": price, "quantity": quantity})
            subtotal += price * quantity
        delivery_fee = 40.0
        now = utc_now()
        order = {
            "order_id": new_id("ord"),
            "customer_id": g.current_user["sub"],
            "restaurant_id": restaurant_id,
            "restaurant_owner_id": restaurant["owner_id"],
            "delivery_partner_id": None,
            "items": snapshots,
            "subtotal": subtotal,
            "delivery_fee": delivery_fee,
            "total": subtotal + delivery_fee,
            "delivery_address": str(data.get("delivery_address", "")).strip(),
            "status": "PLACED",
            "status_history": [{"status": "PLACED", "at": now, "actor_id": g.current_user["sub"], "actor_role": "customer"}],
            "created_at": now,
            "updated_at": now,
        }
        return jsonify({"order": repo.create_order(order)}), 201

    @bp.get("/<order_id>")
    @jwt_required()
    def get_order(order_id: str):
        order = repo.get_order(order_id)
        if not order:
            return jsonify({"error": "Order not found"}), 404
        role = g.current_user["role"]
        allowed = role == "customer" and order["customer_id"] == g.current_user["sub"]
        allowed = allowed or role == "restaurant" and order["restaurant_owner_id"] == g.current_user["sub"]
        allowed = allowed or role == "delivery" and (not order.get("delivery_partner_id") or order.get("delivery_partner_id") == g.current_user["sub"])
        if not allowed:
            return jsonify({"error": "Order not found"}), 404
        return jsonify({"order": order})

    @bp.post("/<order_id>/claim")
    @jwt_required({"delivery"})
    def claim_order(order_id: str):
        order = repo.get_order(order_id)
        if not order:
            return jsonify({"error": "Order not found"}), 404
        if order.get("delivery_partner_id") and order["delivery_partner_id"] != g.current_user["sub"]:
            return jsonify({"error": "Order is already claimed"}), 409
        if order["status"] != "OUT_FOR_DELIVERY":
            return jsonify({"error": "Only out-for-delivery orders can be claimed"}), 409
        order["delivery_partner_id"] = g.current_user["sub"]
        order["updated_at"] = utc_now()
        return jsonify({"order": repo.save_order(order)})

    @bp.patch("/<order_id>/status")
    @jwt_required()
    def update_status(order_id: str):
        order = repo.get_order(order_id)
        if not order:
            return jsonify({"error": "Order not found"}), 404
        requested = str((request.get_json(silent=True) or {}).get("status", ""))
        restaurant = repo.get_restaurant(order["restaurant_id"])
        allowed, message = can_change_status(order, g.current_user, requested, restaurant)
        if not allowed:
            return jsonify({"error": message}), 403
        try:
            validate_transition(order["status"], requested)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 409
        now = utc_now()
        order["status"] = requested
        order["updated_at"] = now
        order.setdefault("status_history", []).append({"status": requested, "at": now, "actor_id": g.current_user["sub"], "actor_role": g.current_user["role"]})
        saved = repo.save_order(order)
        try:
            publisher.publish_order_status_changed(saved, g.current_user)
        except Exception as exc:
            return jsonify({"order": saved, "error": f"Order saved but notification failed: {exc}"}), 503
        return jsonify({"order": saved})

    return bp
