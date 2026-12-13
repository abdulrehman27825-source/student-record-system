import type { Department } from './api';

export interface CourseSummary {
  id: string;
  course_code: string;
  title: string;
  credit_hours: number;
  semester: number;
}

export interface Course {
  id: string;
  course_code: string;
  title: string;
  credit_hours: number;
  department_id: string;
  department: Department;
  semester: number;
  description: string | null;
  is_active: boolean;
  prerequisites: CourseSummary[];
  created_at: string;
  updated_at: string;
}

export interface CourseGraphResponse {
  nodes: Array<{ id: string; course_code: string; title: string; semester: number }>;
  edges: Array<{ source: string; target: string }>;
  topological_order: string[];
  has_cycle: boolean;
}

export interface Mark {
  id: string;
  enrollment_id: string;
  midterm_marks: string;
  sessional_marks: string;
  final_marks: string;
  total_marks: string;
  grade_letter: string;
  grade_points: string;
  graded_at: string;
  updated_at: string;
}

export interface Enrollment {
  id: string;
  student_id: string;
  student_code: string;
  student_name: string;
  department_code: string;
  course_id: string;
  course: CourseSummary;
  semester: number;
  academic_term: string;
  status: 'Enrolled' | 'Completed' | 'Dropped';
  enrolled_at: string;
  mark: Mark | null;
}

export interface StudentTranscript {
  student_id: string;
  student_code: string;
  full_name: string;
  cgpa: string;
  semesters: Array<{
    semester: number;
    total_credits: number;
    semester_gpa: string;
    courses_count: number;
  }>;
  enrollments: Enrollment[];
}
