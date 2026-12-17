# LinkQaz — Development Information

## Technology Stack

### Frontend
- React 18
- Vite 5
- JavaScript
- Nginx for serving the production build and proxying API requests

### Backend
- Python 3.12
- FastAPI
- SQLAlchemy
- Pydantic Settings
- JWT authentication
- Argon2 password hashing

### Database
- PostgreSQL 16
- SQLite is available as the backend default for local development

## API
The backend provides endpoints for:
- Health checks
- User registration and login
- Current user authentication
- Public creator profiles
- Publishing creator profiles
- Creating, updating, and deleting links

## Testing
Backend automated tests:
- 5 tests passed
- 0 tests failed
- 1 deprecation warning

Manual local checks:
- Registration — PASS
- Login — PASS
- Link creation — PASS
- Profile publishing — PASS
- Public profile page — PASS
- Analytics — NOT AVAILABLE
- Lead capture — NOT AVAILABLE

See `docs/qa/test-report.md`.

## Architecture
See `docs/specs/architecture.md`.

## Development Instructions
Backend tests:
1. Navigate to `backend`.
2. Activate the Python virtual environment.
3. Install dependencies using `pip install -r requirements.txt`.
4. Run `python -m pytest tests/ -v`.

Docker startup:
`docker compose up --build -d`

## Known Limitations
Advanced AI features, analytics, lead capture, and external API integrations are not confirmed as implemented.
