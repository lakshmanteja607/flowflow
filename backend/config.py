"""Configuration loaded from environment variables.

AWS credentials are intentionally not represented as application constants. boto3
uses the normal environment/instance-profile credential chain.
"""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))
load_dotenv()


def as_bool(value: object, default: bool = False) -> bool:
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


class Config:
    JSON_SORT_KEYS = False
    SECRET_KEY = os.getenv("JWT_SECRET", "dev-only-change-me")
    JWT_SECRET = os.getenv("JWT_SECRET", SECRET_KEY)
    JWT_EXPIRES_MINUTES = int(os.getenv("JWT_EXPIRES_MINUTES", "120"))
    USE_MOCK_DB = as_bool(os.getenv("USE_MOCK_DB"), True)
    SEED_DEMO_DATA = as_bool(os.getenv("SEED_DEMO_DATA"), False)
    AWS_REGION = os.getenv("AWS_REGION", "ap-south-1")
    AWS_ENDPOINT_URL = os.getenv("AWS_ENDPOINT_URL") or None
    USERS_TABLE = os.getenv("USERS_TABLE", "foodflow_users")
    RESTAURANTS_TABLE = os.getenv("RESTAURANTS_TABLE", "foodflow_restaurants")
    MENU_ITEMS_TABLE = os.getenv("MENU_ITEMS_TABLE", "foodflow_menu_items")
    ORDERS_TABLE = os.getenv("ORDERS_TABLE", "foodflow_orders")
    SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN", "")
    MAX_ORDER_ITEMS = int(os.getenv("MAX_ORDER_ITEMS", "50"))
    MAX_PAGE_SIZE = int(os.getenv("MAX_PAGE_SIZE", "100"))
