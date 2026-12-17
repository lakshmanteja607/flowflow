"""Persistence adapters for mock mode and DynamoDB.

Both adapters expose the same small repository contract so endpoint behavior can
be tested locally without AWS and promoted to EC2 without application changes.
"""
from __future__ import annotations

import threading
import uuid
import os
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from decimal import Decimal
import json
from pathlib import Path
from typing import Any

import boto3
from boto3.dynamodb.conditions import Attr, Key
from botocore.exceptions import ClientError
from werkzeug.security import generate_password_hash


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


LOCAL_DATA_PATH = Path(__file__).with_name("local_data.json")


def _from_ddb(value: Any) -> Any:
    if isinstance(value, Decimal):
        return int(value) if value % 1 == 0 else float(value)
    if isinstance(value, list):
        return [_from_ddb(item) for item in value]
    if isinstance(value, dict):
        return {key: _from_ddb(item) for key, item in value.items()}
    return value


def _to_ddb(value: Any) -> Any:
    if isinstance(value, float):
        return Decimal(str(value))
    if isinstance(value, list):
        return [_to_ddb(item) for item in value]
    if isinstance(value, dict):
        return {key: _to_ddb(item) for key, item in value.items()}
    return value


class Repository(ABC):
    @abstractmethod
    def get_user(self, user_id: str) -> dict | None: ...

    @abstractmethod
    def get_user_by_email(self, email: str) -> dict | None: ...

    @abstractmethod
    def create_user(self, user: dict) -> dict: ...

    @abstractmethod
    def get_restaurant(self, restaurant_id: str) -> dict | None: ...

    @abstractmethod
    def list_restaurants(self) -> list[dict]: ...

    @abstractmethod
    def create_restaurant(self, restaurant: dict) -> dict: ...

    @abstractmethod
    def get_menu_item(self, menu_item_id: str) -> dict | None: ...

    @abstractmethod
    def list_menu_items(self, restaurant_id: str) -> list[dict]: ...

    @abstractmethod
    def create_menu_item(self, item: dict) -> dict: ...

    @abstractmethod
    def save_menu_item(self, item: dict) -> dict: ...

    @abstractmethod
    def get_order(self, order_id: str) -> dict | None: ...

    @abstractmethod
    def create_order(self, order: dict) -> dict: ...

    @abstractmethod
    def save_order(self, order: dict) -> dict: ...

    @abstractmethod
    def list_orders_for_role(self, role: str, user_id: str) -> list[dict]: ...


class MockRepository(Repository):
    def __init__(self, seed_demo_data: bool = False, persist_existing: bool = True):
        self._lock = threading.RLock()
        self._persist_enabled = False
        self._data_path = LOCAL_DATA_PATH
        self.users: dict[str, dict] = {}
        self.restaurants: dict[str, dict] = {}
        self.menu_items: dict[str, dict] = {}
        self.orders: dict[str, dict] = {}
        # Vercel/Lambda function filesystems are read-only. Load bundled demo
        # data there, but keep new records in memory for the warm function.
        is_serverless = bool(os.getenv("VERCEL") or os.getenv("AWS_LAMBDA_FUNCTION_NAME"))
        can_persist = persist_existing and not is_serverless
        if persist_existing and self._data_path.exists():
            self._load()
            self._persist_enabled = can_persist
        elif seed_demo_data:
            self._seed_demo_data()
            self._persist_enabled = can_persist
            self._persist()

    def _load(self) -> None:
        with self._data_path.open("r", encoding="utf-8") as data_file:
            payload = json.load(data_file)
        self.users = {item["user_id"]: item for item in payload.get("users", [])}
        self.restaurants = {item["restaurant_id"]: item for item in payload.get("restaurants", [])}
        self.menu_items = {item["menu_item_id"]: item for item in payload.get("menu_items", [])}
        self.orders = {item["order_id"]: item for item in payload.get("orders", [])}

    def _persist(self) -> None:
        if not self._persist_enabled:
            return
        payload = {
            "version": 1,
            "saved_at": utc_now(),
            "users": list(self.users.values()),
            "restaurants": list(self.restaurants.values()),
            "menu_items": list(self.menu_items.values()),
            "orders": list(self.orders.values()),
        }
        temporary_path = self._data_path.with_suffix(".json.tmp")
        with temporary_path.open("w", encoding="utf-8") as data_file:
            json.dump(payload, data_file, indent=2, ensure_ascii=False)
            data_file.write("\n")
        temporary_path.replace(self._data_path)

    def reset_demo_data(self) -> dict[str, int]:
        with self._lock:
            self._persist_enabled = False
            self.users.clear()
            self.restaurants.clear()
            self.menu_items.clear()
            self.orders.clear()
            self._seed_demo_data()
            self._persist_enabled = True
            self._persist()
            return {
                "users": len(self.users),
                "restaurants": len(self.restaurants),
                "menu_items": len(self.menu_items),
                "orders": len(self.orders),
            }

    def _seed_demo_data(self) -> None:
        owner = self.create_user(
            {
                "user_id": "usr_demo_restaurant",
                "name": "Demo Kitchen Owner",
                "email": "restaurant@foodflow.local",
                "password_hash": generate_password_hash("demo123"),
                "role": "restaurant",
                "created_at": utc_now(),
            }
        )
        self.create_user(
            {
                "user_id": "usr_demo_delivery",
                "name": "Demo Delivery Partner",
                "email": "delivery@foodflow.local",
                "password_hash": generate_password_hash("demo123"),
                "role": "delivery",
                "created_at": utc_now(),
            }
        )
        self.create_user(
            {
                "user_id": "usr_demo_customer",
                "name": "Demo Customer",
                "email": "customer@foodflow.local",
                "password_hash": generate_password_hash("demo123"),
                "role": "customer",
                "created_at": utc_now(),
            }
        )
        restaurant = self.create_restaurant(
            {
                "restaurant_id": "rest_demo_kitchen",
                "owner_id": owner["user_id"],
                "name": "Demo Kitchen",
                "description": "A seeded restaurant for local API exploration.",
                "cuisine": "Contemporary Indian",
                "address": "FoodFlow Local Market",
                "is_open": True,
                "created_at": utc_now(),
            }
        )
        self.create_menu_item(
            {
                "menu_item_id": "item_demo_bowl",
                "restaurant_id": restaurant["restaurant_id"],
                "name": "Tandoori Grain Bowl",
                "description": "Smoky paneer, grains, greens and mint yogurt.",
                "price": 249.0,
                "is_available": True,
                "created_at": utc_now(),
            }
        )

        # Additional local kitchens make the customer dashboard useful immediately.
        # All seeded restaurant owners use password ``demo123`` for local demos.
        seeded_restaurants = [
            {
                "restaurant_id": "rest_hyderabadi_biryani",
                "owner_id": "usr_owner_hyderabadi_biryani",
                "owner_name": "Aarav Reddy",
                "owner_email": "hyderabadi@foodflow.local",
                "name": "Hyderabadi Biryani House",
                "cuisine": "Hyderabadi",
                "address": "Charminar Food Street",
                "description": "Slow-cooked dum biryani, fragrant rice and family recipes from the heart of Hyderabad.",
                "rating": 4.8,
                "prep_time_minutes": 35,
                "menu": [
                    ("Chicken Dum Biryani", "Mains", 289, "Basmati rice, tender chicken, saffron and house biryani masala."),
                    ("Mutton Dum Biryani", "Mains", 369, "Tender mutton layered with fragrant rice and caramelized onions."),
                    ("Paneer Biryani", "Mains", 249, "Cottage cheese, vegetables and saffron rice cooked in dum style."),
                    ("Mirchi Ka Salan", "Sides", 99, "Roasted green chillies in a creamy peanut and sesame gravy."),
                    ("Chicken 65", "Starters", 189, "Crisp, spicy fried chicken tossed with curry leaves and lemon."),
                    ("Rose Lassi", "Beverages", 89, "Chilled yogurt drink with rose, cardamom and a light cream finish."),
                ],
            },
            {
                "restaurant_id": "rest_coastal_spice",
                "owner_id": "usr_owner_coastal_spice",
                "owner_name": "Meera Nair",
                "owner_email": "coastal@foodflow.local",
                "name": "Coastal Spice Kitchen",
                "cuisine": "Coastal South Indian",
                "address": "Marina Promenade",
                "description": "Bright coastal curries, crisp seafood and coconut-rich comfort food from the southern coast.",
                "rating": 4.7,
                "prep_time_minutes": 28,
                "menu": [
                    ("Malabar Fish Curry", "Mains", 279, "Seared fish simmered in kokum, coconut milk and coastal spices."),
                    ("Prawn Ghee Roast", "Mains", 329, "Juicy prawns roasted with ghee, Byadagi chilli and curry leaves."),
                    ("Kerala Parotta", "Sides", 69, "Flaky, layered flatbread made fresh for dipping into curry."),
                    ("Chicken Sukka", "Starters", 219, "Dry-roasted chicken with grated coconut, pepper and toasted spices."),
                    ("Coconut Lemon Rice", "Mains", 159, "Fragrant rice with coconut, lemon, peanuts and tempered mustard."),
                    ("Tender Coconut Cooler", "Beverages", 109, "Chilled tender coconut water with lime and mint."),
                ],
            },
            {
                "restaurant_id": "rest_artisan_pizza",
                "owner_id": "usr_owner_artisan_pizza",
                "owner_name": "Luca Fernandes",
                "owner_email": "pizza@foodflow.local",
                "name": "Artisan Pizza & Woodfire",
                "cuisine": "Italian",
                "address": "Cedar Avenue",
                "description": "Hand-stretched sourdough pizzas baked in a wood-fired oven with seasonal toppings.",
                "rating": 4.9,
                "prep_time_minutes": 22,
                "menu": [
                    ("Margherita Sourdough", "Mains", 329, "San Marzano tomato, fresh mozzarella, basil and olive oil."),
                    ("Smoky Tandoori Paneer Pizza", "Mains", 399, "Wood-fired crust topped with paneer, peppers, onion and mint yogurt."),
                    ("Truffle Mushroom Pizza", "Mains", 449, "Roasted mushrooms, mozzarella, parmesan and fragrant truffle oil."),
                    ("Garlic Parmesan Knots", "Starters", 149, "Baked pizza dough knots brushed with garlic butter and parmesan."),
                    ("Rosemary Potato Wedges", "Sides", 139, "Crisp potato wedges with rosemary, sea salt and herb aioli."),
                    ("Tiramisu Cup", "Desserts", 179, "Espresso-soaked sponge, mascarpone cream and cocoa."),
                ],
            },
            {
                "restaurant_id": "rest_green_bowl",
                "owner_id": "usr_owner_green_bowl",
                "owner_name": "Nisha Kapoor",
                "owner_email": "greenbowl@foodflow.local",
                "name": "Green Bowl & Salads",
                "cuisine": "Healthy Bowls",
                "address": "Wellness District",
                "description": "Fresh, colorful bowls built with whole grains, crisp produce and house-made dressings.",
                "rating": 4.6,
                "prep_time_minutes": 16,
                "menu": [
                    ("Avocado Quinoa Bowl", "Mains", 279, "Quinoa, avocado, roasted corn, greens and lemon tahini dressing."),
                    ("Thai Peanut Noodle Bowl", "Mains", 259, "Rice noodles, crunchy vegetables, tofu and creamy peanut sauce."),
                    ("Mediterranean Chickpea Salad", "Starters", 229, "Chickpeas, cucumber, tomato, olives, feta and oregano vinaigrette."),
                    ("Crispy Sweet Potato Bites", "Sides", 139, "Roasted sweet potato cubes with paprika and coriander lime dip."),
                    ("Seasonal Fruit Parfait", "Desserts", 159, "Fresh fruit, vanilla yogurt, granola and honey."),
                    ("Ginger Lime Kombucha", "Beverages", 119, "Lightly sparkling fermented tea with ginger and fresh lime."),
                ],
            },
            {
                "restaurant_id": "rest_midnight_burger",
                "owner_id": "usr_owner_midnight_burger",
                "owner_name": "Kabir Singh",
                "owner_email": "midnightburger@foodflow.local",
                "name": "Midnight Burger Co.",
                "cuisine": "American",
                "address": "Night Market Lane",
                "description": "Late-night smash burgers, loaded fries and thick shakes for cravings after dark.",
                "rating": 4.5,
                "prep_time_minutes": 20,
                "menu": [
                    ("Classic Smash Burger", "Mains", 249, "Double smashed patties, cheddar, pickles, onion and house sauce."),
                    ("Spicy Crispy Chicken Burger", "Mains", 269, "Crunchy chicken, jalapeno slaw and chipotle mayo in a toasted bun."),
                    ("Mushroom Swiss Burger", "Mains", 289, "Grilled mushrooms, Swiss cheese, caramelized onion and pepper sauce."),
                    ("Loaded Peri Peri Fries", "Sides", 169, "Crisp fries with peri peri seasoning, cheese sauce and spring onion."),
                    ("Mozzarella Jalapeno Poppers", "Starters", 159, "Golden crumbed peppers filled with mozzarella and herbs."),
                    ("Chocolate Malt Thick Shake", "Beverages", 189, "Cold chocolate malt shake topped with whipped cream and cookie crumble."),
                ],
            },
        ]

        for seeded in seeded_restaurants:
            owner = self.create_user(
                {
                    "user_id": seeded["owner_id"],
                    "name": seeded["owner_name"],
                    "email": seeded["owner_email"],
                    "password_hash": generate_password_hash("demo123"),
                    "role": "restaurant",
                    "created_at": utc_now(),
                }
            )
            seeded_restaurant = self.create_restaurant(
                {
                    "restaurant_id": seeded["restaurant_id"],
                    "owner_id": owner["user_id"],
                    "name": seeded["name"],
                    "description": seeded["description"],
                    "cuisine": seeded["cuisine"],
                    "address": seeded["address"],
                    "rating": seeded["rating"],
                    "prep_time_minutes": seeded["prep_time_minutes"],
                    "is_open": True,
                    "created_at": utc_now(),
                }
            )
            for index, (name, category, price, description) in enumerate(seeded["menu"], start=1):
                self.create_menu_item(
                    {
                        "menu_item_id": f"item_{seeded['restaurant_id'].removeprefix('rest_')}_{index}",
                        "restaurant_id": seeded_restaurant["restaurant_id"],
                        "name": name,
                        "category": category,
                        "description": description,
                        "price": float(price),
                        "is_available": True,
                        "available": True,
                        "created_at": utc_now(),
                    }
                )

    def get_user(self, user_id: str) -> dict | None:
        with self._lock:
            return self.users.get(user_id)

    def get_user_by_email(self, email: str) -> dict | None:
        normalized = email.strip().lower()
        with self._lock:
            return next((u for u in self.users.values() if u["email"] == normalized), None)

    def create_user(self, user: dict) -> dict:
        with self._lock:
            if self.get_user_by_email(user["email"]):
                raise ValueError("A user with this email already exists")
            self.users[user["user_id"]] = dict(user)
            self._persist()
            return self.users[user["user_id"]]

    def get_restaurant(self, restaurant_id: str) -> dict | None:
        with self._lock:
            return self.restaurants.get(restaurant_id)

    def list_restaurants(self) -> list[dict]:
        with self._lock:
            return list(self.restaurants.values())

    def create_restaurant(self, restaurant: dict) -> dict:
        with self._lock:
            self.restaurants[restaurant["restaurant_id"]] = dict(restaurant)
            self._persist()
            return self.restaurants[restaurant["restaurant_id"]]

    def get_menu_item(self, menu_item_id: str) -> dict | None:
        with self._lock:
            return self.menu_items.get(menu_item_id)

    def list_menu_items(self, restaurant_id: str) -> list[dict]:
        with self._lock:
            return [i for i in self.menu_items.values() if i["restaurant_id"] == restaurant_id]

    def create_menu_item(self, item: dict) -> dict:
        with self._lock:
            self.menu_items[item["menu_item_id"]] = dict(item)
            self._persist()
            return self.menu_items[item["menu_item_id"]]

    def save_menu_item(self, item: dict) -> dict:
        with self._lock:
            if item["menu_item_id"] not in self.menu_items:
                raise KeyError("Menu item does not exist")
            self.menu_items[item["menu_item_id"]] = dict(item)
            self._persist()
            return self.menu_items[item["menu_item_id"]]

    def get_order(self, order_id: str) -> dict | None:
        with self._lock:
            return self.orders.get(order_id)

    def create_order(self, order: dict) -> dict:
        with self._lock:
            self.orders[order["order_id"]] = dict(order)
            self._persist()
            return self.orders[order["order_id"]]

    def save_order(self, order: dict) -> dict:
        with self._lock:
            if order["order_id"] not in self.orders:
                raise KeyError("Order does not exist")
            self.orders[order["order_id"]] = dict(order)
            self._persist()
            return self.orders[order["order_id"]]

    def list_orders_for_role(self, role: str, user_id: str) -> list[dict]:
        with self._lock:
            orders = list(self.orders.values())
        if role == "customer":
            return [o for o in orders if o["customer_id"] == user_id]
        if role == "delivery":
            return [o for o in orders if o.get("delivery_partner_id") == user_id or not o.get("delivery_partner_id")]
        return [o for o in orders if o.get("restaurant_owner_id") == user_id]


class DynamoRepository(Repository):
    def __init__(self, config: dict):
        dynamodb_resource: Any = boto3.resource(
            "dynamodb",
            region_name=config["AWS_REGION"],
            endpoint_url=config.get("AWS_ENDPOINT_URL") or None,
        )
        self.resource: Any = dynamodb_resource
        self.table_names = {
            "users": config["USERS_TABLE"],
            "restaurants": config["RESTAURANTS_TABLE"],
            "menu_items": config["MENU_ITEMS_TABLE"],
            "orders": config["ORDERS_TABLE"],
        }
        self.tables = {key: self.resource.Table(name) for key, name in self.table_names.items()}

    def _get(self, kind: str, key_name: str, key_value: str) -> dict | None:
        response = self.tables[kind].get_item(Key={key_name: key_value})
        item = response.get("Item")
        return _from_ddb(item) if item else None

    def _put(self, kind: str, item: dict) -> dict:
        self.tables[kind].put_item(Item=_to_ddb(item))
        return item

    def _scan(self, kind: str, **kwargs: Any) -> list[dict]:
        response = self.tables[kind].scan(**kwargs)
        items = response.get("Items", [])
        while "LastEvaluatedKey" in response:
            response = self.tables[kind].scan(ExclusiveStartKey=response["LastEvaluatedKey"], **kwargs)
            items.extend(response.get("Items", []))
        return [_from_ddb(item) for item in items]

    def _query(self, kind: str, index_name: str, key_name: str, key_value: str) -> list[dict]:
        response = self.tables[kind].query(
            IndexName=index_name,
            KeyConditionExpression=Key(key_name).eq(key_value),
        )
        items = response.get("Items", [])
        while "LastEvaluatedKey" in response:
            response = self.tables[kind].query(
                IndexName=index_name,
                KeyConditionExpression=Key(key_name).eq(key_value),
                ExclusiveStartKey=response["LastEvaluatedKey"],
            )
            items.extend(response.get("Items", []))
        return [_from_ddb(item) for item in items]

    def get_user(self, user_id: str) -> dict | None:
        return self._get("users", "user_id", user_id)

    def get_user_by_email(self, email: str) -> dict | None:
        items = self._scan("users", FilterExpression=Attr("email").eq(email.strip().lower()))
        return items[0] if items else None

    def create_user(self, user: dict) -> dict:
        if self.get_user_by_email(user["email"]):
            raise ValueError("A user with this email already exists")
        return self._put("users", user)

    def get_restaurant(self, restaurant_id: str) -> dict | None:
        return self._get("restaurants", "restaurant_id", restaurant_id)

    def list_restaurants(self) -> list[dict]:
        return self._scan("restaurants")

    def create_restaurant(self, restaurant: dict) -> dict:
        return self._put("restaurants", restaurant)

    def get_menu_item(self, menu_item_id: str) -> dict | None:
        return self._get("menu_items", "menu_item_id", menu_item_id)

    def list_menu_items(self, restaurant_id: str) -> list[dict]:
        try:
            return self._query("menu_items", "restaurant_id-index", "restaurant_id", restaurant_id)
        except ClientError:
            return self._scan("menu_items", FilterExpression=Attr("restaurant_id").eq(restaurant_id))

    def create_menu_item(self, item: dict) -> dict:
        return self._put("menu_items", item)

    def save_menu_item(self, item: dict) -> dict:
        return self._put("menu_items", item)

    def get_order(self, order_id: str) -> dict | None:
        return self._get("orders", "order_id", order_id)

    def create_order(self, order: dict) -> dict:
        return self._put("orders", order)

    def save_order(self, order: dict) -> dict:
        return self._put("orders", order)

    def list_orders_for_role(self, role: str, user_id: str) -> list[dict]:
        mapping = {
            "customer": ("customer_id-index", "customer_id"),
            "delivery": ("delivery_partner_id-index", "delivery_partner_id"),
            "restaurant": ("restaurant_owner_id-index", "restaurant_owner_id"),
        }
        index_name, key_name = mapping[role]
        try:
            return self._query("orders", index_name, key_name, user_id)
        except ClientError:
            return self._scan("orders", FilterExpression=Attr(key_name).eq(user_id))


def build_repository(config: dict) -> Repository:
    if config.get("USE_MOCK_DB", True):
        return MockRepository(
            seed_demo_data=config.get("SEED_DEMO_DATA", False),
            persist_existing=not config.get("TESTING", False),
        )
    return DynamoRepository(config)
