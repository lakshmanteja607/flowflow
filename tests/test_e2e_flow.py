"""Run the complete customer -> restaurant -> delivery FoodFlow demo.

Usage:
    FOODFLOW_BASE_URL=https://foodflow.example.com python3 tests/test_e2e_flow.py

The script uses only Python's standard library so it can run on a fresh EC2
host. It creates unique users on every run and exits non-zero on any failure.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
import uuid

BASE_URL = os.getenv("FOODFLOW_BASE_URL", "http://127.0.0.1:5000").rstrip("/")
PASSWORD = os.getenv("FOODFLOW_E2E_PASSWORD", "capstone-demo-123")


def api(method: str, path: str, body: dict | None = None, token: str | None = None) -> dict:
    payload = None if body is None else json.dumps(body).encode("utf-8")
    request = urllib.request.Request(f"{BASE_URL}{path}", data=payload, method=method)
    request.add_header("Accept", "application/json")
    if body is not None:
        request.add_header("Content-Type", "application/json")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            raw = response.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{method} {path} failed with HTTP {error.code}: {detail}") from error
    except urllib.error.URLError as error:
        raise RuntimeError(f"Cannot reach {BASE_URL}: {error.reason}") from error


def register(label: str, role: str, run_id: str) -> str:
    response = api(
        "POST",
        "/api/auth/register",
        {
            "name": f"E2E {label}",
            "email": f"foodflow-e2e-{role}-{run_id}@example.com",
            "password": PASSWORD,
            "role": role,
        },
    )
    return str(response["access_token"])


def expect_status(label: str, response: dict, expected: str) -> None:
    actual = response.get("order", {}).get("status")
    if actual != expected:
        raise RuntimeError(f"{label}: expected status {expected}, received {actual}")
    print(f"PASS  {label}: {actual}")


def main() -> int:
    run_id = uuid.uuid4().hex[:10]
    print(f"FoodFlow E2E demo against {BASE_URL}")

    customer_token = register("Customer", "customer", run_id)
    restaurant_token = register("Restaurant Owner", "restaurant", run_id)
    delivery_token = register("Delivery Partner", "delivery", run_id)
    print("PASS  registered customer, restaurant, and delivery roles")

    restaurant = api(
        "POST",
        "/api/restaurants",
        {"name": f"E2E Kitchen {run_id}", "cuisine": "Capstone Kitchen", "address": "Evaluation Hall"},
        restaurant_token,
    )["restaurant"]
    item = api(
        "POST",
        f"/api/restaurants/{restaurant['restaurant_id']}/menu",
        {"name": "Demo Bowl", "description": "A reliable test dish", "price": 150},
        restaurant_token,
    )["menu_item"]
    print("PASS  restaurant created menu item")

    order = api(
        "POST",
        "/api/orders",
        {
            "restaurant_id": restaurant["restaurant_id"],
            "items": [{"menu_item_id": item["menu_item_id"], "quantity": 1}],
            "delivery_address": "Evaluation Hall, Table 3",
        },
        customer_token,
    )["order"]
    order_id = order["order_id"]
    expect_status("customer placed order", {"order": order}, "PLACED")

    for status in ("ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY"):
        expect_status(
            f"restaurant moved order to {status}",
            api("PATCH", f"/api/orders/{order_id}/status", {"status": status}, restaurant_token),
            status,
        )

    api("POST", f"/api/orders/{order_id}/claim", {}, delivery_token)
    print("PASS  delivery partner claimed dispatched order")
    expect_status(
        "delivery partner marked order delivered",
        api("PATCH", f"/api/orders/{order_id}/status", {"status": "DELIVERED"}, delivery_token),
        "DELIVERED",
    )

    final = api("GET", f"/api/orders/{order_id}", token=customer_token)["order"]
    history = [entry["status"] for entry in final.get("status_history", [])]
    expected_history = ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]
    if history != expected_history:
        raise RuntimeError(f"status_history mismatch: expected {expected_history}, received {history}")
    print(f"PASS  status history persisted: {' -> '.join(history)}")
    print(f"PASS  order {order_id} completed end to end")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (KeyError, RuntimeError) as error:
        print(f"FAIL  {error}", file=sys.stderr)
        raise SystemExit(1) from error
