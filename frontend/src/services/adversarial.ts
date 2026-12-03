import api from './api';
import type { AdversarialScenario, AdversarialRun, PaginatedResponse } from '../types';

export const adversarialService = {
  async listScenarios(params?: { page?: number; page_size?: number; category?: string }): Promise<PaginatedResponse<AdversarialScenario>> {
    const res = await api.get<PaginatedResponse<AdversarialScenario>>('/adversarial/scenarios', { params });
    return res.data;
  },

  async createScenario(data: Partial<AdversarialScenario>): Promise<AdversarialScenario> {
    const res = await api.post<AdversarialScenario>('/adversarial/scenarios', data);
    return res.data;
  },

  async runTest(data: { scenario_id: string; agent_id: string; agent_version: string }): Promise<AdversarialRun> {
    const res = await api.post<AdversarialRun>('/adversarial/runs', data);
    return res.data;
  },

  async getRun(runId: string): Promise<AdversarialRun> {
    const res = await api.get<AdversarialRun>(`/adversarial/runs/${runId}`);
    return res.data;
  },

  async listRuns(params?: { page?: number; page_size?: number; scenario_id?: string }): Promise<PaginatedResponse<AdversarialRun>> {
    const res = await api.get<PaginatedResponse<AdversarialRun>>('/adversarial/runs', { params });
    return res.data;
  },
};
