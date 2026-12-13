import type { Department, PaginatedResponse } from '../types/api';
import type { Course, CourseGraphResponse } from '../types/course';
import { apiRequest } from './client';

export const coursesApi = {
  departments: () => apiRequest<Department[]>('/departments'),
  createDepartment: (payload: { code: string; name: string; description?: string }) =>
    apiRequest<Department>('/departments', { method: 'POST', body: JSON.stringify(payload) }),
  list: (params: { page?: number; page_size?: number; department_id?: string; search?: string }) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    return apiRequest<PaginatedResponse<Course>>(`/courses?${qs.toString()}`);
  },
  prerequisiteGraph: () => apiRequest<CourseGraphResponse>('/courses/prerequisite-graph'),
  create: (payload: {
    course_code: string;
    title: string;
    credit_hours: number;
    department_id: string;
    semester: number;
    description?: string;
    prerequisite_ids: string[];
  }) => apiRequest<Course>('/courses', { method: 'POST', body: JSON.stringify(payload) }),
  update: (
    id: string,
    payload: Partial<{
      course_code: string;
      title: string;
      credit_hours: number;
      department_id: string;
      semester: number;
      description?: string;
      prerequisite_ids: string[];
      is_active: boolean;
    }>
  ) => apiRequest<Course>(`/courses/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
};
