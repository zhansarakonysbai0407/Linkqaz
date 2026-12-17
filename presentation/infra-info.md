# LinkQaz — Infrastructure Information

## Containerization
The project uses Docker and Docker Compose.

Three services are configured:
- Frontend: React application served by Nginx.
- Backend: FastAPI application served by Uvicorn.
- Database: PostgreSQL 16.

## Networking
- Frontend is available locally at http://localhost:8081.
- Backend is mapped to localhost port 8002.
- PostgreSQL is accessible internally through the Docker network.
- Nginx proxies API requests to the backend.

## Health Checks
- PostgreSQL uses `pg_isready`.
- Backend uses the `/health` endpoint.
- Frontend depends on a healthy backend.

## CI
A GitHub Actions workflow exists for backend dependency installation and automated tests.

Workflow:
`.github/workflows/backend-ci.yml`

## Local Verification
- Docker images built successfully.
- All three containers started.
- PostgreSQL health check passed.
- Backend health check passed.
- Frontend opened successfully.
- API proxy returned the expected response.

## Security and Deployment Limitations
- The current setup is for local development and testing.
- Production deployment has not been verified.
- A production domain and HTTPS are not configured.
- Kubernetes, autoscaling, and production monitoring are not confirmed.
- Production secrets management, backup and disaster recovery procedures require further implementation.

## Startup
Run:
`docker compose up --build -d`

Check:
`docker compose ps`

Stop:
`docker compose down`
