import type { Department } from './api';

export type StudentStatus = 'Active' | 'Inactive' | 'Graduated' | 'Suspended';
export type SortAlgorithm = 'bubble' | 'selection' | 'insertion' | 'merge' | 'quick' | 'heap';

export interface Student {
  id: string;
  student_code: string;
  registration_number: string;
  full_name: string;
  father_name: string;
  email: string;
  phone: string;
  department_id: string;
  department: Department;
  semester: number;
  section: string;
  date_of_birth: string;
  gender: string | null;
  address: string;
  enrollment_date: string;
  status: StudentStatus;
  profile_image_url: string | null;
  cgpa: string;
  is_deleted: boolean;
  deleted_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface StudentPayload {
  student_code: string;
  registration_number: string;
  full_name: string;
  father_name: string;
  email: string;
  phone: string;
  department_id: string;
  semester: number;
  section: string;
  date_of_birth: string;
  gender?: string | null;
  address: string;
  enrollment_date: string;
  status: StudentStatus;
}

export interface DsaMetrics {
  algorithm: string;
  comparisons: number;
  swaps: number;
  steps: number;
  execution_time_ms: number;
  input_size: number;
}

export interface StudentDsaQueryResponse {
  items: Student[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
  metrics: DsaMetrics | null;
}

export interface StudentLookupResponse {
  student: Student | null;
  metrics: DsaMetrics;
}

export interface CsvImportReport {
  total_rows: number;
  imported_count: number;
  failed_count: number;
  errors: Array<{ row_number: number; student_code: string | null; error: string }>;
}

export interface ImportJobItem {
  id: string;
  job_type: string;
  status: 'Pending' | 'Processing' | 'Completed' | 'Failed';
  result_summary: Record<string, unknown> | null;
  created_at: string;
  processed_at: string | null;
}
