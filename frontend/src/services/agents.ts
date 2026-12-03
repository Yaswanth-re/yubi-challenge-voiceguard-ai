import api from './api';
import type { Agent, AgentVersion, PaginatedResponse } from '../types';

export const agentsService = {
  async list(page = 1, pageSize = 20): Promise<PaginatedResponse<Agent>> {
    const res = await api.get<PaginatedResponse<Agent>>('/agents', { params: { page, page_size: pageSize } });
    return res.data;
  },

  async get(agentId: string): Promise<Agent> {
    const res = await api.get<Agent>(`/agents/${agentId}`);
    return res.data;
  },

  async create(data: { name: string; description: string }): Promise<Agent> {
    const res = await api.post<Agent>('/agents', data);
    return res.data;
  },

  async createVersion(agentId: string, data: { version: string; description: string }): Promise<AgentVersion> {
    const res = await api.post<AgentVersion>(`/agents/${agentId}/versions`, data);
    return res.data;
  },
};
