# Deployment Guide

This project runs as three Docker services:

- `db`: PostgreSQL 16
- `backend`: FastAPI + SQLAlchemy + Alembic
- `frontend`: React production build served by Nginx, with `/api` proxied to FastAPI

## Local Docker Deployment

1. Copy the deployment environment template:

   ```powershell
   Copy-Item .env.example .env
   ```

2. Edit `.env` and replace these values:

   ```text
   POSTGRES_PASSWORD=change-this-postgres-password
   SECRET_KEY=change-this-secret-key-before-production
   OPENAI_API_KEY=your-openai-api-key-if-you-want-ai-features
   ```

   Generate a strong secret key:

   ```powershell
   python -c "import secrets; print(secrets.token_urlsafe(48))"
   ```

3. Build and start the stack:

   ```powershell
   docker compose up -d --build
   ```

4. Check containers:

   ```powershell
   docker compose ps
   ```

5. Open the app:

   ```text
   http://localhost
   ```

6. Open API docs through Nginx:

   ```text
   http://localhost/docs
   ```

## Useful Commands

View logs:

```powershell
docker compose logs -f backend
```

Run migrations manually:

```powershell
docker compose exec backend alembic upgrade head
```

Stop the stack:

```powershell
docker compose down
```

Stop and delete the database volume:

```powershell
docker compose down -v
```

## Production Notes

- Use a strong `SECRET_KEY` and database password.
- Set `BACKEND_CORS_ORIGINS` to your real frontend domain.
- Keep `RUN_MIGRATIONS=true` for simple deployments, or set it to `false` and run migrations in a controlled release step.
- Put TLS/HTTPS in front of this stack using a cloud load balancer, Caddy, Traefik, or a host-level Nginx reverse proxy.
- Do not commit `.env` files.

## CI/CD

The GitHub Actions workflow is in `.github/workflows/ci-cd.yml`.

It performs:

- Backend dependency install, compile check, and Alembic migration against a PostgreSQL service
- Frontend `npm ci` and production build
- Docker image builds for backend and frontend
- Optional Docker Hub publish when `DOCKERHUB_USERNAME` and `DOCKERHUB_TOKEN` are configured
- Optional SSH deployment when deploy secrets are configured

Required publish secrets:

```text
DOCKERHUB_USERNAME
DOCKERHUB_TOKEN
```

Required deploy secrets:

```text
DEPLOY_HOST
DEPLOY_USER
DEPLOY_SSH_KEY
DEPLOY_PATH
```
