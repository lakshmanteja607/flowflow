# FoodFlow capstone overview

## Problem statement

Food delivery teams often work across separate views. Customers see a checkout screen but lose visibility after payment. Restaurants receive orders without a shared operational timeline. Delivery partners receive handoffs through informal messages or delayed status updates.

FoodFlow treats the order as one shared record. A customer places an order. The restaurant accepts and prepares it. The restaurant marks it out for delivery. A delivery partner claims the dispatch and marks it delivered. Every transition is saved and published as an event.

The project is sized for a two-to-four person student team. It demonstrates REST APIs, role-based security, NoSQL modeling, event notifications, responsive frontend work, and cloud deployment.

## System architecture

```text
Browser
  └─ React + Tailwind + Vite
       ├─ same-origin /api and /health calls
       └─ Nginx on EC2 :80/:443
            └─ Gunicorn + Flask on 127.0.0.1:5000
                 ├─ DynamoDB: Users, Restaurants, MenuItems, Orders
                 └─ SNS: foodflow-order-events
```

The frontend stores the JWT and role in localStorage. The Flask API validates the token on protected routes. The repository layer selects an in-memory implementation for local tests or a boto3 DynamoDB implementation for AWS. The publisher layer selects an in-memory event list or an SNS topic.

Nginx serves the compiled React files and proxies `/api/*` and `/health` to Gunicorn. Port 5000 is not public. The production service receives AWS permissions from the EC2 instance profile.

## Roles and responsibilities

| Role | Main actions | Data it can access |
|---|---|---|
| Customer | Register, browse restaurants, add menu items to a cart, place orders, cancel early orders, follow status history | Own profile and orders; public restaurant and menu data |
| Restaurant | Create its storefront, add and toggle menu items, accept orders, prepare orders, dispatch orders, cancel eligible orders | Its restaurant, menu, and incoming orders |
| Delivery partner | View unclaimed dispatched orders, claim a route, mark a claimed order delivered | Available dispatches and assigned delivery orders |

The API uses JWT bearer tokens. Each token contains the user ID, email, role, issue time, and expiration. Route decorators reject missing or invalid tokens. Route handlers check ownership again for restaurant and order operations.

## Order lifecycle

```text
PLACED
  ├─ ACCEPTED       restaurant
  └─ CANCELLED      customer or restaurant while eligible

ACCEPTED
  ├─ PREPARING      restaurant
  └─ CANCELLED      customer or restaurant while eligible

PREPARING
  ├─ OUT_FOR_DELIVERY  restaurant dispatch
  └─ CANCELLED         restaurant while eligible

OUT_FOR_DELIVERY
  └─ DELIVERED       delivery partner assigned to the order
```

The backend retains a compatibility path where a delivery partner can claim a preparing order and then move it out for delivery. The primary Phase 3 demonstration uses the restaurant dispatch path shown above.

## DynamoDB schema

FoodFlow uses separate pay-per-request tables. Each table uses a stable string identifier as its primary key.

| Table | Primary key | Important attributes | Indexes |
|---|---|---|---|
| `foodflow_users` | `user_id` | `name`, `email`, `password_hash`, `role`, `created_at` | None; login performs an email lookup |
| `foodflow_restaurants` | `restaurant_id` | `owner_id`, `name`, `cuisine`, `address`, `is_open`, `created_at` | None in the starter schema |
| `foodflow_menu_items` | `menu_item_id` | `restaurant_id`, `name`, `description`, `price`, `is_available`, `created_at` | `restaurant_id-index` |
| `foodflow_orders` | `order_id` | `customer_id`, `restaurant_id`, `restaurant_owner_id`, `delivery_partner_id`, `items`, totals, `status`, `status_history`, timestamps | `customer_id-index`, `restaurant_owner_id-index`, `delivery_partner_id-index` |

An order stores a snapshot of each ordered item. This keeps the receipt stable if a restaurant later changes a menu price. `status_history` stores the status, actor ID, actor role, and timestamp for each transition.

The provisioning script uses `PAY_PER_REQUEST`. This removes capacity planning for the capstone deployment. A larger production workload should review billing, hot keys, pagination, and index utilization.

## IAM least privilege

The EC2 runtime policy in `aws/ec2-food-delivery-policy.json` grants CRUD, query, scan, and table description actions only on the four FoodFlow tables and their indexes. It grants `sns:Publish` only to the FoodFlow order-events topic.

The runtime policy does not grant table creation, IAM management, SNS subscription management, or unrestricted AWS access. The one-time provisioning command runs with an operator identity. The application then uses the instance profile through boto3's default credential chain.

The policy file uses region and account placeholders so the same project can be reviewed before deployment. The deployment guide resolves those placeholders and creates the IAM policy with the AWS CLI.

## SNS event flow

1. A protected route validates the actor and requested status.
2. The order repository saves the new status and appends to `status_history`.
3. The publisher creates an `order.status_changed` message.
4. The AWS publisher calls `sns:Publish` on `foodflow-order-events`.
5. Email or SMS subscribers receive the notification after their subscription is confirmed.

The message includes the order ID, new status, customer ID, restaurant ID, delivery partner ID when assigned, actor ID, actor role, and event time. Mock mode records the same payload in memory, which makes tests deterministic.

The current implementation persists before publishing. If SNS publishing fails, the API returns a `503` response with the persisted order and an error message. A larger deployment can add an outbox table or retry worker when delivery guarantees need to be stronger.

## Repository and frontend structure

```text
/aws
  ec2-food-delivery-policy.json
  setup_aws.py
/backend
  app.py
  auth.py
  config.py
  notifications.py
  orders.py
  storage.py
  routes/
/frontend
  src/App.jsx
  src/api.js
  src/index.css
  vite.config.js
/deploy
  ec2-trust-policy.json
  foodflow-backend.service
  nginx-foodflow.conf
/docs
  DEPLOYMENT.md
  CAPSTONE_OVERVIEW.md
/tests
  test_api.py
  test_e2e_flow.py
```

## Team split for two to four members

### Two-member team

- **Member 1 — Backend and AWS:** Flask blueprints, JWT roles, repository adapters, DynamoDB provisioning, SNS publisher, IAM policy, and Gunicorn service.
- **Member 2 — Frontend and deployment:** React dashboards, Tailwind styling, Vite proxy, Nginx configuration, EC2 setup, E2E demo, and presentation screenshots.

### Three-member team

- **Member 1 — Backend:** Auth, restaurant/menu CRUD, orders, transition validation, and tests.
- **Member 2 — Frontend:** Auth page, customer cart/timeline, restaurant dashboard, delivery dashboard, and responsive QA.
- **Member 3 — Cloud and verification:** DynamoDB/SNS setup, IAM review, EC2/Nginx/systemd deployment, E2E script, and capstone demonstration.

### Four-member team

- **Member 1 — API and security:** Flask structure, JWT guards, validation, and role permissions.
- **Member 2 — Data and events:** DynamoDB schema, boto3 repository, SNS publisher, LocalStack/mock behavior, and API tests.
- **Member 3 — Product frontend:** React/Tailwind shell, authentication, customer flow, restaurant flow, and delivery flow.
- **Member 4 — Cloud and delivery:** IAM, EC2, Gunicorn, Nginx, HTTPS, E2E demonstration, documentation, and release checklist.

## Capstone demonstration sequence

1. Open the deployed FoodFlow URL and register one account for each role.
2. Create a restaurant and menu item with the restaurant account.
3. Place an order with the customer account.
4. Use the restaurant account to accept, prepare, and dispatch the order.
5. Confirm the SNS email or SMS notification for each transition.
6. Use the delivery account to claim and deliver the order.
7. Show the customer's persisted status timeline.
8. Run `tests/test_e2e_flow.py` and show the final `DELIVERED` assertion.
9. Explain that the production API used the EC2 instance profile and no hardcoded AWS credentials.
