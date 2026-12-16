# FoodFlow Architecture

## Delivered scope
The project now includes the AWS-oriented Flask REST backend and a React/Tailwind frontend. The frontend is the managed preview process on port 3000; Flask runs on port 5000 and is exposed to the browser through Vite's same-origin `/api` and `/health` proxy.

## Backend structure
- `backend/app.py`: Flask application factory and route registration.
- `backend/config.py`: environment-driven configuration; no AWS credentials in source.
- `backend/auth.py`: password hashing, JWT creation, and role guards.
- `backend/storage.py`: repository interface with `MockRepository` and `DynamoRepository` implementations.
- `backend/notifications.py`: SNS publisher with an in-memory mock publisher.
- `backend/orders.py`: order lifecycle rules and transition authorization.
- `backend/routes/`: API blueprints for authentication, restaurants/menu, and orders.
- `aws/`: EC2 instance-profile policy and one-time DynamoDB/SNS provisioning script.
- `frontend/src/api.js`: authenticated fetch wrapper and localStorage session helpers.
- `frontend/src/App.jsx`: role-aware auth page, application shell, customer, restaurant, and delivery dashboards.
- `frontend/src/index.css`: Tailwind layers and the FoodFlow visual language.
- `deploy/`: EC2 trust policy, Gunicorn systemd unit, and Nginx reverse proxy configuration.
- `docs/`: production deployment runbook and capstone handoff report.
- `tests/test_e2e_flow.py`: standard-library live demonstration of the complete order journey.

## AWS data model
The provisioning script creates four pay-per-request DynamoDB tables: Users, Restaurants, MenuItems, and Orders. Orders use `order_id` as the primary key and add customer, restaurant, and delivery-partner GSIs for role-specific listing. Every order document stores a `status_history` array so transitions remain auditable.

## Runtime behavior
`USE_MOCK_DB=True` uses a thread-safe in-memory repository and mock publisher; it needs no AWS account or credentials. With `USE_MOCK_DB=False`, boto3 uses the EC2 instance profile or the developer's normal AWS credential chain. The application never accepts AWS keys from request bodies and never hardcodes them.

The frontend reads `VITE_API_BASE_URL` when provided; otherwise it calls relative `/api` paths. In local/managed development, Vite proxies those paths to Flask on port 5000, avoiding CORS issues. The frontend persists `foodflow_token`, `foodflow_user`, and `foodflow_role` in localStorage so a refresh keeps the current role workspace.

## Security and authorization
JWT bearer tokens identify the user and role. Customer, restaurant, and delivery endpoints use explicit role guards. Order transitions are validated against the lifecycle graph and the actor's ownership/assignment. A successful status change writes the updated order and publishes one SNS event containing the new status and actor metadata.

## Local and EC2 execution
Local development runs Flask with the mock repository by default. AWS development can point boto3 at LocalStack/DynamoDB Local using `AWS_ENDPOINT_URL`. EC2 deployment uses Gunicorn behind Nginx and a systemd unit; the instance role receives only table CRUD/query permissions and SNS publish access for FoodFlow resources.

## Frontend experience
The interface uses a calm editorial dashboard style: dark moss navigation, lime action accents, cream surfaces, compact status pills, and timeline-first order cards. Customers browse kitchens and build one-restaurant carts; restaurant owners create/toggle menu items and advance orders; delivery partners see unclaimed `OUT_FOR_DELIVERY` orders, claim them, and mark them delivered.
