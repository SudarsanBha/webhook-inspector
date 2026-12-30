Webhook Inspector

A backend application built with FastAPI that allows developers to create webhook endpoints, receive HTTP requests, and inspect captured webhook events through a secure REST API.

Webhook Inspector provides a centralized environment for capturing, storing, filtering, and reviewing webhook requests without requiring external services to authenticate with the inspector.

Features

Authentication and User Management

- User registration and login.
- JWT-based authentication.
- Argon2 password hashing.
- Protected API endpoints.
- Active-user verification.
- User-specific resource ownership.

Webhook Endpoint Management

- Create unique webhook endpoints.
- Generate secure webhook tokens.
- Store SHA-256 token hashes rather than plaintext tokens.
- Activate, deactivate, update, and delete endpoints.
- Configure endpoint expiration during creation.
- Paginated endpoint listing.

Webhook Capture

- Receive GET, POST, PUT, PATCH, and DELETE requests.
- Token-based webhook identification.
- Capture request headers, query parameters, body, HTTP method, and source IP.
- Maximum request body size of 1 MB.
- Redis-backed rate limiting.
- HTTP 429 responses when rate limits are exceeded.
- HTTP 503 responses when Redis is unavailable.

Request Inspection

- Paginated webhook request history.
- Filter by HTTP method.
- Filter by date range.
- Search captured request bodies.
- Retrieve individual webhook requests.
- Replay captured requests into the inspector's history.

Replay creates a new database record using the original captured request data. It does not forward the request to an external destination.

Security

- JWT access-token authentication.
- Argon2 password hashing.
- SHA-256 hashing of webhook tokens.
- Sensitive header redaction.
- Sensitive query parameter redaction.
- Sensitive JSON body field redaction.
- Request ownership validation.
- Production configuration validation.
- Redis-backed rate limiting with fail-closed behavior.

Data Retention

- Configurable webhook request retention period (default: 30 days).
- Service functions for deleting old webhook requests.
- Service functions for deleting expired endpoints.

Note: Cleanup functions are implemented in the retention service but must currently be invoked separately. Automatic scheduling is not implemented.

---

Technology Stack

Technology| Purpose
Python 3.13| Programming language
FastAPI| REST API framework
SQLAlchemy| ORM and database operations
PostgreSQL| Production database
SQLite| Local development default
Alembic| Database migrations
Redis| Rate limiting
Pydantic| Data validation and settings
JWT| Authentication
Argon2| Password hashing
Pytest| Automated testing
pytest-cov| Test coverage
Ruff| Linting and formatting
Docker| Containerization
Docker Compose| Multi-container orchestration

---

Architecture

The application follows a layered structure that separates HTTP routing, business logic, database access, validation, and security.

webhook-inspector/
├── alembic/
├── app/
│   ├── core/
│   │   ├── config.py
│   │   ├── dependencies.py
│   │   ├── redis.py
│   │   ├── security.py
│   │   ├── token.py
│   │   └── webhook_security.py
│   │
│   ├── db/
│   │   ├── base.py
│   │   ├── database.py
│   │   └── dependencies.py
│   │
│   ├── models/
│   │   ├── endpoint.py
│   │   ├── user.py
│   │   └── webhook_request.py
│   │
│   ├── routers/
│   │   ├── auth.py
│   │   ├── endpoints.py
│   │   └── webhook.py
│   │
│   ├── schemas/
│   │   ├── endpoint.py
│   │   ├── token.py
│   │   ├── user.py
│   │   └── webhook.py
│   │
│   ├── services/
│   │   ├── auth_service.py
│   │   ├── endpoint_service.py
│   │   ├── rate_limit_service.py
│   │   ├── redaction_service.py
│   │   ├── retention_service.py
│   │   ├── user_service.py
│   │   └── webhook_service.py
│   │
│   └── main.py
│
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_db_dependencies.py
│   ├── test_dependencies.py
│   ├── test_endpoints.py
│   ├── test_endpoint_delete.py
│   ├── test_endpoint_expiration_schema.py
│   ├── test_endpoint_listing.py
│   ├── test_endpoint_retrieval.py
│   ├── test_endpoint_service.py
│   ├── test_endpoint_update.py
│   ├── test_endpoint_update_schema.py
│   ├── test_rate_limit_service.py
│   ├── test_redaction_service.py
│   ├── test_retention_service.py
│   ├── test_setup.py
│   ├── test_user_service.py
│   ├── test_webhook_history_routes.py
│   ├── test_webhook_routes.py
│   ├── test_webhook_schemas.py
│   ├── test_webhook_security.py
│   └── test_webhook_service.py
│
├── .dockerignore
├── .gitignore
├── alembic.ini
├── docker-compose.yml
├── docker-compose.prod.yml
├── Dockerfile
├── pyproject.toml
├── requirements.txt
└── README.md

Webhook Workflow

1. A user registers and authenticates.
2. The user creates a webhook endpoint.
3. The application generates a unique webhook token and returns it once.
4. An external service sends an HTTP request to the generated webhook URL.
5. The application identifies the endpoint using the webhook token.
6. Redis checks the endpoint's rate limit.
7. The request body is checked against the 1 MB size limit.
8. Sensitive information is redacted.
9. The request is stored in the database.
10. The authenticated endpoint owner can inspect the captured request.

External webhook senders do not need a JWT. The webhook token identifies the destination endpoint.

---

API Documentation

Once the application is running, interactive API documentation is available at:

- Swagger UI: "/docs"
- ReDoc: "/redoc"
- OpenAPI schema: "/openapi.json"

Authentication

Method| Endpoint| Description| Authentication
POST| "/api/auth/register"| Register a user| Public
POST| "/api/auth/login"| Authenticate and obtain JWT| Public
GET| "/api/auth/me"| Retrieve current user| Bearer JWT

Webhook Endpoints

Method| Endpoint| Description
POST| "/api/endpoints/"| Create endpoint
GET| "/api/endpoints/"| List endpoints
GET| "/api/endpoints/{endpoint_id}"| Retrieve endpoint
PATCH| "/api/endpoints/{endpoint_id}"| Update endpoint
DELETE| "/api/endpoints/{endpoint_id}"| Delete endpoint

All endpoint-management routes require authentication and enforce ownership.

Webhook Receiving

Method| Endpoint| Description
GET| "/api/webhooks/{webhook_token}"| Receive GET webhook
POST| "/api/webhooks/{webhook_token}"| Receive POST webhook
PUT| "/api/webhooks/{webhook_token}"| Receive PUT webhook
PATCH| "/api/webhooks/{webhook_token}"| Receive PATCH webhook
DELETE| "/api/webhooks/{webhook_token}"| Receive DELETE webhook

Webhook receiving uses the endpoint token rather than JWT authentication.

Webhook Request Inspection

Method| Endpoint| Description
GET| "/api/webhooks/endpoints/{endpoint_id}/requests"| List captured requests
GET| "/api/webhooks/endpoints/{endpoint_id}/requests/{request_id}"| Retrieve a captured request
POST| "/api/webhooks/endpoints/{endpoint_id}/requests/{request_id}/replay"| Replay a captured request into history

Request history supports pagination, method filtering, date filtering, and body search.

Replay creates a new database record using the original request data. It does not forward the request to an external destination.

Other Routes

Method| Endpoint| Description
GET| "/api/health"| Application health endpoint
GET| "/api/protected"| Protected authentication test

The health endpoint reports application status; it is not a comprehensive database and Redis readiness check.

---

Local Development Setup

Prerequisites

- Python 3.13
- Git
- Redis
- PostgreSQL (optional for local SQLite development)
- Docker Desktop (for containerized development)

1. Clone the Repository

git clone <YOUR_GITHUB_REPOSITORY_URL>
cd webhook-inspector

2. Create a Virtual Environment

Windows PowerShell:

python -m venv venv
.\venv\Scripts\Activate.ps1

3. Install Dependencies

python -m pip install -r requirements.txt

4. Configure Environment Variables

Create a ".env" file in the project root.

Example:

APP_NAME=Webhook Inspector
APP_ENV=development
DEBUG=true
DATABASE_URL=sqlite:///./webhook_inspector.db
REDIS_URL=redis://localhost:6379/0
WEBHOOK_REQUEST_RETENTION_DAYS=30
SECRET_KEY=REPLACE_WITH_A_SECURE_RANDOM_SECRET
ACCESS_TOKEN_EXPIRE_MINUTES=30

Generate a secure secret:

python -c "import secrets; print(secrets.token_urlsafe(64))"

Never commit ".env" files or expose secret values.

Important: Redis must be available for webhook receiving and rate limiting. The local development configuration expects Redis at "localhost:6379".

5. Run Database Migrations

alembic upgrade head

6. Start the Application

uvicorn app.main:app --reload

Open:

"http://localhost:8000/docs"

---

Docker Development Setup

The development Compose configuration starts three services:

- FastAPI application
- PostgreSQL database
- Redis

Create ".env.docker" in the project root:

POSTGRES_PASSWORD=REPLACE_WITH_A_SECURE_PASSWORD
SECRET_KEY=REPLACE_WITH_A_SECURE_RANDOM_SECRET

Start the development environment:

docker compose --env-file .env.docker -f docker-compose.yml up -d --build

Check service status:

docker compose --env-file .env.docker -f docker-compose.yml ps

View application logs:

docker compose --env-file .env.docker -f docker-compose.yml logs -f api

Open Swagger:

"http://localhost:8001/docs"

Stop the development containers:

docker compose --env-file .env.docker -f docker-compose.yml down

This command preserves the named PostgreSQL volume.

---

Production Compose Setup

A separate Compose configuration is provided for production-style deployment testing.

Create ".env.prod":

POSTGRES_PASSWORD=REPLACE_WITH_A_SECURE_PASSWORD
SECRET_KEY=REPLACE_WITH_A_SECURE_RANDOM_SECRET
REDIS_PASSWORD=REPLACE_WITH_A_SECURE_REDIS_PASSWORD
API_PORT=8002

Start production services using a separate Compose project name:

docker compose -p webhook-inspector-prod --env-file .env.prod -f docker-compose.prod.yml up -d --build

Check service status:

docker compose -p webhook-inspector-prod --env-file .env.prod -f docker-compose.prod.yml ps

View API logs:

docker compose -p webhook-inspector-prod --env-file .env.prod -f docker-compose.prod.yml logs -f api

Open Swagger:

"http://localhost:8002/docs"

Stop production containers without deleting persistent volumes:

docker compose -p webhook-inspector-prod --env-file .env.prod -f docker-compose.prod.yml down

Important: Do not use "down -v" unless you intentionally want to delete the database volumes and their data.

The production configuration provides:

- PostgreSQL database.
- Password-protected Redis.
- Production application settings.
- Database and Redis health checks.
- API health checks.
- Automatic database migrations during API startup.
- A separate persistent PostgreSQL volume.

This is a local production-style deployment configuration, not a claim that the application is publicly hosted.

---

Environment Variables

Application Variables

Variable| Description| Default
"APP_NAME"| Application name| Webhook Inspector
"APP_ENV"| Application environment| development
"DEBUG"| Debug mode| true
"DATABASE_URL"| Database connection URL| SQLite
"REDIS_URL"| Redis connection URL| localhost Redis
"WEBHOOK_REQUEST_RETENTION_DAYS"| Request retention period| 30
"SECRET_KEY"| JWT signing secret| Required
"ACCESS_TOKEN_EXPIRE_MINUTES"| JWT access-token lifetime| 30

Docker-Specific Variables

Variable| Description
"POSTGRES_PASSWORD"| PostgreSQL password
"REDIS_PASSWORD"| Production Redis password
"API_PORT"| Host port for production API

Production configuration rejects debug mode, non-PostgreSQL database URLs, and Redis URLs with invalid schemes. These checks validate configuration values, not actual infrastructure connectivity or deployment security.

---

Testing

Run the full test suite:

pytest -q

Run tests with coverage:

pytest --cov=app --cov-branch --cov-report=term-missing

Run Ruff linting:

ruff check app tests

Check formatting:

ruff format --check app tests

Database migration check:

alembic check

---

Security Considerations

- Passwords are hashed using Argon2.
- JWT access tokens are signed using a configurable secret.
- Webhook tokens are stored as SHA-256 hashes.
- Sensitive webhook data is redacted before database storage.
- Endpoint management and request inspection enforce user ownership.
- Webhook request bodies have a 1 MB size limit.
- Redis rate limiting fails closed when Redis is unavailable.
- Production configuration requires PostgreSQL and a valid Redis URL scheme.
- Environment files containing secrets must remain outside version control.

For public deployment, configure HTTPS through a reverse proxy or managed ingress, use secure secret management, and establish database backups and operational monitoring.

---

## Project Status

Webhook Inspector has completed its core backend implementation, automated testing, security review, Docker configuration, and public cloud deployment.

The application is publicly deployed using:

- Render: FastAPI application hosting.
- Neon: Managed PostgreSQL database.
- Upstash: Managed Redis for rate limiting.

### Verified capabilities

- Automated test suite: 235 passing tests.
- Database migrations managed with Alembic.
- JWT authentication and user management.
- Secure webhook endpoint creation and token verification.
- Webhook capture across GET, POST, PATCH, PUT, and DELETE methods.
- Request history, filtering, and replay.
- Sensitive request-data redaction.
- Redis-backed rate limiting.
- Fail-closed behaviour when Redis is unavailable.
- Application logging for Redis failures.
- Docker development and production configurations.
- Public deployment health checks and live API testing.
- Verified database persistence, webhook replay, rate limiting, and Redis failure recovery.

### Deployment

The public API is available at:

https://webhook-inspector-api-fsvq.onrender.com

Interactive API documentation:

https://webhook-inspector-api-fsvq.onrender.com/docs

Health check:

https://webhook-inspector-api-fsvq.onrender.com/api/health

The current deployment uses free-tier cloud services and is intended for portfolio demonstration and testing. Free-tier availability and performance limitations apply.

---

### License
