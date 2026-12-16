"""Order event publishers for SNS and local mock mode."""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

import boto3

logger = logging.getLogger(__name__)


class EventPublisher:
    def publish_order_status_changed(self, order: dict, actor: dict) -> dict:  # pragma: no cover - interface
        raise NotImplementedError


class MockEventPublisher(EventPublisher):
    def __init__(self):
        self.events: list[dict] = []

    def publish_order_status_changed(self, order: dict, actor: dict) -> dict:
        actor_id = actor.get("user_id") or actor.get("sub")
        event = {
            "event_type": "order.status_changed",
            "event_id": f"evt_{len(self.events) + 1:06d}",
            "occurred_at": datetime.now(timezone.utc).isoformat(),
            "order_id": order["order_id"],
            "status": order["status"],
            "customer_id": order["customer_id"],
            "restaurant_id": order["restaurant_id"],
            "delivery_partner_id": order.get("delivery_partner_id"),
            "actor_id": actor_id,
            "actor_role": actor["role"],
        }
        self.events.append(event)
        logger.info("Mock SNS event: %s", event)
        return event


class SNSEventPublisher(EventPublisher):
    def __init__(self, config: dict):
        self.topic_arn = config["SNS_TOPIC_ARN"]
        if not self.topic_arn:
            raise ValueError("SNS_TOPIC_ARN is required when USE_MOCK_DB=False")
        self.client = boto3.client(
            "sns",
            region_name=config["AWS_REGION"],
            endpoint_url=config.get("AWS_ENDPOINT_URL") or None,
        )

    def publish_order_status_changed(self, order: dict, actor: dict) -> dict:
        actor_id = actor.get("user_id") or actor.get("sub")
        message = {
            "event_type": "order.status_changed",
            "order_id": order["order_id"],
            "status": order["status"],
            "customer_id": order["customer_id"],
            "restaurant_id": order["restaurant_id"],
            "delivery_partner_id": order.get("delivery_partner_id"),
            "actor_id": actor_id,
            "actor_role": actor["role"],
            "occurred_at": datetime.now(timezone.utc).isoformat(),
        }
        response = self.client.publish(
            TopicArn=self.topic_arn,
            Subject=f"FoodFlow order {order['order_id']} is {order['status']}",
            Message=json.dumps(message),
        )
        return {"message_id": response["MessageId"], **message}


def build_publisher(config: dict) -> EventPublisher:
    if config.get("USE_MOCK_DB", True):
        return MockEventPublisher()
    return SNSEventPublisher(config)
