import { useState } from 'react';
import { BarChart, Bar, LineChart, Line, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar } from 'recharts';
import { useDashboardAnalytics, useDashboardPerformance } from '../hooks/useDashboard';
import { Card } from '../components/common/Card';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorMessage } from '../components/common/ErrorMessage';

const PIE_COLORS = ['#22c55e', '#eab308', '#f97316', '#ef4444'];
const BAR_COLORS = ['#3b82f6', '#8b5cf6', '#06b6d4', '#f43f5e', '#10b981', '#f59e0b'];

const tooltipStyle = { backgroundColor: '#1f2937', border: '1px solid #374151', borderRadius: 8, color: '#f3f4f6' };

export function AnalyticsPage() {
  const [period, setPeriod] = useState('30d');
  const { data, isLoading, error, refetch } = useDashboardAnalytics(period);
  const { data: perf } = useDashboardPerformance();

  if (isLoading) return <LoadingSpinner size="lg" />;
  if (error) return <ErrorMessage message="Failed to load analytics" onRetry={refetch} />;
  if (!data) return null;

  const riskPie = [
    { name: 'Low', value: data.risk_distribution.low },
    { name: 'Moderate', value: data.risk_distribution.moderate },
    { name: 'High', value: data.risk_distribution.high },
    { name: 'Critical', value: data.risk_distribution.critical },
  ].filter(d => d.value > 0);

  const hasMLMetrics = data.precision !== null && data.recall !== null && data.f1_score !== null;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Analytics</h1>
        <select value={period} onChange={(e) => setPeriod(e.target.value)} className="px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm focus:outline-none focus:border-blue-500">
          <option value="7d">Last 7 days</option>
          <option value="30d">Last 30 days</option>
          <option value="90d">Last 90 days</option>
        </select>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="p-5">
          <h3 className="text-sm font-medium text-gray-400 mb-4">Violation Distribution</h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={data.violation_distribution}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="category" tick={{ fill: '#9ca3af', fontSize: 11 }} angle={-30} textAnchor="end" height={60} />
              <YAxis tick={{ fill: '#9ca3af', fontSize: 12 }} />
              <Tooltip contentStyle={tooltipStyle} />
              <Bar dataKey="count" fill="#3b82f6" radius={[4, 4, 0, 0]}>
                {data.violation_distribution.map((_, i) => <Cell key={i} fill={BAR_COLORS[i % BAR_COLORS.length]} />)}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-medium text-gray-400 mb-4">Risk Distribution</h3>
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie data={riskPie} cx="50%" cy="50%" innerRadius={60} outerRadius={100} paddingAngle={2} dataKey="value" label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}>
                {riskPie.map((_, i) => <Cell key={i} fill={PIE_COLORS[i]} />)}
              </Pie>
              <Tooltip contentStyle={tooltipStyle} />
            </PieChart>
          </ResponsiveContainer>
        </Card>

        <Card className="p-5">
          <h3 className="text-sm font-medium text-gray-400 mb-4">Trends Over Time</h3>
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={data.time_trends}>
              <CartesianGrid strokeDasharray="3 3" stroke="#374151" />
              <XAxis dataKey="date" tick={{ fill: '#9ca3af', fontSize: 12 }} />
              <YAxis tick={{ fill: '#9ca3af', fontSize: 12 }} />
              <Tooltip contentStyle={tooltipStyle} />
              <Line type="monotone" dataKey="count" stroke="#8b5cf6" strokeWidth={2} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </Card>

        {hasMLMetrics ? (
          <Card className="p-5">
            <h3 className="text-sm font-medium text-gray-400 mb-4">Detection Performance</h3>
            <ResponsiveContainer width="100%" height={280}>
              <RadarChart data={[
                { metric: 'Precision', value: (data.precision ?? 0) * 100 },
                { metric: 'Recall', value: (data.recall ?? 0) * 100 },
                { metric: 'F1 Score', value: (data.f1_score ?? 0) * 100 },
                { metric: 'True Positive', value: (1 - (data.false_positive_rate ?? 0)) * 100 },
              ]}>
                <PolarGrid stroke="#374151" />
                <PolarAngleAxis dataKey="metric" tick={{ fill: '#9ca3af', fontSize: 12 }} />
                <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fill: '#9ca3af', fontSize: 10 }} />
                <Radar dataKey="value" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.3} />
              </RadarChart>
            </ResponsiveContainer>
            <div className="grid grid-cols-4 gap-3 mt-3 text-center text-sm">
              <div><div className="text-xs text-gray-500">Precision</div><div className="font-mono">{((data.precision ?? 0) * 100).toFixed(1)}%</div></div>
              <div><div className="text-xs text-gray-500">Recall</div><div className="font-mono">{((data.recall ?? 0) * 100).toFixed(1)}%</div></div>
              <div><div className="text-xs text-gray-500">F1 Score</div><div className="font-mono">{((data.f1_score ?? 0) * 100).toFixed(1)}%</div></div>
              <div><div className="text-xs text-gray-500">FP Rate</div><div className="font-mono">{((data.false_positive_rate ?? 0) * 100).toFixed(1)}%</div></div>
            </div>
          </Card>
        ) : (
          <Card className="p-5">
            <h3 className="text-sm font-medium text-gray-400 mb-4">Detection Performance</h3>
            <div className="flex items-center justify-center h-64 text-gray-500 text-sm">
              ML performance metrics are unavailable. Verified labels and predictions are required for precision/recall/F1 calculation.
            </div>
          </Card>
        )}
      </div>

      <Card className="p-5">
        <h3 className="text-sm font-medium text-gray-400 mb-4">Agent Performance</h3>
        {data.agent_performance.length === 0 ? (
          <div className="text-gray-500 text-sm text-center py-8">No agent performance data available</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-700">
                  <th className="px-4 py-2 text-left text-gray-400">Agent</th>
                  <th className="px-4 py-2 text-left text-gray-400">Evaluations</th>
                  <th className="px-4 py-2 text-left text-gray-400">Violations</th>
                  <th className="px-4 py-2 text-left text-gray-400">Avg Risk</th>
                  <th className="px-4 py-2 text-left text-gray-400">Violation Rate</th>
                </tr>
              </thead>
              <tbody>
                {data.agent_performance.map((a) => (
                  <tr key={a.agent_id} className="border-b border-gray-800">
                    <td className="px-4 py-2">{a.agent_name} <span className="text-xs text-gray-500 font-mono">({a.agent_id})</span></td>
                    <td className="px-4 py-2 font-mono">{a.evaluations}</td>
                    <td className="px-4 py-2 font-mono">{a.violations}</td>
                    <td className="px-4 py-2 font-mono">{(a.avg_risk ?? 0).toFixed(1)}</td>
                    <td className="px-4 py-2">
                      <div className="flex items-center gap-2">
                        <div className="flex-1 h-2 bg-gray-700 rounded-full overflow-hidden">
                          <div className="h-full bg-blue-500 rounded-full" style={{ width: `${a.evaluations > 0 ? (a.violations / a.evaluations * 100) : 0}%` }} />
                        </div>
                        <span className="text-xs text-gray-500 w-10 text-right">{a.evaluations > 0 ? (a.violations / a.evaluations * 100).toFixed(0) : 0}%</span>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {perf && (
        <Card className="p-5">
          <h3 className="text-sm font-medium text-gray-400 mb-4">System Performance</h3>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4 text-center">
            <div><div className="text-xs text-gray-500">Avg Latency</div><div className="text-lg font-mono">{(perf.avg_latency_ms ?? 0).toFixed(0)}ms</div></div>
            <div><div className="text-xs text-gray-500">P95 Latency</div><div className="text-lg font-mono">{(perf.p95_latency_ms ?? 0).toFixed(0)}ms</div></div>
            <div><div className="text-xs text-gray-500">P99 Latency</div><div className="text-lg font-mono">{(perf.p99_latency_ms ?? 0).toFixed(0)}ms</div></div>
            <div><div className="text-xs text-gray-500">Throughput</div><div className="text-lg font-mono">{(perf.throughput_eps ?? 0).toFixed(1)} e/s</div></div>
            <div><div className="text-xs text-gray-500">Error Rate</div><div className="text-lg font-mono">{((perf.error_rate ?? 0) * 100).toFixed(2)}%</div></div>
            <div><div className="text-xs text-gray-500">Queue Lag</div><div className="text-lg font-mono">{perf.queue_lag ?? 0}</div></div>
          </div>
        </Card>
      )}
    </div>
  );
}
