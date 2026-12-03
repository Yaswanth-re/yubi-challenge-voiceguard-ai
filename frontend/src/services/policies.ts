import api from './api';
import type { Policy, PolicyVersion, PaginatedResponse } from '../types';

export const policiesService = {
  async list(params?: { page?: number; page_size?: number; category?: string; is_active?: boolean }): Promise<PaginatedResponse<Policy>> {
    const res = await api.get<PaginatedResponse<Policy>>('/policies', { params });
    return res.data;
  },

  async get(policyId: string): Promise<Policy> {
    const res = await api.get<Policy>(`/policies/${policyId}`);
    return res.data;
  },

  async create(data: Partial<Policy>): Promise<Policy> {
    const res = await api.post<Policy>('/policies', data);
    return res.data;
  },

  async update(policyId: string, data: Partial<Policy>): Promise<Policy> {
    const res = await api.put<Policy>(`/policies/${policyId}`, data);
    return res.data;
  },

  async getVersions(policyId: string): Promise<PolicyVersion[]> {
    const res = await api.get<PolicyVersion[]>(`/policies/${policyId}/versions`);
    return res.data;
  },
};
