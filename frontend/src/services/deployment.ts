import api from './api';
import type { DeploymentGate, PaginatedResponse } from '../types';

export const deploymentService = {
  async evaluate(data: { agent_id: string; agent_version: string; suite_ids?: string[] }): Promise<DeploymentGate> {
    const res = await api.post<DeploymentGate>('/deployment-gates/evaluate', data);
    return res.data;
  },

  async list(params?: { page?: number; page_size?: number; agent_id?: string; decision?: string }): Promise<PaginatedResponse<DeploymentGate>> {
    const res = await api.get<PaginatedResponse<DeploymentGate>>('/deployment-gates', { params });
    return res.data;
  },

  async get(gateId: string): Promise<DeploymentGate> {
    const res = await api.get<DeploymentGate>(`/deployment-gates/${gateId}`);
    return res.data;
  },
};
