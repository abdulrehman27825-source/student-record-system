# REST API Reference (`/api/v1`)

All endpoints return JSON (`application/json`) unless streaming CSV/PDF downloads. Protected endpoints require valid `srms_access_token` (`httpOnly` cookie or `Authorization: Bearer <token>`).

## 1. Health & Auth
| Method | Path | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/health` | Public | Verifies API and PostgreSQL connectivity |
| `POST` | `/api/v1/auth/login` | Public | Authenticates email/password; sets `httpOnly` access & refresh cookies; enforces rate limit & 5-attempt lockout |
| `POST` | `/api/v1/auth/refresh` | Cookie | Rotates access token using refresh cookie |
| `POST` | `/api/v1/auth/logout` | Cookie | Clears auth cookies and writes audit log |
| `GET` | `/api/v1/auth/me` | Required | Returns current user profile, role, permissions, and assigned departments |
| `POST` | `/api/v1/auth/forgot-password` | Public | Generates 30-min SHA-256 hashed reset token and sends email |
| `POST` | `/api/v1/auth/reset-password` | Public | Verifies reset token, updates password hash, resets lockout counter |

## 2. Users, Roles, Departments & Audit (`super_admin` / `admin`)
| Method | Path | Permission | Description |
|---|---|---|---|
| `GET` | `/api/v1/users` | `users:manage` | Lists staff users with roles and departments |
| `POST` | `/api/v1/users` | `users:manage` | Provisions Admin, Teacher, or Viewer account |
| `PATCH` | `/api/v1/users/{id}` | `users:manage` | Updates role, active status, or department assignments |
| `GET` | `/api/v1/departments` | Authenticated | Lists academic departments |
| `POST` | `/api/v1/departments` | `departments:manage` | Creates a new academic department |
| `GET` | `/api/v1/audit-logs` | `audit:read` | Paginated security and mutation audit trail |

## 3. Students (`/api/v1/students`)
| Method | Path | Permission | Description |
|---|---|---|---|
| `GET` | `/api/v1/students` | `students:read` | Paginated list (`page_size=20`), supports `search`, `department_id`, `semester`, `status`, `min_cgpa`/`max_cgpa` (BST), and `dsa_sort` (`bubble`/`selection`/`insertion`/`merge`/`quick`/`heap`) |
| `GET` | `/api/v1/students/lookup` | `students:read` | Exact lookup via `hash`, `binary_iterative`, `binary_recursive`, or `linear` |
| `POST` | `/api/v1/students` | `students:create` | Creates student record and records Undo snapshot |
| `GET` | `/api/v1/students/{id}` | `students:read` | Fetches student profile (department-scoped for Teachers) |
| `PUT` | `/api/v1/students/{id}` | `students:update` | Updates student profile and records Undo snapshot |
| `DELETE` | `/api/v1/students/{id}` | `students:delete` | Soft deletes student and records Undo snapshot |
| `POST` | `/api/v1/students/{id}/restore` | `students:restore` | Restores soft-deleted student |
| `POST` | `/api/v1/students/undo` | `students:restore` | Pops last mutation from `ArrayStack` (`undo_actions`) and reverts it |
| `POST` | `/api/v1/students/{id}/avatar` | `students:update` | Uploads validated JPEG/PNG/WebP (<= 2 MB) to Supabase Storage |
| `GET` | `/api/v1/students/{id}/pdf` | `students:read` | Generates downloadable PDF profile & transcript via `fpdf2` |
| `POST` | `/api/v1/students/import` | `students:import` | Imports CSV rows through `LinkedQueue` FIFO pipeline |
| `GET` | `/api/v1/students/export` | `students:export` | Exports filtered students as CSV |

## 4. Courses, Enrollments, Marks & Dashboard
| Method | Path | Permission | Description |
|---|---|---|---|
| `GET` | `/api/v1/courses` | `courses:read` | Lists courses with prerequisites & topological semester order |
| `POST` | `/api/v1/courses` | `courses:create` | Creates course |
| `POST` | `/api/v1/courses/{id}/prerequisites` | `courses:update` | Adds prerequisite edge after `AdjacencyListGraph.has_cycle()` check |
| `GET` | `/api/v1/enrollments` | `enrollments:read` | Lists enrollments & marks (Teacher department-scoped) |
| `POST` | `/api/v1/enrollments` | `enrollments:create` | Enrolls student after verifying prerequisite completion & duplicate check |
| `PUT` | `/api/v1/enrollments/{id}/marks` | `marks:upsert` | Records scores, computes grade/GPA, and updates student CGPA |
| `GET` | `/api/v1/dashboard` | `dashboard:view` | KPIs, chart aggregates, recent activity, and `MaxHeap` top 5 performers |

## 5. DSA Lab (`/api/v1/dsa-lab`)
| Method | Path | Permission | Description |
|---|---|---|---|
| `POST` | `/api/v1/dsa-lab/sort` | `dsa_lab:access` | Executes chosen sorting algorithm and returns step trace & metrics |
| `POST` | `/api/v1/dsa-lab/search` | `dsa_lab:access` | Executes chosen search algorithm and returns step trace & metrics |
| `GET` | `/api/v1/dsa-lab/benchmark` | `dsa_lab:access` | Benchmarks all 6 sorts at `N=10, 25, 50, 100` |
| `POST` | `/api/v1/dsa-lab/structure` | `dsa_lab:access` | Returns snapshot visualization for Linked Lists, Stack, Queue, Hash Table, BST/AVL, or Graph |
