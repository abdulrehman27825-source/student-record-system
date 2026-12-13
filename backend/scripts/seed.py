import asyncio
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import os
import secrets
import sys

from argon2 import PasswordHasher
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.config import get_settings
from backend.app.core.grading import compute_grade, compute_weighted_gpa
from backend.app.database import AsyncSessionLocal
from backend.app.models import (
    AuditLog,
    Course,
    CoursePrerequisite,
    Department,
    Enrollment,
    Mark,
    Role,
    Student,
    User,
)

ph = PasswordHasher()


ROLE_DEFINITIONS = [
    ("super_admin", "Full system access including user, role, and department management."),
    ("admin", "Manage students, courses, enrollments, marks, imports, and audit logs."),
    ("teacher", "Manage students, enrollments, and marks within assigned departments."),
    ("viewer", "Read-only access to dashboards, academic records, and the DSA Lab."),
]

DEPARTMENT_DEFINITIONS = [
    ("CS", "Computer Science", "Core computing, algorithms, systems, and software engineering."),
    ("SE", "Software Engineering", "Software architecture, testing, DevOps, and product design."),
    ("AI", "Artificial Intelligence", "Machine learning, neural networks, NLP, and robotics."),
    ("DS", "Data Science", "Statistical modeling, big data pipelines, and analytics."),
    ("EE", "Electrical Engineering", "Embedded systems, VLSI, signal processing, and power."),
]

COURSE_DEFINITIONS = [
    ("CS-101", "Programming Fundamentals", 4, "CS", 1, []),
    ("CS-102", "Discrete Structures", 3, "CS", 2, ["CS-101"]),
    ("CS-201", "Data Structures & Algorithms", 4, "CS", 3, ["CS-101", "CS-102"]),
    ("CS-202", "Database Systems", 4, "CS", 4, ["CS-201"]),
    ("CS-301", "Design & Analysis of Algorithms", 3, "CS", 5, ["CS-201"]),
    ("CS-302", "Operating Systems", 4, "CS", 5, ["CS-201"]),
    ("SE-101", "Introduction to Software Engineering", 3, "SE", 2, ["CS-101"]),
    ("SE-201", "Software Design & Architecture", 3, "SE", 4, ["SE-101", "CS-201"]),
    ("AI-201", "Artificial Intelligence", 3, "AI", 4, ["CS-201"]),
    ("AI-301", "Machine Learning", 4, "AI", 6, ["AI-201"]),
    ("DS-201", "Probability & Statistics for Data Science", 3, "DS", 3, ["CS-102"]),
    ("EE-101", "Digital Logic Design", 4, "EE", 2, []),
]

STUDENT_SEED_ROWS = [
    ("STD-2026-0001", "2024-CS-001", "Aarav Sharma", "Rajesh Sharma", "aarav.sharma@srms.edu", "+92-300-1110001", "CS", 5, "A", date(2004, 3, 14), "Male", "14 University Ave, Block B", date(2024, 9, 2), "Active"),
    ("STD-2026-0002", "2024-CS-002", "Zara Tariq", "Tariq Mahmood", "zara.tariq@srms.edu", "+92-300-1110002", "CS", 5, "A", date(2004, 7, 22), "Female", "88 Model Town, Lane 4", date(2024, 9, 2), "Active"),
    ("STD-2026-0003", "2024-CS-003", "Bilal Ahmed", "Nadeem Ahmed", "bilal.ahmed@srms.edu", "+92-300-1110003", "CS", 3, "B", date(2005, 1, 10), "Male", "210 Gulberg III", date(2025, 2, 10), "Active"),
    ("STD-2026-0004", "2024-CS-004", "Hira Fatima", "Imran Siddiqui", "hira.fatima@srms.edu", "+92-300-1110004", "CS", 5, "B", date(2004, 11, 3), "Female", "45 Johar Town Phase 2", date(2024, 9, 5), "Active"),
    ("STD-2026-0005", "2023-CS-005", "Usman Raza", "Raza Haider", "usman.raza@srms.edu", "+92-300-1110005", "CS", 7, "A", date(2003, 5, 19), "Male", "12 Shadman Colony", date(2023, 9, 1), "Active"),
    ("STD-2026-0006", "2022-CS-006", "Ayesha Noor", "Kamran Noor", "ayesha.noor@srms.edu", "+92-300-1110006", "CS", 8, "A", date(2002, 8, 28), "Female", "99 Defence Phase 5", date(2022, 9, 1), "Graduated"),
    ("STD-2026-0007", "2025-CS-007", "Hamza Khalid", "Khalid Mansoor", "hamza.khalid@srms.edu", "+92-300-1110007", "CS", 2, "A", date(2006, 2, 11), "Male", "77 Iqbal Town", date(2025, 9, 3), "Active"),
    ("STD-2026-0008", "2024-CS-008", "Sanaullah Khan", "Aslam Khan", "sanaullah.khan@srms.edu", "+92-300-1110008", "CS", 4, "B", date(2004, 9, 15), "Male", "31 Bahria Town Sector C", date(2024, 9, 4), "Inactive"),
    ("STD-2026-0009", "2024-SE-001", "Maryam Javed", "Javed Iqbal", "maryam.javed@srms.edu", "+92-300-1110009", "SE", 4, "A", date(2004, 6, 8), "Female", "52 Garden Town", date(2024, 9, 2), "Active"),
    ("STD-2026-0010", "2024-SE-002", "Omar Farooq", "Farooq Azam", "omar.farooq@srms.edu", "+92-300-1110010", "SE", 4, "A", date(2004, 12, 1), "Male", "19 Faisal Town", date(2024, 9, 2), "Active"),
    ("STD-2026-0011", "2025-SE-003", "Eman Ali", "Zulfiqar Ali", "eman.ali@srms.edu", "+92-300-1110011", "SE", 2, "B", date(2006, 4, 24), "Female", "64 Cantt Boulevard", date(2025, 9, 1), "Active"),
    ("STD-2026-0012", "2023-SE-004", "Daniyal Qureshi", "Sohail Qureshi", "daniyal.qureshi@srms.edu", "+92-300-1110012", "SE", 6, "A", date(2003, 10, 17), "Male", "23 Cavalry Ground", date(2023, 9, 4), "Active"),
    ("STD-2026-0013", "2023-SE-005", "Nadia Hussain", "Abrar Hussain", "nadia.hussain@srms.edu", "+92-300-1110013", "SE", 6, "B", date(2003, 1, 29), "Female", "105 Valencia Town", date(2023, 9, 4), "Suspended"),
    ("STD-2026-0014", "2024-AI-001", "Saad Malik", "Anwar Malik", "saad.malik@srms.edu", "+92-300-1110014", "AI", 4, "A", date(2004, 4, 5), "Male", "81 Wapda Town", date(2024, 9, 6), "Active"),
    ("STD-2026-0015", "2024-AI-002", "Laiba Yousaf", "Yousaf Raza", "laiba.yousaf@srms.edu", "+92-300-1110015", "AI", 6, "A", date(2003, 7, 13), "Female", "17 Askari X", date(2023, 9, 5), "Active"),
    ("STD-2026-0016", "2025-AI-003", "Taha Hassan", "Hassan Raza", "taha.hassan@srms.edu", "+92-300-1110016", "AI", 2, "A", date(2006, 3, 21), "Male", "40 Lake City", date(2025, 9, 2), "Active"),
    ("STD-2026-0017", "2023-AI-004", "Mahnoor Sheikh", "Salman Sheikh", "mahnoor.sheikh@srms.edu", "+92-300-1110017", "AI", 6, "B", date(2003, 11, 18), "Female", "29 DHA Phase 6", date(2023, 9, 2), "Active"),
    ("STD-2026-0018", "2024-AI-005", "Rayyan Butt", "Nasir Butt", "rayyan.butt@srms.edu", "+92-300-1110018", "AI", 4, "B", date(2004, 8, 9), "Male", "66 Township Block 3", date(2024, 9, 3), "Active"),
    ("STD-2026-0019", "2024-DS-001", "Fatima Zahra", "Abbas Ali", "fatima.zahra@srms.edu", "+92-300-1110019", "DS", 3, "A", date(2005, 5, 25), "Female", "15 Muslim Town", date(2025, 2, 12), "Active"),
    ("STD-2026-0020", "2024-DS-002", "Zainab Akram", "Akram Jamil", "zainab.akram@srms.edu", "+92-300-1110020", "DS", 5, "A", date(2004, 2, 16), "Female", "70 Samanabad", date(2024, 9, 1), "Active"),
    ("STD-2026-0021", "2025-DS-003", "Ibrahim Nawaz", "Nawaz Sharif", "ibrahim.nawaz@srms.edu", "+92-300-1110021", "DS", 1, "A", date(2006, 9, 30), "Male", "5 Canal View", date(2026, 2, 1), "Active"),
    ("STD-2026-0022", "2022-DS-004", "Khadija Tariq", "Tariq Aziz", "khadija.tariq@srms.edu", "+92-300-1110022", "DS", 8, "A", date(2002, 12, 12), "Female", "34 Johar Town G1", date(2022, 9, 3), "Graduated"),
    ("STD-2026-0023", "2024-EE-001", "Fahad Mustafa", "Mustafa Kamal", "fahad.mustafa@srms.edu", "+92-300-1110023", "EE", 4, "A", date(2004, 6, 17), "Male", "92 Gulshan Ravi", date(2024, 9, 4), "Active"),
    ("STD-2026-0024", "2024-EE-002", "Amna Ilyas", "Ilyas Qadir", "amna.ilyas@srms.edu", "+92-300-1110024", "EE", 2, "A", date(2005, 10, 4), "Female", "18 Sabzazar", date(2025, 9, 5), "Active"),
    ("STD-2026-0025", "2023-EE-003", "Hassaan Waheed", "Waheed Murad", "hassaan.waheed@srms.edu", "+92-300-1110025", "EE", 6, "A", date(2003, 3, 7), "Male", "55 PCSIR Phase 1", date(2023, 9, 5), "Inactive"),
    ("STD-2026-0026", "2026-CS-009", "Nimra Saeed", "Saeed Anwar", "nimra.saeed@srms.edu", "+92-300-1110026", "CS", 1, "A", date(2007, 1, 15), "Female", "82 DHA Rahbar", date(2026, 9, 1), "Active"),
    ("STD-2026-0027", "2026-CS-010", "Waleed Ashraf", "Ashraf Pervez", "waleed.ashraf@srms.edu", "+92-300-1110027", "CS", 1, "B", date(2007, 4, 18), "Male", "11 Paragon City", date(2026, 9, 1), "Active"),
    ("STD-2026-0028", "2026-SE-006", "Areeba Sohail", "Sohail Rana", "areeba.sohail@srms.edu", "+92-300-1110028", "SE", 3, "A", date(2005, 8, 22), "Female", "47 State Life Society", date(2025, 9, 1), "Active"),
    ("STD-2026-0029", "2026-AI-006", "Shayan Asif", "Asif Mehmood", "shayan.asif@srms.edu", "+92-300-1110029", "AI", 5, "A", date(2004, 10, 9), "Male", "90 Eden Avenue", date(2024, 9, 5), "Active"),
    ("STD-2026-0030", "2026-DS-005", "Mahira Raza", "Raza Gilani", "mahira.raza@srms.edu", "+92-300-1110030", "DS", 3, "B", date(2005, 6, 30), "Female", "33 Park View City", date(2025, 9, 2), "Active"),
]


async def get_or_create_role(session: AsyncSession, name: str, description: str) -> Role:
    result = await session.execute(select(Role).where(Role.name == name))
    role = result.scalar_one_or_none()
    if role is None:
        role = Role(name=name, description=description)
        session.add(role)
        await session.flush()
    return role


async def seed_database() -> None:
    settings = get_settings()
    super_email = os.getenv("SUPER_ADMIN_EMAIL") or settings.super_admin_email
    super_name = os.getenv("SUPER_ADMIN_NAME") or settings.super_admin_name
    super_password = os.getenv("SUPER_ADMIN_PASSWORD") or settings.super_admin_password

    if not super_email or not super_password:
        print(
            "ERROR: SUPER_ADMIN_EMAIL and SUPER_ADMIN_PASSWORD environment variables must be set.",
            file=sys.stderr,
        )
        sys.exit(1)

    async with AsyncSessionLocal() as session:
        # 1. Roles
        roles_by_name: dict[str, Role] = {}
        for role_name, role_desc in ROLE_DEFINITIONS:
            roles_by_name[role_name] = await get_or_create_role(session, role_name, role_desc)

        # 2. Initial Super Admin
        existing_admin = (
            await session.execute(select(User).where(User.email == super_email.lower()))
        ).scalar_one_or_none()

        if existing_admin is None:
            super_admin = User(
                role_id=roles_by_name["super_admin"].id,
                email=super_email.lower(),
                full_name=super_name,
                password_hash=ph.hash(super_password),
                is_active=True,
            )
            session.add(super_admin)
            await session.flush()
            session.add(
                AuditLog(
                    user_id=super_admin.id,
                    action="SEED",
                    entity="user",
                    entity_id=str(super_admin.id),
                    details={"email": super_admin.email, "role": "super_admin"},
                    ip_address="127.0.0.1",
                )
            )
            print(f"Created Super Admin: {super_admin.email}")
        else:
            super_admin = existing_admin
            print(f"Super Admin already exists: {super_admin.email}")

        # 3. Departments
        depts_by_code: dict[str, Department] = {}
        for code, name, desc in DEPARTMENT_DEFINITIONS:
            dept = (
                await session.execute(select(Department).where(Department.code == code))
            ).scalar_one_or_none()
            if dept is None:
                dept = Department(code=code, name=name, description=desc)
                session.add(dept)
                await session.flush()
            depts_by_code[code] = dept

        if not settings.seed_demo_data:
            await session.commit()
            print("SEED_DEMO_DATA is false; skipped demo academic records.")
            return

        # 4. Optional demo staff accounts (never hardcoded passwords in source)
        demo_password = os.getenv("DEMO_USER_PASSWORD")
        generated_demo_pwd: str | None = None
        if not demo_password:
            generated_demo_pwd = secrets.token_urlsafe(12)
            demo_password = generated_demo_pwd

        demo_users = [
            ("admin@srms.edu", "Academic Registrar Admin", "admin", []),
            ("teacher.cs@srms.edu", "Dr. Salman Qureshi", "teacher", ["CS", "SE"]),
            ("viewer@srms.edu", "Audit Read-Only Viewer", "viewer", []),
        ]
        created_demo_users = False
        for email, full_name, role_key, dept_codes in demo_users:
            u = (await session.execute(select(User).where(User.email == email))).scalar_one_or_none()
            if u is None:
                u = User(
                    role_id=roles_by_name[role_key].id,
                    email=email,
                    full_name=full_name,
                    password_hash=ph.hash(demo_password),
                    is_active=True,
                )
                if dept_codes:
                    u.departments = [depts_by_code[c] for c in dept_codes]
                session.add(u)
                created_demo_users = True
        if created_demo_users and generated_demo_pwd:
            print(
                "Created demo staff accounts (admin@srms.edu, teacher.cs@srms.edu, viewer@srms.edu) "
                f"with temporary password: {generated_demo_pwd}"
            )

        # 5. Courses + Prerequisites DAG
        courses_by_code: dict[str, Course] = {}
        for code, title, credits, dept_code, semester, _ in COURSE_DEFINITIONS:
            course = (
                await session.execute(select(Course).where(Course.course_code == code))
            ).scalar_one_or_none()
            if course is None:
                course = Course(
                    course_code=code,
                    title=title,
                    credit_hours=credits,
                    department_id=depts_by_code[dept_code].id,
                    semester=semester,
                    description=f"{title} ({dept_code} Semester {semester})",
                )
                session.add(course)
                await session.flush()
            courses_by_code[code] = course

        for code, _, _, _, _, prereq_codes in COURSE_DEFINITIONS:
            course = courses_by_code[code]
            for prereq_code in prereq_codes:
                prereq = courses_by_code[prereq_code]
                exists = (
                    await session.execute(
                        select(CoursePrerequisite).where(
                            CoursePrerequisite.course_id == course.id,
                            CoursePrerequisite.prerequisite_course_id == prereq.id,
                        )
                    )
                ).scalar_one_or_none()
                if exists is None:
                    session.add(
                        CoursePrerequisite(
                            course_id=course.id,
                            prerequisite_course_id=prereq.id,
                        )
                    )

        # 6. Students
        students_list: list[Student] = []
        for (
            s_code,
            reg_no,
            full_name,
            father_name,
            email,
            phone,
            dept_code,
            semester,
            section,
            dob,
            gender,
            address,
            enroll_date,
            status,
        ) in STUDENT_SEED_ROWS:
            student = (
                await session.execute(
                    select(Student).where(Student.student_code == s_code)
                )
            ).scalar_one_or_none()
            if student is None:
                student = Student(
                    student_code=s_code,
                    registration_number=reg_no,
                    full_name=full_name,
                    father_name=father_name,
                    email=email,
                    phone=phone,
                    department_id=depts_by_code[dept_code].id,
                    semester=semester,
                    section=section,
                    date_of_birth=dob,
                    gender=gender,
                    address=address,
                    enrollment_date=enroll_date,
                    status=status,
                    cgpa=Decimal("0.00"),
                )
                session.add(student)
                await session.flush()
            students_list.append(student)

        # 7. Sample Enrollments & Marks + Compute Student CGPA
        course_pool = [
            courses_by_code["CS-101"],
            courses_by_code["CS-102"],
            courses_by_code["CS-201"],
            courses_by_code["CS-202"],
            courses_by_code["SE-101"],
            courses_by_code["AI-201"],
            courses_by_code["DS-201"],
        ]

        now = datetime.now(timezone.utc)
        for idx, student in enumerate(students_list):
            selected_courses = [
                course_pool[idx % len(course_pool)],
                course_pool[(idx + 1) % len(course_pool)],
                course_pool[(idx + 2) % len(course_pool)],
            ]
            grade_items: list[tuple[Decimal, int]] = []

            for c_idx, course in enumerate(selected_courses):
                term = "Fall 2026" if c_idx == 2 else "Spring 2026"
                existing_enr = (
                    await session.execute(
                        select(Enrollment).where(
                            Enrollment.student_id == student.id,
                            Enrollment.course_id == course.id,
                            Enrollment.academic_term == term,
                        )
                    )
                ).scalar_one_or_none()

                if existing_enr is None:
                    enr = Enrollment(
                        student_id=student.id,
                        course_id=course.id,
                        semester=student.semester,
                        academic_term=term,
                        status="Completed",
                        enrolled_at=now - timedelta(days=(idx * 7 + c_idx * 15) % 180),
                    )
                    session.add(enr)
                    await session.flush()

                    # Deterministic varied scores across 56..96
                    base = 58 + ((idx * 7 + c_idx * 11) % 38)
                    mid = Decimal(min(30, round(base * 0.30, 1)))
                    sess = Decimal(min(20, round(base * 0.20, 1)))
                    final = Decimal(min(50, round(base - float(mid) - float(sess), 1)))
                    total = mid + sess + final
                    letter, points = compute_grade(total)

                    session.add(
                        Mark(
                            enrollment_id=enr.id,
                            midterm_marks=mid,
                            sessional_marks=sess,
                            final_marks=final,
                            total_marks=total,
                            grade_letter=letter,
                            grade_points=points,
                            graded_by=super_admin.id,
                        )
                    )
                    grade_items.append((points, course.credit_hours))
                elif existing_enr.mark is not None:
                    grade_items.append((existing_enr.mark.grade_points, course.credit_hours))

            if grade_items:
                student.cgpa = compute_weighted_gpa(grade_items)

        await session.commit()
        print(f"Seed complete: {len(students_list)} students, {len(courses_by_code)} courses.")


if __name__ == "__main__":
    asyncio.run(seed_database())
