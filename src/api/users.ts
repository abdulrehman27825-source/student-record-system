import type { AuditLogItem, PaginatedResponse } from '../types/api';
import type { RoleItem, UserItem } from '../types/auth';
import { apiRequest } from './client';

export const usersApi = {
  roles: () => apiRequest<RoleItem[]>('/users/roles'),
  list: (params: { page?: number; page_size?: number; search?: string; role?: string }) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    return apiRequest<PaginatedResponse<UserItem>>(`/users?${qs.toString()}`);
  },
  create: (payload: {
    email: string;
    full_name: string;
    password: string;
    role_name: string;
    department_ids: string[];
    is_active: boolean;
  }) => apiRequest<UserItem>('/users', { method: 'POST', body: JSON.stringify(payload) }),
  update: (
    id: string,
    payload: Partial<{
      full_name: string;
      role_name: string;
      department_ids: string[];
      is_active: boolean;
      unlock_account: boolean;
    }>
  ) => apiRequest<UserItem>(`/users/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  auditLogs: (params: { page?: number; page_size?: number; action?: string; entity?: string }) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.set(k, String(v));
    });
    return apiRequest<PaginatedResponse<AuditLogItem>>(`/audit-logs?${qs.toString()}`);
  },
};
