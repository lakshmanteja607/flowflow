from __future__ import annotations

import pytest

from backend.app import create_app


@pytest.fixture()
def client():
    app = create_app(
        {
            "TESTING": True,
            "USE_MOCK_DB": True,
            "SEED_DEMO_DATA": False,
            "JWT_SECRET": "test-secret",
            "JWT_EXPIRES_MINUTES": 30,
        }
    )
    return app.test_client()


def register(client, name, email, password, role):
    response = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": password, "role": role},
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def token(client, email, password):
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.get_json()
    return response.get_json()["access_token"]


def auth(value):
    return {"Authorization": f"Bearer {value}"}


def test_register_login_and_role_guard(client):
    customer = register(client, "Asha", "asha@example.com", "password123", "customer")
    assert customer["user"]["role"] == "customer"
    customer_token = token(client, "asha@example.com", "password123")
    response = client.post("/api/restaurants", headers=auth(customer_token), json={"name": "Nope", "address": "X"})
    assert response.status_code == 403


def test_full_order_lifecycle_persists_history_and_publishes_events(client):
    customer = register(client, "Asha", "asha@example.com", "password123", "customer")
    restaurant_user = register(client, "Maya", "maya@example.com", "password123", "restaurant")
    delivery_user = register(client, "Dev", "dev@example.com", "password123", "delivery")
    customer_token = customer["access_token"]
    restaurant_token = restaurant_user["access_token"]
    delivery_token = delivery_user["access_token"]

    restaurant_response = client.post(
        "/api/restaurants",
        headers=auth(restaurant_token),
        json={"name": "Maya Meals", "address": "Campus Road", "cuisine": "Indian"},
    )
    assert restaurant_response.status_code == 201
    restaurant_id = restaurant_response.get_json()["restaurant"]["restaurant_id"]
    menu_response = client.post(
        f"/api/restaurants/{restaurant_id}/menu",
        headers=auth(restaurant_token),
        json={"name": "Campus Bowl", "price": 199},
    )
    assert menu_response.status_code == 201
    menu_id = menu_response.get_json()["menu_item"]["menu_item_id"]

    order_response = client.post(
        "/api/orders",
        headers=auth(customer_token),
        json={
            "restaurant_id": restaurant_id,
            "items": [{"menu_item_id": menu_id, "quantity": 2}],
            "delivery_address": "Hostel Block A",
        },
    )
    assert order_response.status_code == 201
    order = order_response.get_json()["order"]
    order_id = order["order_id"]
    assert order["status"] == "PLACED"
    assert order["total"] == 438.0

    accepted = client.patch(f"/api/orders/{order_id}/status", headers=auth(restaurant_token), json={"status": "ACCEPTED"})
    assert accepted.status_code == 200, accepted.get_json()
    preparing = client.patch(f"/api/orders/{order_id}/status", headers=auth(restaurant_token), json={"status": "PREPARING"})
    assert preparing.status_code == 200, preparing.get_json()
    claim = client.post(f"/api/orders/{order_id}/claim", headers=auth(delivery_token))
    assert claim.status_code == 200, claim.get_json()
    out_for_delivery = client.patch(f"/api/orders/{order_id}/status", headers=auth(delivery_token), json={"status": "OUT_FOR_DELIVERY"})
    assert out_for_delivery.status_code == 200, out_for_delivery.get_json()
    delivered = client.patch(f"/api/orders/{order_id}/status", headers=auth(delivery_token), json={"status": "DELIVERED"})
    assert delivered.status_code == 200, delivered.get_json()

    final = client.get(f"/api/orders/{order_id}", headers=auth(customer_token))
    assert final.status_code == 200
    persisted = final.get_json()["order"]
    assert persisted["status"] == "DELIVERED"
    assert [entry["status"] for entry in persisted["status_history"]] == [
        "PLACED",
        "ACCEPTED",
        "PREPARING",
        "OUT_FOR_DELIVERY",
        "DELIVERED",
    ]
    publisher = client.application.extensions["foodflow_publisher"]
    assert len(publisher.events) == 4
    assert publisher.events[-1]["status"] == "DELIVERED"


def test_invalid_transition_is_rejected_without_mutating_order(client):
    customer = register(client, "Asha", "asha@example.com", "password123", "customer")
    restaurant_user = register(client, "Maya", "maya@example.com", "password123", "restaurant")
    customer_token = customer["access_token"]
    restaurant_token = restaurant_user["access_token"]
    rest = client.post("/api/restaurants", headers=auth(restaurant_token), json={"name": "Maya Meals", "address": "Campus Road"}).get_json()["restaurant"]
    menu = client.post(f"/api/restaurants/{rest['restaurant_id']}/menu", headers=auth(restaurant_token), json={"name": "Bowl", "price": 100}).get_json()["menu_item"]
    order = client.post("/api/orders", headers=auth(customer_token), json={"restaurant_id": rest["restaurant_id"], "items": [{"menu_item_id": menu["menu_item_id"]}]}).get_json()["order"]

    response = client.patch(f"/api/orders/{order['order_id']}/status", headers=auth(restaurant_token), json={"status": "DELIVERED"})
    assert response.status_code == 409
    unchanged = client.get(f"/api/orders/{order['order_id']}", headers=auth(customer_token)).get_json()["order"]
    assert unchanged["status"] == "PLACED"
    assert len(client.application.extensions["foodflow_publisher"].events) == 0


def test_restaurant_dispatches_and_delivery_claims_out_for_delivery_order(client):
    customer = register(client, "Customer", "dispatch-customer@example.com", "password123", "customer")
    restaurant_user = register(client, "Owner", "dispatch-owner@example.com", "password123", "restaurant")
    delivery_user = register(client, "Rider", "dispatch-rider@example.com", "password123", "delivery")
    restaurant_token = restaurant_user["access_token"]
    customer_token = customer["access_token"]
    delivery_token = delivery_user["access_token"]

    restaurant = client.post("/api/restaurants", headers=auth(restaurant_token), json={"name": "Dispatch Kitchen", "address": "Main Road"}).get_json()["restaurant"]
    item = client.post(
        f"/api/restaurants/{restaurant['restaurant_id']}/menu",
        headers=auth(restaurant_token),
        json={"name": "Dispatch Bowl", "price": 150},
    ).get_json()["menu_item"]
    order = client.post(
        "/api/orders",
        headers=auth(customer_token),
        json={"restaurant_id": restaurant["restaurant_id"], "items": [{"menu_item_id": item["menu_item_id"]}]},
    ).get_json()["order"]

    assert client.patch(f"/api/orders/{order['order_id']}/status", headers=auth(restaurant_token), json={"status": "ACCEPTED"}).status_code == 200
    assert client.patch(f"/api/orders/{order['order_id']}/status", headers=auth(restaurant_token), json={"status": "PREPARING"}).status_code == 200
    dispatched = client.patch(f"/api/orders/{order['order_id']}/status", headers=auth(restaurant_token), json={"status": "OUT_FOR_DELIVERY"})
    assert dispatched.status_code == 200, dispatched.get_json()
    claimed = client.post(f"/api/orders/{order['order_id']}/claim", headers=auth(delivery_token))
    assert claimed.status_code == 200, claimed.get_json()
    delivered = client.patch(f"/api/orders/{order['order_id']}/status", headers=auth(delivery_token), json={"status": "DELIVERED"})
    assert delivered.status_code == 200, delivered.get_json()
