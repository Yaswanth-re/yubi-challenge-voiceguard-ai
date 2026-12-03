import api from './api';
import type { ReportData } from '../types';

export const reportsService = {
  async getSummary(params?: { period_start?: string; period_end?: string }): Promise<ReportData> {
    const res = await api.get<ReportData>('/reports/summary', { params });
    return res.data;
  },

  async getIncidentsReport(params?: { period_start?: string; period_end?: string; severity?: string }): Promise<ReportData> {
    const res = await api.get<ReportData>('/reports/incidents', { params });
    return res.data;
  },

  async getComplianceReport(params?: { period_start?: string; period_end?: string }): Promise<ReportData> {
    const res = await api.get<ReportData>('/reports/compliance', { params });
    return res.data;
  },

  async exportCsv(reportType: string, params?: Record<string, string>): Promise<Blob> {
    const res = await api.get(`/reports/${reportType}/export/csv`, { params, responseType: 'blob' });
    return res.data;
  },

  async exportPdf(reportType: string, params?: Record<string, string>): Promise<Blob> {
    const res = await api.get(`/reports/${reportType}/export/pdf`, { params, responseType: 'blob' });
    return res.data;
  },
};
