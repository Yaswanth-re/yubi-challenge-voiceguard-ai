import api from './api';
import type { DashboardOverview, AnalyticsData } from '../types';

export const dashboardService = {
  async getOverview(): Promise<DashboardOverview> {
    const res = await api.get<DashboardOverview>('/dashboard/overview');
    return res.data;
  },

  async getAnalytics(params?: { period?: string; agent_id?: string }): Promise<AnalyticsData> {
    const res = await api.get<AnalyticsData>('/dashboard/analytics', { params });
    return res.data;
  },

  async getViolations(params?: { period?: string; category?: string }): Promise<{ violations: { category: string; count: number; severity: string }[] }> {
    const res = await api.get('/dashboard/violations', { params });
    return res.data;
  },

  async getPerformance(): Promise<{ avg_latency_ms: number; p95_latency_ms: number; p99_latency_ms: number; throughput_eps: number; error_rate: number; queue_lag: number }> {
    const res = await api.get('/dashboard/performance');
    return res.data;
  },
};
