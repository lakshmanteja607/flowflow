"""Provision FoodFlow DynamoDB tables and SNS topic.

Run once with an AWS profile, SSO session, or deployment identity that is allowed
to create these resources. The Flask runtime itself uses the narrower EC2 policy.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import boto3
from botocore.exceptions import ClientError
from dotenv import load_dotenv

load_dotenv(Path(__file__).with_name(".env"))
load_dotenv(Path(__file__).parent.parent / "backend" / ".env")

REGION = os.getenv("AWS_REGION", "ap-south-1")
ENDPOINT_URL = os.getenv("AWS_ENDPOINT_URL") or None
TABLES = {
    "users": os.getenv("USERS_TABLE", "foodflow_users"),
    "restaurants": os.getenv("RESTAURANTS_TABLE", "foodflow_restaurants"),
    "menu_items": os.getenv("MENU_ITEMS_TABLE", "foodflow_menu_items"),
    "orders": os.getenv("ORDERS_TABLE", "foodflow_orders"),
}
TOPIC_NAME = os.getenv("SNS_TOPIC_NAME", "foodflow-order-events")


def dynamodb_client():
    return boto3.client("dynamodb", region_name=REGION, endpoint_url=ENDPOINT_URL)


def create_table(client, name: str, key_schema: list[dict], attributes: list[dict], gsis: list[dict] | None = None) -> str:
    payload = {
        "TableName": name,
        "AttributeDefinitions": attributes,
        "KeySchema": key_schema,
        "BillingMode": "PAY_PER_REQUEST",
        "Tags": [{"Key": "Project", "Value": "FoodFlow"}],
    }
    if gsis:
        payload["GlobalSecondaryIndexes"] = gsis
    try:
        response = client.create_table(**payload)
        client.get_waiter("table_exists").wait(TableName=name)
        return response["TableDescription"]["TableArn"]
    except client.exceptions.ResourceInUseException:
        description = client.describe_table(TableName=name)["Table"]
        return description["TableArn"]


def gsi(index_name: str, key_name: str) -> dict:
    return {
        "IndexName": index_name,
        "KeySchema": [{"AttributeName": key_name, "KeyType": "HASH"}, {"AttributeName": "created_at", "KeyType": "RANGE"}],
        "Projection": {"ProjectionType": "ALL"},
    }


def main() -> None:
    ddb = dynamodb_client()
    table_arns = {}
    table_arns["users"] = create_table(
        ddb,
        TABLES["users"],
        [{"AttributeName": "user_id", "KeyType": "HASH"}],
        [{"AttributeName": "user_id", "AttributeType": "S"}],
    )
    table_arns["restaurants"] = create_table(
        ddb,
        TABLES["restaurants"],
        [{"AttributeName": "restaurant_id", "KeyType": "HASH"}],
        [{"AttributeName": "restaurant_id", "AttributeType": "S"}],
    )
    table_arns["menu_items"] = create_table(
        ddb,
        TABLES["menu_items"],
        [{"AttributeName": "menu_item_id", "KeyType": "HASH"}],
        [
            {"AttributeName": "menu_item_id", "AttributeType": "S"},
            {"AttributeName": "restaurant_id", "AttributeType": "S"},
            {"AttributeName": "created_at", "AttributeType": "S"},
        ],
        [gsi("restaurant_id-index", "restaurant_id")],
    )
    table_arns["orders"] = create_table(
        ddb,
        TABLES["orders"],
        [{"AttributeName": "order_id", "KeyType": "HASH"}],
        [
            {"AttributeName": "order_id", "AttributeType": "S"},
            {"AttributeName": "customer_id", "AttributeType": "S"},
            {"AttributeName": "restaurant_owner_id", "AttributeType": "S"},
            {"AttributeName": "delivery_partner_id", "AttributeType": "S"},
            {"AttributeName": "created_at", "AttributeType": "S"},
        ],
        [
            gsi("customer_id-index", "customer_id"),
            gsi("restaurant_owner_id-index", "restaurant_owner_id"),
            gsi("delivery_partner_id-index", "delivery_partner_id"),
        ],
    )

    sns = boto3.client("sns", region_name=REGION, endpoint_url=ENDPOINT_URL)
    topic_arn = sns.create_topic(Name=TOPIC_NAME)["TopicArn"]
    print(json.dumps({"region": REGION, "tables": table_arns, "sns_topic_arn": topic_arn}, indent=2))


if __name__ == "__main__":
    main()
