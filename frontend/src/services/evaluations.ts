import api from './api';
import type { Evaluation, PaginatedResponse } from '../types';

export const evaluationsService = {
  async run(data: { conversation_id: string; detectors?: string[] }): Promise<Evaluation> {
    const res = await api.post<Evaluation>('/evaluations/run', data);
    return res.data;
  },

  async list(params: { page?: number; page_size?: number; status?: string; risk_level?: string }): Promise<PaginatedResponse<Evaluation>> {
    const res = await api.get<PaginatedResponse<Evaluation>>('/evaluations', { params });
    return res.data;
  },

  async get(evaluationId: string): Promise<Evaluation> {
    const res = await api.get<Evaluation>(`/evaluations/${evaluationId}`);
    return res.data;
  },
};
