# System Architecture & Database Schema

## 1. System Architecture Diagram

```mermaid
flowchart TB
    Browser["Browser / Installed PWA (React 19 + Vite + Workbox SW)"]
    VercelCDN["Vercel Edge CDN (dist/ Static Assets & SPA Shell)"]
    VercelPy["Vercel Serverless Python 3.12 (api/index.py -> FastAPI)"]
    DSA["Manual Python DSA Package (dsa/)"]
    SupaPool["Supabase PostgreSQL (Transaction Pooler :6543)"]
    SupaStore["Supabase Storage (student-avatars bucket)"]
    Email["Email Provider (Resend / SMTP)"]

    Browser -- "Static assets + offline shell" --> VercelCDN
    Browser -- "HTTPS /api/v1/* (httpOnly JWT cookies)" --> VercelPy
    VercelPy -- "Sorts, Searches, Undo Stack, FIFO Queue, BST Range, DAG, MaxHeap" --> DSA
    VercelPy -- "SQLAlchemy Async (NullPool, no prepared stmt cache)" --> SupaPool
    VercelPy -- "REST Upload / Signed or Public URL" --> SupaStore
    VercelPy -- "Password reset token link (30m expiry)" --> Email
```

### Serverless Compatibility Design
1. **Database Pooling**: `backend/app/database.py` uses SQLAlchemy `NullPool` with `statement_cache_size=0` and `prepared_statement_cache_size=0` so asyncpg works reliably behind Supabase's `pgbouncer` transaction pooler without connection exhaustion across serverless invocations.
2. **Stateless Persistence**: Rate limiting (`auth_rate_limits`), undo history (`undo_actions`), and CSV import batch logs (`import_jobs`) are persisted in PostgreSQL rather than in-memory globals.
3. **Asset Storage**: Profile images are validated by magic bytes (JPEG/PNG/WebP) and uploaded to Supabase Storage via `httpx`.

---

## 2. Entity-Relationship (ER) Diagram

```mermaid
erDiagram
    roles ||--o{ users : "assigned to"
    users ||--o{ user_departments : "scoped to"
    departments ||--o{ user_departments : "includes"
    departments ||--o{ students : "enrolls"
    departments ||--o{ courses : "offers"

    students ||--o{ enrollments : "registers"
    courses ||--o{ enrollments : "enrolled in"
    enrollments ||--o| marks : "graded by"

    courses ||--o{ course_prerequisites : "requires"
    courses ||--o{ course_prerequisites : "is prerequisite for"

    users ||--o{ audit_logs : "performs"
    users ||--o{ password_reset_tokens : "requests"
    users ||--o{ undo_actions : "records"
    users ||--o{ import_jobs : "uploads"

    roles {
        int id PK
        string name UK
        string description
    }
    users {
        uuid id PK
        string email UK
        string full_name
        string password_hash
        int role_id FK
        bool is_active
        int failed_login_attempts
        datetime locked_until
        datetime last_login_at
    }
    departments {
        uuid id PK
        string code UK
        string name UK
    }
    students {
        uuid id PK
        string student_code UK
        string registration_number UK
        string full_name
        string email UK
        uuid department_id FK
        int semester
        string section
        numeric cgpa
        string status
        bool is_deleted
        datetime deleted_at
    }
    courses {
        uuid id PK
        string course_code UK
        string title
        int credit_hours
        uuid department_id FK
        int semester
    }
    course_prerequisites {
        uuid course_id PK,FK
        uuid prerequisite_course_id PK,FK
    }
    enrollments {
        uuid id PK
        uuid student_id FK
        uuid course_id FK
        string semester_label
        string status
    }
    marks {
        uuid id PK
        uuid enrollment_id PK,UK,FK
        numeric quiz_score
        numeric assignment_score
        numeric midterm_score
        numeric final_score
        numeric total_score
        string letter_grade
        numeric grade_points
    }
    audit_logs {
        uuid id PK
        uuid actor_user_id FK
        string action
        string entity
        string entity_id
        jsonb metadata
        string ip_address
        datetime created_at
    }
```

## 3. Core Architectural Assumptions
- **Teacher Scoping**: Teachers can only read students, enrollments, and marks belonging to departments assigned via `user_departments`.
- **Soft Delete & Undo**: Deleting a student sets `is_deleted = true` and `deleted_at` while pushing a snapshot onto an `ArrayStack` persisted in `undo_actions`.
- **Single-Admin Provisioning**: No public self-signup exists; Super Admins provision Admin, Teacher, and Viewer accounts.
