import api from './api';
import type { Incident, IncidentHistory, PaginatedResponse } from '../types';

export const incidentsService = {
  async list(params?: { page?: number; page_size?: number; severity?: string; status?: string; search?: string }): Promise<PaginatedResponse<Incident>> {
    const res = await api.get<PaginatedResponse<Incident>>('/incidents', { params });
    return res.data;
  },

  async get(incidentId: string): Promise<Incident> {
    const res = await api.get<Incident>(`/incidents/${incidentId}`);
    return res.data;
  },

  async update(incidentId: string, data: { status?: string; assigned_to?: string; resolution_notes?: string }): Promise<Incident> {
    const res = await api.patch<Incident>(`/incidents/${incidentId}`, data);
    return res.data;
  },

  async getHistory(incidentId: string): Promise<IncidentHistory[]> {
    const res = await api.get<IncidentHistory[]>(`/incidents/${incidentId}/history`);
    return res.data;
  },
};
