from fpdf import FPDF

from backend.app.models.enrollment import Enrollment
from backend.app.models.student import Student


def _safe_ascii(text: object) -> str:
    return str(text or "-").encode("latin-1", errors="replace").decode("latin-1")


def generate_student_profile_pdf(student: Student, enrollments: list[Enrollment]) -> bytes:
    """Render a clean academic profile & transcript PDF for a student."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # Header band
    pdf.set_fill_color(15, 37, 71)  # Navy Blue
    pdf.rect(0, 0, 210, 28, style="F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_xy(12, 8)
    pdf.cell(0, 8, "STUDENT RECORD MANAGEMENT SYSTEM (SRMS)", ln=True)
    pdf.set_font("Helvetica", "", 10)
    pdf.set_x(12)
    pdf.cell(0, 6, "Official Academic Profile & Grade Transcript", ln=True)

    pdf.ln(10)
    pdf.set_text_color(30, 41, 59)

    # Profile section
    pdf.set_font("Helvetica", "B", 13)
    pdf.cell(0, 8, _safe_ascii(student.full_name), ln=True)
    pdf.set_font("Helvetica", "", 10)

    profile_rows = [
        ("Student ID", student.student_code),
        ("Registration No", student.registration_number),
        ("Father Name", student.father_name),
        ("Email", student.email),
        ("Phone", student.phone),
        ("Department", f"{student.department.code} - {student.department.name}"),
        ("Semester / Section", f"Semester {student.semester} / Section {student.section}"),
        ("Status", student.status),
        ("Enrollment Date", str(student.enrollment_date)),
        ("Date of Birth", str(student.date_of_birth)),
        ("Cumulative GPA", f"{student.cgpa:.2f} / 4.00"),
        ("Address", student.address),
    ]

    for label, value in profile_rows:
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(45, 6, f"{label}:", border=0)
        pdf.set_font("Helvetica", "", 9)
        pdf.multi_cell(0, 6, _safe_ascii(value))

    pdf.ln(4)
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 8, "Course Enrollments & Marks", ln=True)

    # Table header
    pdf.set_fill_color(241, 245, 249)
    pdf.set_font("Helvetica", "B", 8)
    col_widths = [24, 58, 16, 28, 22, 18, 20]
    headers = ["Code", "Course Title", "Cr", "Term", "Total", "Grade", "GPA"]
    for w, h in zip(col_widths, headers):
        pdf.cell(w, 7, h, border=1, fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 8)
    if not enrollments:
        pdf.cell(sum(col_widths), 8, "No course enrollments recorded.", border=1, ln=True)
    else:
        for enr in enrollments:
            total_str = f"{enr.mark.total_marks:.1f}" if enr.mark else "-"
            grade_str = enr.mark.grade_letter if enr.mark else "-"
            gpa_str = f"{enr.mark.grade_points:.2f}" if enr.mark else "-"
            row_vals = [
                enr.course.course_code,
                enr.course.title[:34],
                str(enr.course.credit_hours),
                enr.academic_term,
                total_str,
                grade_str,
                gpa_str,
            ]
            for w, val in zip(col_widths, row_vals):
                pdf.cell(w, 7, _safe_ascii(val), border=1)
            pdf.ln()

    output = pdf.output()
    return bytes(output)
