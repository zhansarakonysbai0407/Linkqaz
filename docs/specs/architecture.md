# LinkQaz — System Architecture

## 1. Project Overview

LinkQaz is a link-in-bio platform designed for content creators, freelancers, and small businesses in Kazakhstan.

The application allows creators to register, manage their personal profiles, add links, and publish a public profile page.

The current architecture uses a React frontend, a FastAPI backend, and SQLAlchemy for database access.

## 2. Technology Stack

| Component | Technology | Purpose |
|---|---|---|
| Frontend | React 18 | User interface |
| Frontend tooling | Vite 5 | Development server and build |
| Backend | Python, FastAPI | REST API |
| ORM | SQLAlchemy 2 | Database access |
| Default database | SQLite | Local development |
| Containerized database | PostgreSQL 16 | Database service in Docker Compose |
| Authentication | JWT | User authentication |
| Password security | Argon2 | Password hashing |
| Backend testing | pytest, httpx | API testing |

## 3. High-Level Architecture

The system consists of three main layers:

1. **Frontend:** React application used by creators.
2. **Backend:** FastAPI application responsible for authentication, profile management, and link operations.
3. **Database:** SQL database accessed through SQLAlchemy.

### Request Flow

1. A user interacts with the React frontend.
2. The frontend sends an HTTP request to the FastAPI backend.
3. FastAPI validates the request and checks authentication when required.
4. SQLAlchemy communicates with the configured database.
5. The backend returns a JSON response.
6. The frontend displays the result.

## 4. Frontend Architecture

The frontend is located in the `frontend/` directory.

Main technologies:
- React 18
- React DOM
- Vite 5

Available npm scripts:
- `npm run dev` — starts the development server.
- `npm run build` — creates a production build.
- `npm run preview` — previews the production build.

The frontend communicates with the backend through HTTP requests.

## 5. Backend Architecture

The backend is located in the `backend/` directory.

Main application files:
- `backend/app/main.py` — FastAPI application, routes, validation, and authentication.
- `backend/app/database.py` — database engine, SQLAlchemy models, and database sessions.
- `backend/tests/test_api.py` — API tests.

The backend provides:
- Creator registration and login.
- JWT-based authentication.
- Public creator profile retrieval.
- Profile publishing.
- Link creation, updating, and deletion.
- Health-check endpoint.

## 6. Database Design

The current database layer contains two main entities.

### Creators

| Field | Description |
|---|---|
| id | Primary key |
| username | Unique creator username |
| email | Creator email |
| password_hash | Hashed password |
| display_name | Public display name |
| bio | Profile description |
| is_published | Publication status |

### Creator Links

| Field | Description |
|---|---|
| id | Primary key |
| creator_id | Reference to creator |
| title | Link title |
| url | Destination URL |
| position | Display order |
| is_active | Link availability status |

Relationship: One creator can have multiple links. The relationship uses a foreign key and SQLAlchemy relationship mapping.

## 7. API Design

The backend exposes REST endpoints under `/api/v1`.

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Health check |
| POST | `/api/v1/auth/register` | Register a creator |
| POST | `/api/v1/auth/login` | Authenticate a creator |
| GET | `/api/v1/auth/me` | Get the authenticated creator |
| GET | `/api/v1/creators/{username}` | Get a published public profile |
| PATCH | `/api/v1/creators/{username}/publish` | Publish a creator profile |
| POST | `/api/v1/creators/{username}/links` | Add a link |
| PATCH | `/api/v1/links/{link_id}` | Update a link |
| DELETE | `/api/v1/links/{link_id}` | Delete a link |

FastAPI also provides an OpenAPI schema and interactive API documentation.

## 8. Authentication and Security

The current implementation includes:
- JWT access tokens.
- Password hashing using Argon2.
- Protected endpoints using bearer authentication.
- Ownership checks to prevent creators from modifying another creator's links.
- Validation of email addresses, usernames, and HTTP/HTTPS URLs.
- CORS configuration.
- A production check requiring a configured JWT secret.

Production deployment must use strong secrets stored outside the source code. Development credentials must not be reused in production.

## 9. Database Configuration

The application reads its database connection from the `DATABASE_URL` environment variable.

The default configuration uses SQLite:

`sqlite:///./linkqaz.db`

The Docker Compose configuration defines a PostgreSQL 16 service with a persistent volume and a health check.

The backend uses PostgreSQL only when `DATABASE_URL` is configured with a PostgreSQL connection string. The database service configuration alone does not automatically switch the backend from SQLite to PostgreSQL.

## 10. Docker Configuration

The root `docker-compose.yml` currently defines:
- PostgreSQL 16 Alpine container.
- Database name and development credentials.
- Port mapping `5432:5432`.
- Persistent PostgreSQL data volume.
- PostgreSQL readiness health check.

The current Compose file does not yet define frontend or backend application containers.

## 11. Testing

The repository contains `backend/tests/test_api.py`.

The backend dependencies include pytest and httpx for API testing.

Test coverage and test execution results must be verified separately before claiming that all API scenarios pass.

## 12. Current Limitations and Future Improvements

The following improvements are planned or require further implementation and verification:

- Connect the backend to PostgreSQL in the Docker environment.
- Add Dockerfiles for frontend and backend.
- Extend Docker Compose to run the complete application.
- Add automated CI checks and deployment workflow.
- Add link click analytics.
- Evaluate AI-powered bio generation.
- Add additional monitoring, logging, and performance testing.
- Publish versioned OpenAPI documentation.

These items are not presented as completed features unless they are implemented and verified.

## 13. Conclusion

LinkQaz currently has a React frontend, a FastAPI REST backend, SQLAlchemy database models, JWT authentication, and a PostgreSQL service configuration.

The architecture provides a foundation for a creator profile platform. Further work is required to complete containerized application deployment, database integration, analytics, AI features, and production infrastructure.