# FoodFlow Requirements

## Current milestone: Phase 3 — Production AWS EC2 Deployment & Capstone Documentation

1. Keep the project split into `backend/`, `frontend/`, and `aws/`.
2. Use Python Flask REST APIs with JWT role-based authentication for `customer`, `restaurant`, and `delivery` roles.
3. Support DynamoDB persistence for Users, Restaurants, MenuItems, and Orders using boto3.
4. Provide a local fallback selected by `USE_MOCK_DB=True`; local endpoint tests must run without AWS credentials.
5. Provision the DynamoDB tables and SNS topic with `aws/setup_aws.py`.
6. Provide a least-privilege EC2 instance-profile policy in `aws/ec2-food-delivery-policy.json` with no hardcoded credentials.
7. Persist every order status transition and publish an SNS event for each successful transition.
8. Support the order lifecycle `PLACED → ACCEPTED → PREPARING → OUT_FOR_DELIVERY → DELIVERED`, plus `CANCELLED`.
9. Include exact `.env.example` files and setup/test commands.
10. Add automated tests for authentication, role protection, order transitions, persistence behavior, and notification behavior in mock mode.
11. Build a responsive React + Tailwind frontend with Vite, role-aware dashboards, localStorage session persistence, and a configurable API base URL.
12. Customer dashboard must browse restaurants/menu items, manage a cart, place orders, and show status-history timelines.
13. Restaurant dashboard must create/toggle menu items, view incoming orders, and move them through accepted, preparing, out-for-delivery, or cancelled states.
14. Delivery dashboard must show ready `OUT_FOR_DELIVERY` orders, claim them, and mark them delivered.
15. Vite must proxy `/api` and `/health` to the Flask process in local development; lint and production build must pass.
16. Provide an Ubuntu EC2 deployment guide with Security Groups, IAM instance profile setup, DynamoDB/SNS provisioning, HTTPS, Gunicorn, and Nginx instructions.
17. Provide checked-in `systemd` and Nginx production configuration files with Gunicorn on port 5000 and `USE_MOCK_DB=False`.
18. Provide a dependency-light E2E script that demonstrates the complete customer → restaurant → delivery flow against a configured base URL.
19. Provide a capstone report describing the problem, architecture, schema, IAM boundaries, SNS flow, and team split.

## Runtime environments
Local and managed development remain split into Vite on port 3000 and Flask on port 5000. Production uses Nginx on ports 80/443 and Gunicorn on 127.0.0.1:5000, with DynamoDB and SNS accessed through the EC2 instance profile.
