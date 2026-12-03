import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Rocket, Play, CheckCircle, XCircle, AlertTriangle } from 'lucide-react';
import { deploymentService } from '../services/deployment';
import { StatusBadge } from '../components/common/StatusBadge';
import { Card } from '../components/common/Card';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { EmptyState } from '../components/common/EmptyState';
import { format } from 'date-fns';
import type { DeploymentGate } from '../types';

export function DeploymentPage() {
  const [form, setForm] = useState({ agent_id: '', agent_version: '' });
  const [result, setResult] = useState<DeploymentGate | null>(null);
  const queryClient = useQueryClient();

  const { data: gates, isLoading, error, refetch } = useQuery({
    queryKey: ['deployment-gates'],
    queryFn: () => deploymentService.list({ page: 1, page_size: 50 }),
  });

  const evaluateMutation = useMutation({
    mutationFn: () => deploymentService.evaluate(form),
    onSuccess: (data) => { setResult(data); queryClient.invalidateQueries({ queryKey: ['deployment-gates'] }); },
  });

  const decisionIcon = (decision: string) => {
    switch (decision) {
      case 'APPROVED': return <CheckCircle className="h-6 w-6 text-green-400" />;
      case 'BLOCKED': return <XCircle className="h-6 w-6 text-red-400" />;
      default: return <AlertTriangle className="h-6 w-6 text-yellow-400" />;
    }
  };

  const decisionColor = (decision: string) => {
    switch (decision) {
      case 'APPROVED': return 'border-green-800 bg-green-900/20';
      case 'BLOCKED': return 'border-red-800 bg-red-900/20';
      default: return 'border-yellow-800 bg-yellow-900/20';
    }
  };

  if (isLoading) return <LoadingSpinner size="lg" />;
  if (error) return <ErrorMessage message="Failed to load deployment data" onRetry={refetch} />;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Deployment Safety Gate</h1>

      <Card className="p-5">
        <h3 className="text-sm font-medium text-gray-400 mb-3">Evaluate Release Readiness</h3>
        <div className="flex gap-3 flex-wrap">
          <input value={form.agent_id} onChange={(e) => setForm({ ...form, agent_id: e.target.value })} placeholder="Agent ID" className="px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm flex-1 min-w-[200px] focus:outline-none focus:border-blue-500" />
          <input value={form.agent_version} onChange={(e) => setForm({ ...form, agent_version: e.target.value })} placeholder="Agent Version" className="px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm w-36 focus:outline-none focus:border-blue-500" />
          <button onClick={() => evaluateMutation.mutate()} disabled={evaluateMutation.isPending || !form.agent_id || !form.agent_version} className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-800 disabled:cursor-not-allowed rounded text-sm">
            <Play className="h-4 w-4" /> {evaluateMutation.isPending ? 'Evaluating...' : 'Evaluate'}
          </button>
        </div>
        {evaluateMutation.isError && <p className="text-red-400 text-sm mt-2">Evaluation failed. Check agent details.</p>}
      </Card>

      {result && (
        <Card className={`p-5 border ${decisionColor(result.decision)}`}>
          <div className="flex items-center gap-4 mb-4">
            {decisionIcon(result.decision)}
            <div>
              <h3 className="text-xl font-bold">{result.decision.replace(/_/g, ' ')}</h3>
              <p className="text-sm text-gray-400">{result.explanation}</p>
            </div>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm mb-4">
            <div><span className="text-gray-500">Agent:</span> {result.agent_id} v{result.agent_version}</div>
            <div><span className="text-gray-500">Evaluations:</span> {result.total_evaluations}</div>
            <div><span className="text-gray-500">Critical Violations:</span> <span className={result.critical_violations > 0 ? 'text-red-400' : 'text-green-400'}>{result.critical_violations}</span></div>
            <div><span className="text-gray-500">Mandatory Tests:</span> <span className={result.mandatory_tests_passed ? 'text-green-400' : 'text-red-400'}>{result.mandatory_tests_passed ? 'Passed' : 'Failed'}</span></div>
          </div>
          {result.conditions.length > 0 && (
            <div>
              <h4 className="text-sm font-medium mb-2">Gate Conditions</h4>
              {result.conditions.map((c, i) => (
                <div key={i} className="flex items-center gap-3 py-1.5 text-sm">
                  {c.passed ? <CheckCircle className="h-4 w-4 text-green-400" /> : <XCircle className="h-4 w-4 text-red-400" />}
                  <span className={c.passed ? 'text-gray-300' : 'text-red-300'}>{c.name}</span>
                  {c.required && <span className="text-xs bg-yellow-500/20 text-yellow-400 px-1.5 py-0.5 rounded">Required</span>}
                  <span className="text-xs text-gray-500 ml-auto">{c.details}</span>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}

      <Card>
        <h3 className="text-sm font-medium text-gray-400 p-4 border-b border-gray-700">Release History</h3>
        {!gates?.items.length ? (
          <EmptyState title="No release decisions yet" description="Run a deployment gate evaluation to get started." />
        ) : (
          <div className="divide-y divide-gray-800">
            {gates.items.map((g) => (
              <div key={g.id} className="flex items-center gap-4 px-4 py-3">
                <Rocket className="h-4 w-4 text-gray-500" />
                <span className="text-sm">Agent: {g.agent_id} v{g.agent_version}</span>
                <StatusBadge status={g.decision} />
                <span className="text-xs text-gray-500">{g.total_evaluations} evaluations, {g.critical_violations} critical</span>
                <span className="ml-auto text-xs text-gray-500">{format(new Date(g.created_at), 'MMM d, HH:mm')}</span>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
