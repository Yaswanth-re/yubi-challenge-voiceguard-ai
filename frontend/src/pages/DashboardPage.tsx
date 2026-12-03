import { MessageSquare, Shield, AlertTriangle, AlertOctagon, CheckCircle, Clock, Zap, Activity } from 'lucide-react';
import { LineChart, Line, BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts';
import { useDashboardOverview } from '../hooks/useDashboard';
import { StatCard } from '../components/common/StatCard';
import { StatusBadge } from '../components/common/StatusBadge';
import { RiskBadge } from '../components/common/RiskBadge';
import { Card } from '../components/common/Card';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { format } from 'date-fns';

const PIE_COLORS = ['#22c55e', '#eab308', '#f97316', '#ef4444'];

export function DashboardPage() {
  const { data, isLoading, error, refetch } = useDashboardOverview();

  if (isLoading) return <LoadingSpinner size="lg" />;
  if (error) return <ErrorMessage message="Failed to load dashboard data" onRetry={refetch} />;
  if (!data) return null;

  const rd = data.risk_distribution || {};
  const riskPie = [
    { name: 'Low', value: rd.low ?? rd.LOW ?? 0 },
    { name: 'Moderate', value: rd.moderate ?? rd.MODERATE ?? 0 },
    { name: 'High', value: rd.high ?? rd.HIGH ?? 0 },
    { name: 'Critical', value: rd.critical ?? rd.CRITICAL ?? 0 },
  ].filter(d => d.value > 0);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Dashboard</h1>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Total Conversations" value={data.total_conversations} icon={MessageSquare} color="text-blue-400" />
        <StatCard title="Total Evaluations" value={data.total_evaluations} icon={Shield} color="text-purple-400" />
        <StatCard title="Violations Detected" value={data.violations_detected ?? data.total_violations ?? 0} icon={AlertTriangle} color="text-yellow-400" />
        <StatCard title="Critical Incidents" value={data.critical_incidents} icon={AlertOctagon} color="text-red-400" />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard title="Success Rate" value={`${(data.evaluation_success_rate ?? 0).toFixed(1)}%`} icon={CheckCircle} color="text-green-400" />
        <StatCard title="Avg Latency" value={`${(data.avg_processing_latency_ms ?? 0).toFixed(0)}ms`} icon={Clock} color="text-cyan-400" />
        <StatCard title="Events Today" value={data.events_today ?? 0} icon={Zap} color="text-orange-400" />
        <StatCard title="Active Processing" value={data.recent_incidents.length} icon={Activity} color="text-indigo-400" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="p-5">
          <h3 className="text-sm font-medium text-gray-400 mb-4">Violation Trends</h3>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={data.violation_trends}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="date" tick={{ fill: '#9ca3af', fontSize: 12 }} tickFormatter={(v) => format(new Date(v), 'MMM d')} />
              <YAxis tick={{ fill: '#9ca3af', fontSize: 12 }} />
              <Tooltip contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: 8, color: '#f3f4f6' }} />
              <Line type="monotone" dataKey="count" stroke="#3b82f6" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-medium text-gray-400 mb-4">Risk Distribution</h3>
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie data={riskPie} cx="50%" cy="50%" innerRadius={60} outerRadius={100} paddingAngle={2} dataKey="value">
                {riskPie.map((_, i) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}
              </Pie>
              <Tooltip contentStyle={{ backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: 8, color: '#f3f4f6' }} />
              <Legend wrapperStyle={{ color: '#9ca3af' }} />
            </PieChart>
          </ResponsiveContainer>
        </Card>
      </div>

      <Card className="p-5">
        <h3 className="text-sm font-medium text-gray-400 mb-4">Recent Incidents</h3>
        {data.recent_incidents.length === 0 ? (
          <p className="text-gray-500 text-sm">No recent incidents</p>
        ) : (
          <div className="space-y-2">
            {data.recent_incidents.slice(0, 10).map((inc) => (
              <div key={inc.id} className="flex items-center justify-between py-2 px-3 bg-gray-700/30 rounded">
                <div className="flex items-center gap-3">
                  <StatusBadge status={inc.status} />
                  <span className="text-sm">{inc.title}</span>
                </div>
                <div className="flex items-center gap-3">
                  <RiskBadge level={inc.severity} />
                  <span className="text-xs text-gray-500">{format(new Date(inc.created_at), 'MMM d, HH:mm')}</span>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
