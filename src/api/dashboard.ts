import type { DashboardResponse } from '../types/dsa';
import { apiRequest } from './client';

export const dashboardApi = {
  get: (params: { department_id?: string; date_from?: string; date_to?: string }) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v) qs.set(k, v);
    });
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return apiRequest<DashboardResponse>(`/dashboard${suffix}`);
  },
};
