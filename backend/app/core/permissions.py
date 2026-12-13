from enum import StrEnum


class RoleName(StrEnum):
    SUPER_ADMIN = "super_admin"
    ADMIN = "admin"
    TEACHER = "teacher"
    VIEWER = "viewer"


class Permission(StrEnum):
    DASHBOARD_VIEW = "dashboard:view"
    STUDENTS_READ = "students:read"
    STUDENTS_CREATE = "students:create"
    STUDENTS_UPDATE = "students:update"
    STUDENTS_DELETE = "students:delete"
    STUDENTS_RESTORE = "students:restore"
    STUDENTS_IMPORT = "students:import"
    STUDENTS_EXPORT = "students:export"
    COURSES_READ = "courses:read"
    COURSES_MANAGE = "courses:manage"
    ENROLLMENTS_READ = "enrollments:read"
    ENROLLMENTS_WRITE = "enrollments:write"
    MARKS_WRITE = "marks:write"
    DSA_LAB_ACCESS = "dsa_lab:access"
    AUDIT_LOGS_READ = "audit_logs:read"
    USERS_MANAGE = "users:manage"
    DEPARTMENTS_MANAGE = "departments:manage"


ROLE_PERMISSIONS: dict[str, set[Permission]] = {
    RoleName.SUPER_ADMIN: set(Permission),
    RoleName.ADMIN: {
        Permission.DASHBOARD_VIEW,
        Permission.STUDENTS_READ,
        Permission.STUDENTS_CREATE,
        Permission.STUDENTS_UPDATE,
        Permission.STUDENTS_DELETE,
        Permission.STUDENTS_RESTORE,
        Permission.STUDENTS_IMPORT,
        Permission.STUDENTS_EXPORT,
        Permission.COURSES_READ,
        Permission.COURSES_MANAGE,
        Permission.ENROLLMENTS_READ,
        Permission.ENROLLMENTS_WRITE,
        Permission.MARKS_WRITE,
        Permission.DSA_LAB_ACCESS,
        Permission.AUDIT_LOGS_READ,
        Permission.DEPARTMENTS_MANAGE,
    },
    RoleName.TEACHER: {
        Permission.DASHBOARD_VIEW,
        Permission.STUDENTS_READ,
        Permission.STUDENTS_CREATE,
        Permission.STUDENTS_UPDATE,
        Permission.STUDENTS_EXPORT,
        Permission.COURSES_READ,
        Permission.ENROLLMENTS_READ,
        Permission.ENROLLMENTS_WRITE,
        Permission.MARKS_WRITE,
        Permission.DSA_LAB_ACCESS,
    },
    RoleName.VIEWER: {
        Permission.DASHBOARD_VIEW,
        Permission.STUDENTS_READ,
        Permission.COURSES_READ,
        Permission.ENROLLMENTS_READ,
        Permission.DSA_LAB_ACCESS,
    },
}


def has_permission(role_name: str, permission: Permission) -> bool:
    """Check whether a role holds the given permission."""
    return permission in ROLE_PERMISSIONS.get(role_name, set())
