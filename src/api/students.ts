import type {
  CsvImportReport,
  ImportJobItem,
  SortAlgorithm,
  Student,
  StudentDsaQueryResponse,
  StudentLookupResponse,
  StudentPayload,
} from '../types/student';
import { apiDownloadBlob, apiRequest } from './client';

export interface StudentQueryParams {
  page?: number;
  page_size?: number;
  search?: string;
  department_id?: string;
  semester?: number;
  status?: string;
  include_deleted?: boolean;
  sort_by?: string;
  sort_order?: 'asc' | 'desc';
  dsa_sort?: SortAlgorithm | '';
  min_cgpa?: number;
  max_cgpa?: number;
}

export const studentsApi = {
  list: (params: StudentQueryParams) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') {
        qs.set(k, String(v));
      }
    });
    return apiRequest<StudentDsaQueryResponse>(`/students?${qs.toString()}`);
  },
  lookup: (q: string, method: string, field: string) =>
    apiRequest<StudentLookupResponse>(
      `/students/lookup?q=${encodeURIComponent(q)}&method=${encodeURIComponent(method)}&field=${encodeURIComponent(field)}`
    ),
  get: (id: string, includeDeleted = false) =>
    apiRequest<Student>(`/students/${id}?include_deleted=${includeDeleted}`),
  create: (payload: StudentPayload) =>
    apiRequest<Student>('/students', { method: 'POST', body: JSON.stringify(payload) }),
  update: (id: string, payload: Partial<StudentPayload>) =>
    apiRequest<Student>(`/students/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  softDelete: (id: string) => apiRequest<Student>(`/students/${id}`, { method: 'DELETE' }),
  restore: (id: string) => apiRequest<Student>(`/students/${id}/restore`, { method: 'POST' }),
  undo: () => apiRequest<Student>('/students/undo', { method: 'POST' }),
  uploadAvatar: (id: string, file: File) => {
    const form = new FormData();
    form.append('file', file);
    return apiRequest<Student>(`/students/${id}/avatar`, { method: 'POST', body: form });
  },
  exportCsv: (department_id?: string, status?: string) => {
    const qs = new URLSearchParams();
    if (department_id) qs.set('department_id', department_id);
    if (status) qs.set('status', status);
    return apiDownloadBlob(`/students/export/csv?${qs.toString()}`);
  },
  exportPdf: (id: string) => apiDownloadBlob(`/students/${id}/pdf`),
  importCsv: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return apiRequest<CsvImportReport>('/students/import/csv', { method: 'POST', body: form });
  },
  listImportQueue: () => apiRequest<ImportJobItem[]>('/students/import-queue'),
  enqueueImport: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return apiRequest<ImportJobItem>('/students/import-queue', { method: 'POST', body: form });
  },
  processImportQueue: () =>
    apiRequest<ImportJobItem[]>('/students/import-queue/process', { method: 'POST' }),
};
