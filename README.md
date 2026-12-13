# Student Record Management System (SRMS)

A full-stack **Student Record Management System (SRMS)** built as a BSCS Data Structures & Algorithms (DSA) capstone project. It pairs a **React 19 + TypeScript + Tailwind CSS PWA** frontend with a **Python 3.12 + FastAPI + SQLAlchemy 2.x** serverless backend on **Vercel**, backed by **Supabase PostgreSQL** and **Supabase Storage**, with a manually implemented Python `dsa/` package powering real application workflows and an interactive **DSA Laboratory**.

---

## Key Features

- **Manual Python DSA Package (`dsa/`)**: Zero built-in `sort()`, `sorted()`, `bisect`, `heapq`, `collections.deque`, or `dict` shortcuts inside the educational implementations—actively integrated into student sorting, ID lookup, CGPA range filtering, undo stacks, FIFO CSV import batches, top-performer leaderboards, and course prerequisite cycle validation.
- **Role-Based Access Control (RBAC)**: 4 roles (`super_admin`, `admin`, `teacher`, `viewer`) enforced server-side via FastAPI dependencies, with department-scoped access for Teachers.
- **Security & Auditing**: Argon2id password hashing, JWT access + refresh tokens in `httpOnly` cookies, database-backed login rate limiting, 5-attempt account lockout, single-use SHA-256 password reset tokens, and immutable `audit_logs`.
- **Academic Management**:
  - Student Directory (server-side pagination, debounced search, soft delete/restore, Stack Undo, CSV import/export, profile photo upload to Supabase Storage, `fpdf2` PDF transcript/profile export).
  - Course Catalog & Prerequisite DAG (`AdjacencyListGraph` cycle detection + topological semester order).
  - Enrollments & Marks (prerequisite completion enforcement, automated GPA/grade calculation, CGPA recomputation).
- **Interactive DSA Laboratory (`/dsa-lab`)**: Step-by-step playback visualizer for sorting and searching, multi-size empirical benchmarks (`N=10, 25, 50, 100`), and live data-structure inspectors (Linked Lists, Stack, Circular Queue, Hash Table, BST/AVL, Prerequisite DAG).
- **Installable PWA**: Service worker (`vite-plugin-pwa`), offline shell fallback, online/offline indicator, update-available reload prompt, lazy-loaded routes & charts.

---

## Architecture & Tech Stack

- **Frontend**: React 19, TypeScript, Vite 8, Tailwind CSS v4, React Router 7, Recharts, Lucide React, `vite-plugin-pwa`
- **Backend**: Python 3.12, FastAPI, Pydantic v2, SQLAlchemy 2.x (`NullPool` + `statement_cache_size=0` for pgbouncer), Alembic, `fpdf2`, `httpx`, `argon2-cffi`, `PyJWT`
- **Database & Storage**: Supabase PostgreSQL (Transaction Pooler port `6543` for runtime, Direct port `5432` for migrations) & Supabase Storage
- **Deployment**: Vercel (`vercel.json` routing `/api/*` to `api/index.py` and SPA routes to `dist/index.html`)
- **Testing**: `pytest` + `pytest-asyncio` (DSA & Backend RBAC/CRUD), `Vitest` + React Testing Library (Frontend)

---

## Project Structure

```text
├── api/
│   └── index.py                  # Vercel Python ASGI entrypoint
├── backend/
│   ├── alembic/                  # Alembic migrations (0001_initial_schema.py)
│   ├── app/
│   │   ├── core/                 # Argon2/JWT security, RBAC permissions, grading, rate limit
│   │   ├── models/               # SQLAlchemy 2.x ORM models (14 tables)
│   │   ├── routers/              # FastAPI REST endpoints (/api/v1/*)
│   │   ├── schemas/              # Pydantic v2 request/response contracts
│   │   └── services/             # Business logic + DSA integration
│   ├── scripts/seed.py           # Idempotent database seed script
│   └── tests/                    # Backend pytest suite (auth, RBAC, CRUD, dashboard)
├── dsa/                          # Manual Python DSA implementations + pytest suite
├── docs/                         # Architecture, ER diagram, DSA guide, Viva Q&A, API & User guides
├── public/                       # PWA icons & SVG favicon
├── src/                          # React + TypeScript PWA frontend
├── alembic.ini
├── pyproject.toml                # Dev/test dependencies & pytest configuration
├── requirements.txt              # Lean Vercel Python runtime dependencies
└── vercel.json                   # Vercel build, Python runtime, and rewrites
```

---

## Local Development Setup

### 1. Prerequisites
- Node.js 20+ and npm
- Python 3.12+
- A Supabase project (PostgreSQL + Storage bucket)

### 2. Environment Variables
Copy `.env.example` to `.env` and fill in your credentials:
```bash
cp .env.example .env
```
Key variables:
- `DATABASE_URL`: Supabase Transaction Pooler URL (`postgresql+asyncpg://postgres.<ref>:<pass>@aws-0-<region>.pooler.supabase.com:6543/postgres`)
- `DIRECT_URL`: Supabase Direct connection URL (`postgresql://postgres:<pass>@db.<ref>.supabase.co:5432/postgres`)
- `JWT_SECRET_KEY` & `JWT_REFRESH_SECRET_KEY`: Random 48+ char secrets (`python3 -c "import secrets; print(secrets.token_urlsafe(48))"`)
- `SUPER_ADMIN_EMAIL` & `SUPER_ADMIN_PASSWORD`: Credentials for the initial Super Admin created by `seed.py`
- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_STORAGE_BUCKET`: For student profile image uploads
- `EMAIL_PROVIDER` (`resend` or `smtp` or `console`), `RESEND_API_KEY`, `EMAIL_FROM`

### 3. Install Dependencies
```bash
# Frontend
npm install

# Backend & Test tooling (recommended in a Python 3.12 virtualenv)
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e ".[dev]"
```

### 4. Run Database Migrations & Seed
```bash
alembic upgrade head
python -m backend.scripts.seed
```

### 5. Start Development Servers
Terminal 1 (FastAPI backend on port 8000):
```bash
uvicorn backend.app.main:app --reload --port 8000
```
Terminal 2 (Vite frontend on port 3000 with `/api` proxy):
```bash
npm run dev
```

---

## Running Tests

```bash
# 1. Python DSA unit tests & Backend API/RBAC tests
pytest

# 2. Frontend TypeScript type-check & Vitest component tests
npm run lint
npm test

# 3. Production Vite + PWA bundle
npm run build
```

> **Note on Environment Verification**: In restricted build environments without `pip`, `pytest`, or live Supabase credentials, the pure-Python `dsa/` suite, Python syntax compilation (`python3 -m compileall`), TypeScript check, Vitest frontend suite, and Vite production PWA bundle are verified locally; live database migrations, Supabase Storage uploads, and FastAPI integration tests require your Supabase/Python 3.12 environment.

---

## Deploying to Vercel

1. **Create Supabase Bucket**: In Supabase Dashboard -> Storage, create a bucket matching `SUPABASE_STORAGE_BUCKET` (e.g., `student-avatars`).
2. **Run Migrations & Seed Once** from your local machine pointing `DIRECT_URL` / `DATABASE_URL` at your Supabase project:
   ```bash
   alembic upgrade head
   python -m backend.scripts.seed
   ```
3. **Import Repository into Vercel**:
   - Framework Preset: **Vite** (configured via `vercel.json`)
   - Build Command: `npm run build`
   - Output Directory: `dist`
4. **Configure Vercel Environment Variables** (Production & Preview):
   - Set all variables from `.env.example`, ensuring:
     - `APP_ENV="production"`
     - `COOKIE_SECURE="true"`
     - `FRONTEND_URL="https://<your-app>.vercel.app"`
     - `CORS_ORIGINS="https://<your-app>.vercel.app"`
     - `DATABASE_URL` uses the **Transaction Pooler** (`:6543`)
5. **Deploy** via Vercel Dashboard or `vercel --prod`.

### Post-Deployment Verification Checklist
- [ ] `GET https://<your-app>.vercel.app/api/v1/health` returns `{"status":"ok","database":"connected"}`.
- [ ] Log in with your `SUPER_ADMIN_EMAIL` / `SUPER_ADMIN_PASSWORD` and confirm `httpOnly` auth cookies are set over HTTPS.
- [ ] Test student creation, profile photo upload (JPEG/PNG/WebP <= 2 MB), and PDF transcript download.
- [ ] Verify PWA installability and run Chrome DevTools **Lighthouse** audit (Performance, Accessibility, Best Practices >= 90, PWA installable).

---

## Documentation Index

- [System Architecture & ER Diagram](docs/architecture.md)
- [DSA Big-O Complexity & Feature Mapping Guide](docs/dsa-guide.md)
- [BSCS Viva Questions & Answers (20 Q&A)](docs/viva-qa.md)
- [REST API Reference](docs/api-guide.md)
- [Role-Based User Guides](docs/user-guide.md)
