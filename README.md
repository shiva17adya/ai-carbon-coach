# AI Carbon Coach

AI Carbon Coach is a full-stack sustainability platform that helps users log daily activities, understand their carbon footprint, and receive personalized recommendations for reducing emissions. The application combines activity tracking, carbon calculation, analytics, gamification, machine learning predictions, and AI-powered coaching.

## Project Overview

The platform is designed for users who want a practical way to measure and improve their daily sustainability habits.

Core capabilities include:

- User registration, login, JWT access tokens, and refresh tokens
- User profile management and preference storage
- Daily activity logging for transportation, food, and energy usage
- Carbon emission calculation using configurable emission factors
- Daily, weekly, and monthly footprint analytics
- Category-wise emissions and top emission source insights
- Goal setting and reduction progress tracking
- Rule-based and OpenAI-powered sustainability recommendations
- Green points, achievements, eco badges, and streak tracking
- Machine learning predictions for the next 30 days of carbon footprint
- React dashboard with charts, recent activities, and AI recommendations
- Dockerized production deployment with PostgreSQL, FastAPI, React, and Nginx

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | React, TypeScript, Tailwind CSS, Recharts, Vite |
| Backend | FastAPI, Python, Pydantic, SQLAlchemy |
| Database | PostgreSQL |
| Auth | JWT access tokens, JWT refresh tokens, password hashing |
| AI | OpenAI API |
| ML | scikit-learn with fallback forecasting logic |
| Deployment | Docker, Docker Compose, Nginx |
| CI/CD | GitHub Actions |

## Architecture Diagram

```mermaid
flowchart LR
    User["User"] --> Browser["React Frontend"]
    Browser --> Nginx["Nginx Static Server / Reverse Proxy"]
    Nginx -->|"/api/v1"| API["FastAPI Backend"]
    Nginx -->|"Static assets"| ReactBuild["React Production Build"]

    API --> Auth["Auth and User Services"]
    API --> Tracking["Carbon Tracking Services"]
    API --> Analytics["Analytics Services"]
    API --> Goals["Goal Services"]
    API --> Coach["AI Coach Services"]
    API --> Game["Gamification Services"]
    API --> ML["ML Prediction Services"]

    Auth --> DB[("PostgreSQL")]
    Tracking --> DB
    Analytics --> DB
    Goals --> DB
    Coach --> DB
    Game --> DB
    ML --> DB
    Coach --> OpenAI["OpenAI API"]
```

## Repository Structure

```text
Carbon Coach/
+-- backend/
¦   +-- alembic/                 # Database migrations
¦   +-- app/
¦   ¦   +-- api/                 # FastAPI route modules
¦   ¦   +-- core/                # Configuration and security
¦   ¦   +-- db/                  # SQLAlchemy session and metadata
¦   ¦   +-- models/              # SQLAlchemy ORM models
¦   ¦   +-- repositories/        # Database access layer
¦   ¦   +-- schemas/             # Pydantic request/response schemas
¦   ¦   +-- services/            # Business logic
¦   +-- Dockerfile
¦   +-- docker-entrypoint.sh
¦   +-- requirements.txt
+-- frontend/
¦   +-- src/                     # React application source
¦   +-- Dockerfile
¦   +-- nginx.conf
¦   +-- package.json
+-- docs/
¦   +-- deployment.md
+-- .github/workflows/
¦   +-- ci-cd.yml
+-- docker-compose.yml
+-- .env.example
+-- README.md
```

## Database Design

The database is normalized around users, their logged activities, derived carbon emissions, goals, recommendations, gamification records, and prediction outputs.

### Entity Relationship Overview

```mermaid
erDiagram
    USERS ||--o| USER_PROFILES : has
    USERS ||--o{ DAILY_ACTIVITIES : logs
    USERS ||--o{ CARBON_EMISSION_RECORDS : owns
    USERS ||--o{ GOALS : sets
    USERS ||--o{ AI_RECOMMENDATIONS : receives
    USERS ||--o{ WEEKLY_SUSTAINABILITY_REPORTS : receives
    USERS ||--o{ USER_BADGES : earns
    USERS ||--o{ USER_ACHIEVEMENTS : completes
    USERS ||--o{ GREEN_POINT_TRANSACTIONS : earns
    USERS ||--o{ USER_STREAKS : maintains
    USERS ||--o{ FOOTPRINT_PREDICTION_RUNS : creates
    USERS ||--o{ FOOTPRINT_PREDICTIONS : owns

    ACTIVITY_CATEGORIES ||--o{ ACTIVITY_TYPES : groups
    ACTIVITY_TYPES ||--o{ EMISSION_FACTORS : uses
    ACTIVITY_TYPES ||--o{ DAILY_ACTIVITIES : classifies
    DAILY_ACTIVITIES ||--o{ CARBON_EMISSION_RECORDS : produces

    BADGES ||--o{ USER_BADGES : awarded_as
    ACHIEVEMENTS ||--o{ USER_ACHIEVEMENTS : tracked_as
    FOOTPRINT_PREDICTION_RUNS ||--o{ FOOTPRINT_PREDICTIONS : contains
```

### Main Tables

| Table | Purpose |
| --- | --- |
| `users` | Account identity, email, password hash, active status |
| `user_profiles` | Optional demographic and sustainability preferences |
| `activity_categories` | High-level categories such as transportation, food, energy |
| `activity_types` | Supported activity types such as car, bus, vegetarian meal, electricity |
| `emission_factors` | CO2e factor values per activity type and unit |
| `daily_activities` | User-submitted activity logs |
| `carbon_emission_records` | Calculated emissions generated from activities |
| `goals` | User reduction targets and tracking periods |
| `ai_recommendations` | AI or rule-generated sustainability recommendations |
| `weekly_sustainability_reports` | Weekly AI summaries and focus areas |
| `badges` | Badge definitions |
| `user_badges` | Awarded badges per user |
| `achievements` | Achievement definitions |
| `user_achievements` | User progress toward achievements |
| `green_point_transactions` | Point ledger for gamification events |
| `user_streaks` | Logging and reduction streak counters |
| `footprint_prediction_runs` | ML model run metadata |
| `footprint_predictions` | Daily predicted footprint values |

### Key Relationships

- A user can have one profile and many activities, goals, recommendations, badges, achievements, streaks, and prediction runs.
- Activity categories contain multiple activity types.
- Activity types have emission factors that drive carbon calculations.
- Daily activities produce carbon emission records.
- Prediction runs contain multiple dated footprint predictions.

## API Documentation

The backend exposes REST APIs under `/api/v1`.

Interactive API documentation is available when the backend is running:

```text
http://localhost/docs
```

When running locally without Nginx:

```text
http://127.0.0.1:8000/docs
```

### API Groups

| Group | Base Path | Description |
| --- | --- | --- |
| Auth | `/api/v1/auth` | Signup, login, form login, token refresh |
| Users | `/api/v1/users` | Current user, profile, password updates |
| Activities | `/api/v1/activities` | Activity types, CRUD, summaries |
| Emissions | `/api/v1/emissions` | Emission factors and daily/weekly/monthly calculations |
| Analytics | `/api/v1/analytics` | Dashboard-ready metrics and trends |
| Goals | `/api/v1/goals` | Reduction goals and progress |
| AI Coach | `/api/v1/ai-coach` | AI recommendations and weekly reports |
| Gamification | `/api/v1/gamification` | Points, badges, achievements, streaks |
| ML | `/api/v1/ml` | Feature strategy, model selection, footprint predictions |

### Example Auth Flow

1. Register a user with `POST /api/v1/auth/signup`.
2. Login with `POST /api/v1/auth/login`.
3. Store the returned `access_token` and `refresh_token`.
4. Send protected requests with:

```text
Authorization: Bearer <access_token>
```

5. Refresh access tokens with `POST /api/v1/auth/refresh`.

### Example Carbon Tracking Flow

1. Fetch supported activity types from `GET /api/v1/activities/types`.
2. Create an activity with `POST /api/v1/activities`.
3. The backend calculates emissions using the matching emission factor.
4. Query analytics through `/api/v1/analytics/*` or emissions through `/api/v1/emissions/*`.
5. Generate recommendations through `/api/v1/ai-coach/*` or rule-based recommendation APIs.
6. Predict future footprint with `POST /api/v1/ml/footprint/predict`.

## Carbon Calculation Workflow

```mermaid
sequenceDiagram
    participant U as User
    participant API as FastAPI
    participant S as Carbon Tracking Service
    participant DB as PostgreSQL

    U->>API: Submit daily activity
    API->>S: Validate activity payload
    S->>DB: Read activity type and emission factor
    S->>S: Calculate CO2e = quantity * factor
    S->>DB: Store daily activity
    S->>DB: Store carbon emission record
    API-->>U: Return activity with emissions
```

Emission calculation uses this general formula:

```text
CO2e kg = activity quantity * emission factor
```

Examples:

- Car travel: `distance_km * kg_co2e_per_km`
- Electricity: `kwh * kg_co2e_per_kwh`
- Food: `meal_count * kg_co2e_per_meal`

## AI and ML Workflows

### AI Recommendation Workflow

```mermaid
flowchart TD
    A["Collect user activity history"] --> B["Aggregate emissions by category"]
    B --> C["Identify highest emission sources"]
    C --> D["Add goal and profile context"]
    D --> E["Build optimized OpenAI prompt"]
    E --> F["Generate simple personalized recommendations"]
    F --> G["Store recommendation records"]
```

### ML Prediction Workflow

The ML service predicts the user's footprint for a future horizon, commonly 30 days.

Feature engineering includes:

- Day index
- Day of week
- Weekend flag
- Previous day emissions
- Previous 7-day lag
- 7-day rolling average
- 14-day rolling average
- Category totals for transportation, food, and energy
- Daily activity count

Primary model:

```text
RandomForestRegressor
```

Fallback model:

```text
Weighted moving average with trend and weekday seasonality
```

## Setup Instructions

### Prerequisites

Install these tools:

- Docker Desktop
- Python 3.12+
- Node.js 22+
- Git

### Backend Local Setup

```powershell
cd "C:\Users\Dell\Desktop\Carbon Coach\backend"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Start PostgreSQL from the project root:

```powershell
cd "C:\Users\Dell\Desktop\Carbon Coach"
docker compose up -d db
```

Run migrations:

```powershell
cd "C:\Users\Dell\Desktop\Carbon Coach\backend"
alembic upgrade head
```

Start the backend:

```powershell
uvicorn app.main:app --reload
```

Open:

```text
http://127.0.0.1:8000/docs
```

### Frontend Local Setup

```powershell
cd "C:\Users\Dell\Desktop\Carbon Coach\frontend"
npm install
Copy-Item .env.example .env
npm run dev
```

Open:

```text
http://127.0.0.1:5173
```

### Environment Variables

Root deployment variables are defined in [.env.example](./.env.example).

Important values:

| Variable | Description |
| --- | --- |
| `POSTGRES_USER` | PostgreSQL username |
| `POSTGRES_PASSWORD` | PostgreSQL password |
| `POSTGRES_DB` | PostgreSQL database name |
| `SECRET_KEY` | JWT signing secret |
| `BACKEND_CORS_ORIGINS` | Allowed frontend origins |
| `OPENAI_API_KEY` | OpenAI API key for AI coach features |
| `OPENAI_MODEL` | Model used by AI coach |
| `VITE_API_BASE_URL` | Frontend API base URL |

Generate a secure JWT secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

## Deployment Guide

The production deployment uses Docker Compose with three services:

- `db`: PostgreSQL
- `backend`: FastAPI application
- `frontend`: Nginx serving React and proxying `/api` to backend

### Deploy Locally with Docker Compose

```powershell
cd "C:\Users\Dell\Desktop\Carbon Coach"
Copy-Item .env.example .env
```

Edit `.env` and set strong production values:

```text
POSTGRES_PASSWORD=your-secure-database-password
SECRET_KEY=your-secure-jwt-secret
OPENAI_API_KEY=your-openai-key-if-needed
```

Build and start:

```powershell
docker compose up -d --build
```

Check services:

```powershell
docker compose ps
```

Open the app:

```text
http://localhost
```

Open API docs through Nginx:

```text
http://localhost/docs
```

View logs:

```powershell
docker compose logs -f backend
```

Stop services:

```powershell
docker compose down
```

Stop services and remove database volume:

```powershell
docker compose down -v
```

More deployment notes are available in [docs/deployment.md](./docs/deployment.md).

## CI/CD Workflow

The GitHub Actions workflow lives at [.github/workflows/ci-cd.yml](./.github/workflows/ci-cd.yml).

It performs:

- Backend dependency installation
- Backend compile validation
- Alembic migration test against PostgreSQL
- Frontend production build
- Backend Docker image build
- Frontend Docker image build
- Optional Docker Hub publishing
- Optional SSH deployment

To enable Docker image publishing, configure repository variable:

```text
PUBLISH_IMAGES=true
```

And add secrets:

```text
DOCKERHUB_USERNAME
DOCKERHUB_TOKEN
```

To enable SSH deployment, configure repository variable:

```text
DEPLOY_ENABLED=true
```

And add secrets:

```text
DEPLOY_HOST
DEPLOY_USER
DEPLOY_SSH_KEY
DEPLOY_PATH
```

## Production Considerations

Before deploying publicly:

- Replace all default passwords and secrets.
- Set `BACKEND_CORS_ORIGINS` to the production domain.
- Enable HTTPS using a cloud load balancer, Caddy, Traefik, or host-level Nginx.
- Store `.env` securely and never commit it.
- Configure database backups.
- Add centralized logging and monitoring.
- Consider running migrations as a separate release step for stricter production control.

## Future Improvements

Planned improvements include:

- Full frontend pages for login, registration, profile, activity logging, goals, recommendations, and gamification
- Admin interface for managing emission factors, badges, and achievements
- More granular emissions datasets by country or region
- Background jobs for weekly reports and scheduled recommendation generation
- Notification system for goals, streaks, and weekly summaries
- Advanced ML model evaluation, model versioning, and prediction drift monitoring
- More dashboards for cohort analytics and long-term user progress
- Payment/subscription layer for premium coaching features
- Internationalization and unit localization
- Mobile app or PWA support

## License

This project is currently private/prototype software. Add a license before publishing it as an open-source GitHub repository.
