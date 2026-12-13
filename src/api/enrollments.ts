import type { PaginatedResponse } from '../types/api';
import type { Enrollment, StudentTranscript } from '../types/course';
import { apiRequest } from './client';

export const enrollmentsApi = {
  list: (params: {
    page?: number;
    page_size?: number;
    student_id?: string;
    course_id?: string;
    academic_term?: string;
  }) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    return apiRequest<PaginatedResponse<Enrollment>>(`/enrollments?${qs.toString()}`);
  },
  enroll: (payload: {
    student_id: string;
    course_id: string;
    semester: number;
    academic_term: string;
  }) => apiRequest<Enrollment>('/enrollments', { method: 'POST', body: JSON.stringify(payload) }),
  upsertMarks: (
    enrollmentId: string,
    payload: { midterm_marks: number; sessional_marks: number; final_marks: number }
  ) =>
    apiRequest<Enrollment>(`/enrollments/${enrollmentId}/marks`, {
      method: 'PUT',
      body: JSON.stringify(payload),
    }),
  transcript: (studentId: string) =>
    apiRequest<StudentTranscript>(`/enrollments/transcript/${studentId}`),
};
