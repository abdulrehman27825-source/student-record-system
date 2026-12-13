export interface DashboardResponse {
  cards: {
    total_students: number;
    active_students: number;
    inactive_students: number;
    total_departments: number;
    total_enrollments: number;
    average_marks: number;
    average_cgpa: number;
  };
  top_performers: Array<{
    id: string;
    student_code: string;
    full_name: string;
    department_code: string;
    semester: number;
    cgpa: string;
  }>;
  top_performers_algorithm: string;
  enrollment_trend: Array<{ period: string; registrations: number; enrollments: number }>;
  department_stats: Array<{
    department_code: string;
    department_name: string;
    student_count: number;
    average_cgpa: number;
  }>;
  semester_stats: Array<{ semester: string; student_count: number; average_cgpa: number }>;
  grade_distribution: Array<{ grade: string; count: number }>;
  recent_registrations: Array<{
    id: string;
    student_code: string;
    full_name: string;
    department_code: string;
    status: string;
    cgpa: string;
    created_at: string;
    updated_at: string;
  }>;
  recent_updates: Array<{
    id: string;
    student_code: string;
    full_name: string;
    department_code: string;
    status: string;
    cgpa: string;
    created_at: string;
    updated_at: string;
  }>;
  recent_activity: Array<{
    id: string;
    actor_name: string | null;
    action: string;
    entity: string;
    entity_id: string | null;
    ip_address: string | null;
    created_at: string;
  }>;
}

export interface DsaLabStudentItem {
  student_code: string;
  full_name: string;
  cgpa: number;
  enrollment_date: string;
  department_code: string;
}

export interface DsaStepEvent {
  step: number;
  action: string;
  indices: number[];
  snapshot: Array<string | number>;
  note: string;
}

export interface DsaLabRunResponse {
  algorithm: string;
  theoretical_complexity: Record<string, string>;
  metrics: {
    algorithm: string;
    comparisons: number;
    swaps: number;
    steps: number;
    execution_time_ms: number;
    input_size: number;
  };
  initial_items: DsaLabStudentItem[];
  result_items: DsaLabStudentItem[];
  found_item: DsaLabStudentItem | null;
  trace: DsaStepEvent[];
}

export interface BenchmarkResponse {
  sort_by: string;
  entries: Array<{
    algorithm: string;
    input_size: number;
    execution_time_ms: number;
    comparisons: number;
    swaps: number;
    big_o_average: string;
  }>;
}

export interface StructureLabResponse {
  structure: string;
  theoretical_complexity: Record<string, string>;
  summary: Record<string, unknown>;
  visualization: unknown;
}
