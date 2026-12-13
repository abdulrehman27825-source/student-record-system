import type { BenchmarkResponse, DsaLabRunResponse, StructureLabResponse } from '../types/dsa';
import { apiRequest } from './client';

export const dsaLabApi = {
  runSort: (payload: {
    algorithm: string;
    sort_by: string;
    ascending: boolean;
    dataset_size: number;
  }) => apiRequest<DsaLabRunResponse>('/dsa-lab/sort', { method: 'POST', body: JSON.stringify(payload) }),
  runSearch: (payload: {
    algorithm: string;
    field: string;
    target: string;
    dataset_size: number;
  }) =>
    apiRequest<DsaLabRunResponse>('/dsa-lab/search', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  benchmark: (sortBy = 'cgpa') =>
    apiRequest<BenchmarkResponse>(`/dsa-lab/benchmark?sort_by=${encodeURIComponent(sortBy)}`),
  runStructure: (payload: {
    structure: string;
    dataset_size: number;
    hash_strategy?: 'chaining' | 'open_addressing';
    range_low?: number;
    range_high?: number;
  }) =>
    apiRequest<StructureLabResponse>('/dsa-lab/structure', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
};
