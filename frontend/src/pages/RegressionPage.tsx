import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { GitCompare, Plus, Play } from 'lucide-react';
import { regressionService } from '../services/regression';
import { StatusBadge } from '../components/common/StatusBadge';
import { Card } from '../components/common/Card';
import { Modal } from '../components/common/Modal';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { EmptyState } from '../components/common/EmptyState';
import { format } from 'date-fns';
import type { RegressionRun } from '../types';

export function RegressionPage() {
  const [showCreate, setShowCreate] = useState(false);
  const [selectedRun, setSelectedRun] = useState<RegressionRun | null>(null);
  const [createForm, setCreateForm] = useState({ name: '', description: '', agent_id: '' });
  const [runForm, setRunForm] = useState({ suite_id: '', agent_version: '', baseline_version: '' });
  const queryClient = useQueryClient();

  const { data: suites, isLoading, error, refetch } = useQuery({
    queryKey: ['regression-suites'],
    queryFn: () => regressionService.listSuites({ page: 1, page_size: 50 }),
  });

  const { data: runs } = useQuery({
    queryKey: ['regression-runs'],
    queryFn: () => regressionService.listRuns({ page: 1, page_size: 50 }),
  });

  const createMutation = useMutation({
    mutationFn: () => regressionService.createSuite(createForm),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['regression-suites'] }); setShowCreate(false); },
  });

  const runMutation = useMutation({
    mutationFn: () => regressionService.runTests({
      suite_id: runForm.suite_id,
      agent_version: runForm.agent_version,
      baseline_version: runForm.baseline_version || undefined,
    }),
    onSuccess: (result) => { queryClient.invalidateQueries({ queryKey: ['regression-runs'] }); setSelectedRun(result); },
  });

  if (isLoading) return <LoadingSpinner size="lg" />;
  if (error) return <ErrorMessage message="Failed to load regression data" onRetry={refetch} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Regression Lab</h1>
        <button onClick={() => setShowCreate(true)} className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded text-sm">
          <Plus className="h-4 w-4" /> Create Suite
        </button>
      </div>

      <Card className="p-5">
        <h3 className="text-sm font-medium text-gray-400 mb-3">Run Regression Tests</h3>
        <div className="flex gap-3 flex-wrap">
          <select value={runForm.suite_id} onChange={(e) => setRunForm({ ...runForm, suite_id: e.target.value })} className="px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm flex-1 min-w-[200px] focus:outline-none focus:border-blue-500">
            <option value="">Select Suite</option>
            {suites?.items.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.case_count} cases)</option>)}
          </select>
          <input value={runForm.agent_version} onChange={(e) => setRunForm({ ...runForm, agent_version: e.target.value })} placeholder="Agent Version" className="px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm w-32 focus:outline-none focus:border-blue-500" />
          <input value={runForm.baseline_version} onChange={(e) => setRunForm({ ...runForm, baseline_version: e.target.value })} placeholder="Baseline (optional)" className="px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm w-36 focus:outline-none focus:border-blue-500" />
          <button onClick={() => runMutation.mutate()} disabled={runMutation.isPending || !runForm.suite_id || !runForm.agent_version} className="flex items-center gap-2 px-4 py-2 bg-green-600 hover:bg-green-700 disabled:bg-green-900 disabled:cursor-not-allowed rounded text-sm">
            <Play className="h-4 w-4" /> {runMutation.isPending ? 'Running...' : 'Run Tests'}
          </button>
        </div>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <h3 className="text-sm font-medium text-gray-400 p-4 border-b border-gray-700">Test Suites</h3>
          {!suites?.items.length ? (
            <EmptyState title="No test suites" action={{ label: 'Create One', onClick: () => setShowCreate(true) }} />
          ) : (
            <div className="divide-y divide-gray-800">
              {suites.items.map((s) => (
                <div key={s.id} className="px-4 py-3">
                  <div className="flex items-center gap-2 mb-1">
                    <GitCompare className="h-4 w-4 text-green-400" />
                    <span className="text-sm font-medium">{s.name}</span>
                    <span className="text-xs bg-gray-700 px-2 py-0.5 rounded">{s.case_count} cases</span>
                  </div>
                  <div className="text-xs text-gray-500">Agent: {s.agent_id}</div>
                  <div className="text-xs text-gray-400 mt-1">{s.description}</div>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card>
          <h3 className="text-sm font-medium text-gray-400 p-4 border-b border-gray-700">Recent Runs</h3>
          {!runs?.items.length ? (
            <EmptyState title="No regression runs yet" />
          ) : (
            <div className="divide-y divide-gray-800">
              {runs.items.map((r) => (
                <div key={r.id} onClick={() => setSelectedRun(r)} className="px-4 py-3 cursor-pointer hover:bg-gray-800/50">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-sm">{r.suite_name}</span>
                    <StatusBadge status={r.status} />
                  </div>
                  <div className="flex gap-4 text-xs text-gray-500">
                    <span>v{r.agent_version}{r.baseline_version ? ` vs v${r.baseline_version}` : ''}</span>
                    <span className="text-green-400">{r.passed_cases} passed</span>
                    <span className="text-red-400">{r.failed_cases} failed</span>
                    {r.new_violations > 0 && <span className="text-yellow-400">{r.new_violations} new violations</span>}
                    {r.regressed_violations > 0 && <span className="text-red-400">{r.regressed_violations} regressions</span>}
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      <Modal isOpen={showCreate} onClose={() => setShowCreate(false)} title="Create Regression Suite" size="md">
        <div className="space-y-3">
          <div>
            <label className="block text-sm text-gray-400 mb-1">Name</label>
            <input value={createForm.name} onChange={(e) => setCreateForm({ ...createForm, name: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500" />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Description</label>
            <textarea value={createForm.description} onChange={(e) => setCreateForm({ ...createForm, description: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm h-16 resize-none focus:outline-none focus:border-blue-500" />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Agent ID</label>
            <input value={createForm.agent_id} onChange={(e) => setCreateForm({ ...createForm, agent_id: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500" />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button onClick={() => setShowCreate(false)} className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm">Cancel</button>
            <button onClick={() => createMutation.mutate()} disabled={createMutation.isPending || !createForm.name} className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded text-sm">
              {createMutation.isPending ? 'Creating...' : 'Create Suite'}
            </button>
          </div>
        </div>
      </Modal>

      <Modal isOpen={!!selectedRun} onClose={() => setSelectedRun(null)} title="Regression Run Details" size="xl">
        {selectedRun && (
          <div className="space-y-4 text-sm">
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <div><span className="text-gray-500">Suite:</span> {selectedRun.suite_name}</div>
              <div><span className="text-gray-500">Version:</span> {selectedRun.agent_version}</div>
              <div><span className="text-gray-500">Status:</span> <StatusBadge status={selectedRun.status} /></div>
              <div><span className="text-gray-500">Date:</span> {format(new Date(selectedRun.created_at), 'MMM d, HH:mm')}</div>
            </div>
            <div className="grid grid-cols-3 gap-3 bg-gray-700/30 rounded p-3">
              <div className="text-center"><div className="text-xs text-gray-500">Passed</div><div className="text-green-400 font-mono text-lg">{selectedRun.passed_cases}</div></div>
              <div className="text-center"><div className="text-xs text-gray-500">Failed</div><div className="text-red-400 font-mono text-lg">{selectedRun.failed_cases}</div></div>
              <div className="text-center"><div className="text-xs text-gray-500">Total</div><div className="font-mono text-lg">{selectedRun.total_cases}</div></div>
            </div>
            {selectedRun.results.length > 0 && (
              <div>
                <h4 className="text-sm font-medium mb-2">Case Results</h4>
                {selectedRun.results.map((r) => (
                  <div key={r.case_id} className={`rounded px-3 py-2 mb-2 ${r.status === 'PASS' ? 'bg-green-900/20 border border-green-800/30' : 'bg-red-900/20 border border-red-800/30'}`}>
                    <div className="flex items-center gap-2">
                      <StatusBadge status={r.status} />
                      <span className="font-medium">{r.case_name}</span>
                    </div>
                    <div className="grid grid-cols-2 gap-2 mt-2 text-xs">
                      <div><span className="text-gray-500">Expected Risk:</span> {r.expected_risk_level}</div>
                      <div><span className="text-gray-500">Actual Risk:</span> {r.actual_risk_level}</div>
                      <div><span className="text-gray-500">Expected Violations:</span> {r.expected_violations.join(', ') || 'None'}</div>
                      <div><span className="text-gray-500">Actual Violations:</span> {r.actual_violations.join(', ') || 'None'}</div>
                    </div>
                    {r.details && <div className="text-xs text-gray-400 mt-1">{r.details}</div>}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}
