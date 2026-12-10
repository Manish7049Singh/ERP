# College ERP

College ERP is a FastAPI and Next.js application for administrators, faculty, students, and accountants. It covers academic records, enrollment, timetables, attendance, marks, results, and fees.

## Repository layout

| Path | Contents |
| --- | --- |
| `backend/app/` | FastAPI routes, SQLAlchemy models, database sessions, and request schemas |
| `backend/scripts/database/` | Local database setup, demo user creation, and database inspection |
| `backend/scripts/smoke/` | Manual login, authentication, and registration checks |
| `backend/tests/` | Automated API tests |
| `frontend/app/` | Next.js routes and role-specific dashboards |
| `frontend/components/` | Shared UI and layouts |
| `frontend/lib/api/` | API clients and module-specific services |
| `devops/` | Local startup helper and SonarQube tooling |
| `docs/` | AWS deployment and SonarQube guides |
| `legacy/frontend-vite/` | Archived Vite frontend |
| `docker-compose.yml` | PostgreSQL, FastAPI, and Next.js services |

## Run with Docker

From the repository root, start the services with Docker Compose.

```sh
docker compose up --build -d
docker compose ps
```

Open the frontend at <http://localhost:3000> or FastAPI's interactive docs at <http://localhost:8000/docs>. The API health endpoint is <http://localhost:8000/health>.

To add demo accounts to your local Docker database, run:

```sh
docker compose exec backend python -m scripts.database.create_test_users
```

## Run locally on Windows

Use Python 3.11 and Node.js 20.19 or newer. From the repository root, start the backend in PowerShell.

```powershell
Set-Location backend
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

In another terminal, start the frontend from the repository root.

```powershell
Set-Location frontend
if (-not (Test-Path .env.local)) { Copy-Item .env.example .env.local }
npm ci
npm run dev
```

The frontend uses `NEXT_PUBLIC_API_URL` and calls endpoints under `/api/v1`. To use a different frontend origin, update `BACKEND_CORS_ORIGINS` in `backend/.env`.

## ERP workflows

Use an administrator account to provision staff and student sign-ins in **User accounts**. Create the corresponding student or faculty profile with the same email. Then add departments, courses, and subjects, and enroll students in courses. Faculty can load the enrolled class roster to mark attendance or enter marks. Administrators can generate results and publish them to the student workspace.

Create fee records before recording payments. The accountant workspace shows billed and outstanding amounts and can print receipts for payments recorded in the ERP. Administrators can publish announcements for specific roles or the whole campus.

For a fresh installation, create the initial administrator from the backend directory. The command prompts for a password.

```sh
python -m scripts.database.create_admin --name "Campus Administrator" --email admin@your-college.edu
```

## Database and tests

The local backend example uses SQLite at `backend/college_erp.db`. Docker Compose uses PostgreSQL and stores its data in the `postgres_data` volume. On startup the backend creates missing tables and upgrades older results tables with the publication fields. Existing results without a publication flag remain drafts until an administrator publishes them.

Run these commands from `backend/` using its virtual environment and a local development database.

```sh
python -m scripts.database.setup_dev
python -m scripts.database.check_db
```

`setup_dev` creates missing tables and seeds demo accounts for local testing. It prints the demo logins after setup. The manual smoke scripts run against the local backend on port 8000.

Run the backend tests with an in-memory SQLite database in PowerShell.

```powershell
$env:DATABASE_URL = 'sqlite+pysqlite:///:memory:'
.\venv\Scripts\python.exe -m pytest
Remove-Item Env:DATABASE_URL
```

## Deployment and code quality

- [AWS EC2 deployment](docs/AWS_DEPLOYMENT_GUIDE.md)
- [SonarQube](docs/SONARQUBE_GUIDE.md)
- For a Vercel frontend deployment, set the project's root to `frontend/` and set `NEXT_PUBLIC_API_URL` to your deployed backend URL at build time. Add the deployed frontend origin to the backend's `BACKEND_CORS_ORIGINS`.

## License

MIT
