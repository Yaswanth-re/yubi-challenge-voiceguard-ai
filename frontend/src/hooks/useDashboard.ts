import { useQuery } from '@tanstack/react-query';
import { dashboardService } from '../services/dashboard';

export function useDashboardOverview() {
  return useQuery({
    queryKey: ['dashboard', 'overview'],
    queryFn: () => dashboardService.getOverview(),
    refetchInterval: 30000,
  });
}

export function useDashboardAnalytics(period?: string, agentId?: string) {
  return useQuery({
    queryKey: ['dashboard', 'analytics', period, agentId],
    queryFn: () => dashboardService.getAnalytics({ period, agent_id: agentId }),
  });
}

export function useDashboardPerformance() {
  return useQuery({
    queryKey: ['dashboard', 'performance'],
    queryFn: () => dashboardService.getPerformance(),
    refetchInterval: 15000,
  });
}
