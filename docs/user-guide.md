# SRMS Role-Based User Guide

## 1. Role-Permission Matrix

| Module / Action | Super Admin | Admin | Teacher | Read-only Viewer |
|---|---|---|---|---|
| Dashboard & Analytics | Full | Full | Dept-Scoped | Full (Read-Only) |
| Student Directory (Read / PDF / Export) | Full | Full | Dept-Scoped | Full (Read-Only) |
| Student Create / Edit / Avatar Upload | Full | Full | Dept-Scoped | Denied |
| Student Soft Delete / Restore / Stack Undo | Full | Full | Denied | Denied |
| CSV Batch Import | Full | Full | Denied | Denied |
| Courses & Prerequisite DAG Management | Full | Full | Read-Only | Read-Only |
| Enrollments & Marks Grading | Full | Full | Dept-Scoped | Read-Only |
| Interactive DSA Laboratory | Full | Full | Full | Full (Read-Only) |
| Staff User Provisioning & Audit Logs | Full | Audit Read | Denied | Denied |

---

## 2. Guides by Role

### Super Admin
1. **Provisioning Staff**: Navigate to **Users & Audit** (`/admin/users`) to create Admin, Teacher, or Viewer accounts and assign one or more departments to Teachers.
2. **Audit Review**: Monitor login attempts, lockouts, password resets, student mutations, and grade updates in the audit log table.
3. **Recovery & Undo**: Toggle **Show Soft-Deleted** on `/students` to restore archived students or click **Stack Undo** to revert the latest mutation.

### Admin
1. **Admissions & Bulk Onboarding**: Use **Add Student** for single entries or **Import CSV** (`/students`) to process batch files through the FIFO `LinkedQueue` importer.
2. **Curriculum Graph**: Manage courses and link prerequisites on `/courses`. The system automatically prevents circular prerequisite chains.

### Teacher
1. **Department-Scoped View**: Your student directory, enrollments, and marks views automatically scope to your assigned department(s).
2. **Grading**: Open **Enrollments & Marks** (`/enrollments`) to record quiz, assignment, midterm, and final scores. Letter grades and student CGPA recalculate immediately upon saving.

### Read-only Viewer
1. **Analytics & Reporting**: Explore university KPIs and charts on `/dashboard`, inspect student transcripts/PDFs on `/students/:id`, and experiment with sorting, searching, and data structure visualizations inside `/dsa-lab`.
