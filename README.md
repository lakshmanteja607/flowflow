# FoodFlow

FoodFlow is a role-aware online food delivery platform prototype that makes the complete order journey visible to customers, restaurants, and delivery partners. The project combines a React/Vite frontend with a Flask API and a mock-data mode designed for local demos and capstone evaluation.

## What the project demonstrates

- Customer, restaurant, and delivery-partner workspaces
- Account registration and login with JWT-based sessions
- Restaurant discovery with search and cuisine/menu filtering
- Menu browsing, cart management, delivery address capture, and order placement
- Order status progression from placed through delivered or cancelled
- A visible status timeline showing each operational handoff
- Restaurant order acceptance and menu-management flows
- Delivery-partner pickup claiming and status updates
- Demo-data reset for repeatable local presentations
- AWS-oriented production structure for DynamoDB and SNS notifications

## Architecture

```text
frontend/    React 18 + Vite + Tailwind CSS user interface
backend/     Flask API, authentication, order workflows, storage adapters
aws/         AWS provisioning and runtime policy files
deploy/      systemd and Nginx production configuration
docs/        architecture, requirements, and deployment runbooks
tests/       backend and end-to-end test coverage
```

The frontend calls same-origin `/api/...` routes. In local mock mode, the Flask API serves the demo data without requiring AWS credentials. The production deployment notes describe the AWS-backed path using DynamoDB, SNS, an EC2 instance, Gunicorn, and Nginx.

## Quick start

### Prerequisites

- Node.js 18 or newer
- Python 3.11 or newer
- npm (the checked-in `frontend/package-lock.json` can be used for reproducible installs)

### Start the local demo on Windows

Run:

```bat
start_foodflow.bat
```

This starts the Flask API in mock mode, starts the Vite development server on port 3000, and opens the frontend in a browser.

### Start manually

From the repository root:

```powershell
# Terminal 1: API
$env:PYTHONPATH = "$PWD;$PWD\backend"
$env:USE_MOCK_DB = "True"
.\venv\Scripts\python.exe .\backend\app.py

# Terminal 2: frontend
npm --prefix frontend install
npm --prefix frontend run dev
```

Open <http://localhost:3000>.

## Useful commands

```bash
npm --prefix frontend run build
npm --prefix frontend run lint
pytest
```

The frontend build output is written to `frontend/dist/`. Backend tests use an isolated in-memory mock repository, while the local demo can persist its state in `backend/local_data.json`. Generated dependencies, local environments, build output, caches, and `.env` files are excluded through `.gitignore`.

### Test and build checklist

Run the following from the repository root before opening a pull request:

```powershell
pytest
npm --prefix frontend run lint
npm --prefix frontend run build
```

The backend test suite covers registration, role authorization, order lifecycle transitions, delivery dispatch, and event publication. The frontend checks enforce the ESLint configuration and verify that the production bundle can be generated.

## Demo notes

Mock mode is intended for a safe, repeatable demonstration and does not need AWS access keys. Create accounts using the role selector on the sign-up screen. The sidebar includes **Reset demo data** so the workflow can be replayed from a clean state.

For a real deployment, copy the relevant example environment files and use a strong `JWT_SECRET`. Never commit credentials or production `.env` files. The backend supports AWS-backed storage and SNS notification configuration; see [`docs/FoodFlow production deployment.md`](docs/FoodFlow%20production%20deployment.md) for the full EC2 runbook.

## Deploying the frontend to Vercel

The recommended Vercel project root is `frontend`:

- **Framework preset:** Vite
- **Root directory:** `frontend`
- **Build command:** `npm run build`
- **Output directory:** `dist`
- **Install command:** `npm install`

The deployed frontend expects the API to be reachable from the same origin under `/api`. If the API is hosted separately, update `frontend/src/api.js` to use the public API base URL or add the appropriate Vercel rewrite/proxy configuration before production use. Vercel deployment does not replace the Flask runtime or provision AWS resources.

### Vercel account storage

Vercel mock mode reads the bundled `backend/local_data.json` demo data but never writes to the serverless filesystem. New mock-mode accounts are held only in the warm function instance, so mock mode is suitable for a demo but is not durable or guaranteed to work across devices or cold starts. The API returns a diagnostic `code` and `detail` for unexpected errors and logs the exception server-side.

For cross-device registration and sign-in, configure the existing DynamoDB adapter in Vercel and set these backend environment variables for Production:

```text
USE_MOCK_DB=False
JWT_SECRET=<long-random-secret>
AWS_REGION=ap-south-1
AWS_ACCESS_KEY_ID=<aws-access-key>
AWS_SECRET_ACCESS_KEY=<aws-secret-key>
USERS_TABLE=foodflow_users
RESTAURANTS_TABLE=foodflow_restaurants
MENU_ITEMS_TABLE=foodflow_menu_items
ORDERS_TABLE=foodflow_orders
```

The four DynamoDB tables must exist with the key fields used by the backend. `SNS_TOPIC_ARN` is optional for notifications. Do not place these values in GitHub; add them in **Vercel → Project Settings → Environment Variables**, then redeploy both services.

## Repository documentation

- [`docs/FoodFlow Architecture.md`](docs/FoodFlow%20Architecture.md) — system structure and design decisions
- [`docs/FoodFlow Requirements.md`](docs/FoodFlow%20Requirements.md) — product requirements
- [`docs/FoodFlow capstone overview.md`](docs/FoodFlow%20capstone%20overview.md) — project context and scope
- [`docs/FoodFlow production deployment.md`](docs/FoodFlow%20production%20deployment.md) — AWS/EC2 production runbook

## License

This repository is a project prototype and does not currently declare a software license.
