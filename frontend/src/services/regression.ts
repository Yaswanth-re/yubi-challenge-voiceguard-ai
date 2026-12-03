import api from './api';
import type { RegressionSuite, RegressionRun, PaginatedResponse } from '../types';

export const regressionService = {
  async listSuites(params?: { page?: number; page_size?: number }): Promise<PaginatedResponse<RegressionSuite>> {
    const res = await api.get<PaginatedResponse<RegressionSuite>>('/regression/suites', { params });
    return res.data;
  },

  async createSuite(data: { name: string; description: string; agent_id: string }): Promise<RegressionSuite> {
    const res = await api.post<RegressionSuite>('/regression/suites', data);
    return res.data;
  },

  async getSuite(suiteId: string): Promise<RegressionSuite> {
    const res = await api.get<RegressionSuite>(`/regression/suites/${suiteId}`);
    return res.data;
  },

  async addCase(suiteId: string, data: { name: string; conversation_events: Record<string, unknown>[]; expected_violations: string[]; expected_risk_level: string }): Promise<void> {
    await api.post(`/regression/suites/${suiteId}/cases`, data);
  },

  async runTests(data: { suite_id: string; agent_version: string; baseline_version?: string }): Promise<RegressionRun> {
    const res = await api.post<RegressionRun>('/regression/runs', data);
    return res.data;
  },

  async getRun(runId: string): Promise<RegressionRun> {
    const res = await api.get<RegressionRun>(`/regression/runs/${runId}`);
    return res.data;
  },

  async listRuns(params?: { page?: number; page_size?: number; suite_id?: string }): Promise<PaginatedResponse<RegressionRun>> {
    const res = await api.get<PaginatedResponse<RegressionRun>>('/regression/runs', { params });
    return res.data;
  },
};
