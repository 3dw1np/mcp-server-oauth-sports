# Bootstrap FastAPI Project Prompt with Local DB

Generate a modern, production-ready FastAPI backend project for an OAuth2 integration (such as Strava account linking) with the following requirements:

## Requirements

- Python 3.10+
- Use a local SQLite database (`database.db`) for data storage
- Project structure:
    - `app/` for all source code
    - `app/main.py` as the FastAPI entrypoint
    - `app/api/` for API routes (split by feature, using FastAPI APIRouter)
    - `app/schemas/` for Pydantic models (request and response validation)
    - `app/services/` for core business logic (e.g., OAuth workflow, DB access)
    - `app/core/` for configuration and reusable dependencies
- Use SQLAlchemy or SQLModel for ORM and database interaction with SQLite
- Setup SQLite database connection with proper session management and tables creation on startup
- Sample endpoints for user authentication, account linking (OAuth2 code flow), and fetching protected resources via async functions
- Auto-generated Swagger documentation using FastAPI defaults
- Type hints everywhere, Pydantic models for all payloads and responses
- Use `httpx` or similar for async HTTP requests
- Dependency injection setup for token/session/shared logic and database session
- Environment configuration via `.env` (use `python-dotenv`)
- `requirements.txt` with FastAPI, httpx, python-dotenv, SQLAlchemy/SQLModel, and OAuth2 libraries
- Example `.env` template
- Clear `README.md` explaining:
    - Setup instructions
    - Run/test commands
    - Code structure overview
    - How the SQLite local file is created and used

## Notes

- Code must be modular, with best practices for API project structure (not monolithic)
- Apply async I/O throughout where supported
- Use `sqlite:///./database.db` connection string with `check_same_thread=False`
- Tables must be created automatically on application startup
- Follow FastAPI community recommendations for file layout and organization

