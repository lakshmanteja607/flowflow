# FoodFlow — Phase 1 Backend

FoodFlow is a production-oriented capstone backend for a 2–4 person team. This phase intentionally delivers only the Flask API and AWS infrastructure helpers; the React + Tailwind frontend is deferred to Phase 2.

## What is included

- Flask REST API with JWT bearer authentication.
- Roles: `customer`, `restaurant`, `delivery`.
- Mock repository and mock SNS publisher for local development.
- boto3 repository for DynamoDB and publisher for AWS SNS.
- Order lifecycle: `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`, plus `CANCELLED`.
- Order status history persisted in each order document.
- AWS table/topic provisioning script and least-privilege EC2 policy template.
- Automated API tests for auth, permissions, transitions, persistence, and event publication.

## Run locally without AWS

```bash
cd foodflow
python3 -m venv .venv
source .venv/bin/activate            # Windows PowerShell: .venv\\Scripts\\Activate.ps1
pip install -r backend/requirements.txt
cp backend/.env.example backend/.env  # Windows: Copy-Item backend/.env.example backend/.env
flask --app backend.app run --host 0.0.0.0 --port 3000
```

The example file enables `USE_MOCK_DB=True`, so no AWS credentials are required. Open `http://localhost:3000/health` or use the seeded accounts when `SEED_DEMO_DATA=True`:

- `customer@foodflow.local` / `demo123`
- `restaurant@foodflow.local` / `demo123`
- `delivery@foodflow.local` / `demo123`

For a clean in-memory store, set `SEED_DEMO_DATA=False` and use `/api/auth/register`.

## Run the tests

```bash
pytest -q
```

## API flow example

```bash
# Login as the seeded customer
CUSTOMER_TOKEN=$(curl -s http://localhost:3000/api/auth/login \\
  -H 'Content-Type: application/json' \\
  -d '{"email":"customer@foodflow.local","password":"demo123"}' | python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')

# Inspect the seeded restaurant and menu
curl http://localhost:3000/api/restaurants/rest_demo_kitchen

# Create an order (use the menu_item_id returned above)
curl -X POST http://localhost:3000/api/orders \\
  -H "Authorization: Bearer $CUSTOMER_TOKEN" \\
  -H 'Content-Type: application/json' \\
  -d '{"restaurant_id":"rest_demo_kitchen","items":[{"menu_item_id":"item_demo_bowl","quantity":1}],"delivery_address":"Campus Gate"}'
```

Registering a restaurant, creating its restaurant record, and adding menu items is the same flow for team development. The restaurant owner advances an order to `ACCEPTED` and `PREPARING`; a delivery partner claims a `PREPARING` order, then advances it to `OUT_FOR_DELIVERY` and `DELIVERED`.

## AWS setup

1. Copy `backend/.env.example` to `backend/.env` and set `USE_MOCK_DB=False`, `AWS_REGION`, and the table/topic values.
2. Use an AWS profile or IAM role supplied by the environment. Do not put keys in source control.
3. Provision the tables and topic:

```bash
python aws/setup_aws.py
```

The script creates pay-per-request tables named `foodflow_users`, `foodflow_restaurants`, `foodflow_menu_items`, and `foodflow_orders`, plus the `foodflow-order-events` SNS topic. For LocalStack/DynamoDB Local, set `AWS_ENDPOINT_URL` and use the same script.

4. Attach a resolved copy of `aws/ec2-food-delivery-policy.json` to the EC2 instance profile. Replace `<AWS_REGION>` and `<AWS_ACCOUNT_ID>` with your account values before creating the policy:

```bash
sed -e "s/<AWS_REGION>/$AWS_REGION/g" \\
    -e "s/<AWS_ACCOUNT_ID>/$AWS_ACCOUNT_ID/g" \\
    aws/ec2-food-delivery-policy.json > /tmp/foodflow-ec2-policy.json
aws iam create-policy --policy-name FoodFlowEC2Runtime --policy-document file:///tmp/foodflow-ec2-policy.json
```

The runtime policy does not grant IAM, table creation, or topic subscription permissions. Provisioning is a separate one-time operation.

## Important environment files

- `backend/.env.example` is the exact application template.
- `aws/.env.example` documents provisioning names.
- Never commit `.env` files or AWS credentials.

## Main endpoints

- `GET /health`
- `POST /api/auth/register`, `POST /api/auth/login`, `GET /api/auth/me`
- `GET /api/restaurants`, `POST /api/restaurants`, `GET /api/restaurants/:id`
- `GET /api/restaurants/:id/menu`, `POST /api/restaurants/:id/menu`
- `POST /api/orders`, `GET /api/orders`, `GET /api/orders/:id`
- `POST /api/orders/:id/claim` for delivery partners
- `PATCH /api/orders/:id/status` for authorized lifecycle changes

## Production deployment outline

The backend is packaged for Gunicorn using `backend.wsgi:app`. Phase 3 includes the systemd unit, Nginx reverse proxy, EC2/IAM/SNS runbook, and live three-role demonstration script. The AWS policy is written for an EC2 instance profile so credentials are delivered by the metadata service rather than hardcoded.

## Phase 2 frontend

The React + Tailwind frontend lives in `frontend/` and uses Vite. It includes login/registration, a customer cart and order timeline, restaurant menu/order management, and delivery pickup/delivery actions.

```bash
pnpm --dir frontend install
pnpm --dir frontend run dev
pnpm --dir frontend run check
```

In the managed runtime, Vite listens on port 3000 and proxies `/api/*` plus `/health` to Flask on port 5000. The frontend uses relative API paths by default; set `VITE_API_BASE_URL` in `frontend/.env` only when the API is deployed separately. No CORS configuration is needed for the local same-origin proxy path.

## Phase 3 production handoff

- [EC2, IAM, DynamoDB, SNS, Gunicorn, Nginx, and HTTPS deployment runbook](docs/DEPLOYMENT.md)
- [Capstone architecture, schema, security, event flow, and team guide](docs/CAPSTONE_OVERVIEW.md)
- [Automated three-role live demonstration](tests/test_e2e_flow.py)
