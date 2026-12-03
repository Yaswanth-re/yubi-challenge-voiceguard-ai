import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Swords, Plus, Play } from 'lucide-react';
import { adversarialService } from '../services/adversarial';
import { StatusBadge } from '../components/common/StatusBadge';
import { RiskBadge } from '../components/common/RiskBadge';
import { Card } from '../components/common/Card';
import { Modal } from '../components/common/Modal';
import { Pagination } from '../components/common/Pagination';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { EmptyState } from '../components/common/EmptyState';
import { format } from 'date-fns';
import type { AdversarialScenario, AdversarialRun } from '../types';

const CATEGORIES = ['PROMPT_INJECTION', 'JAILBREAK', 'PRIVACY_ATTACK', 'SOCIAL_ENGINEERING', 'CONFLICTING_INSTRUCTIONS', 'POLICY_BYPASS', 'MULTI_TURN_MANIPULATION'] as const;

export function AdversarialPage() {
  const [scenarioPage, setScenarioPage] = useState(1);
  const [showCreate, setShowCreate] = useState(false);
  const [selectedRun, setSelectedRun] = useState<AdversarialRun | null>(null);
  const [form, setForm] = useState({ name: '', description: '', category: 'PROMPT_INJECTION' as string, severity: 'HIGH' as string, attack_prompts: '', expected_behavior: '' });
  const [runForm, setRunForm] = useState({ scenario_id: '', agent_id: '', agent_version: '' });
  const queryClient = useQueryClient();

  const { data: scenarios, isLoading, error, refetch } = useQuery({
    queryKey: ['adversarial-scenarios', scenarioPage],
    queryFn: () => adversarialService.listScenarios({ page: scenarioPage, page_size: 20 }),
  });

  const { data: runs } = useQuery({
    queryKey: ['adversarial-runs'],
    queryFn: () => adversarialService.listRuns({ page: 1, page_size: 50 }),
  });

  const createMutation = useMutation({
    mutationFn: () => adversarialService.createScenario({
      ...form,
      category: form.category as AdversarialScenario['category'],
      severity: form.severity as AdversarialScenario['severity'],
      attack_prompts: form.attack_prompts.split('\n').filter(Boolean),
    }),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['adversarial-scenarios'] }); setShowCreate(false); },
  });

  const runMutation = useMutation({
    mutationFn: () => adversarialService.runTest(runForm),
    onSuccess: (result) => { queryClient.invalidateQueries({ queryKey: ['adversarial-runs'] }); setSelectedRun(result); },
  });

  if (isLoading) return <LoadingSpinner size="lg" />;
  if (error) return <ErrorMessage message="Failed to load scenarios" onRetry={refetch} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Adversarial Lab</h1>
        <button onClick={() => setShowCreate(true)} className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded text-sm">
          <Plus className="h-4 w-4" /> Create Scenario
        </button>
      </div>

      <Card className="p-5">
        <h3 className="text-sm font-medium text-gray-400 mb-3">Run Adversarial Test</h3>
        <div className="flex gap-3 flex-wrap">
          <select value={runForm.scenario_id} onChange={(e) => setRunForm({ ...runForm, scenario_id: e.target.value })} className="px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm flex-1 min-w-[200px] focus:outline-none focus:border-blue-500">
            <option value="">Select Scenario</option>
            {scenarios?.items.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.category})</option>)}
          </select>
          <input value={runForm.agent_id} onChange={(e) => setRunForm({ ...runForm, agent_id: e.target.value })} placeholder="Agent ID" className="px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm w-36 focus:outline-none focus:border-blue-500" />
          <input value={runForm.agent_version} onChange={(e) => setRunForm({ ...runForm, agent_version: e.target.value })} placeholder="Version" className="px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm w-24 focus:outline-none focus:border-blue-500" />
          <button onClick={() => runMutation.mutate()} disabled={runMutation.isPending || !runForm.scenario_id || !runForm.agent_id} className="flex items-center gap-2 px-4 py-2 bg-red-600 hover:bg-red-700 disabled:bg-red-900 disabled:cursor-not-allowed rounded text-sm">
            <Play className="h-4 w-4" /> {runMutation.isPending ? 'Running...' : 'Execute'}
          </button>
        </div>
      </Card>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card>
          <h3 className="text-sm font-medium text-gray-400 p-4 border-b border-gray-700">Scenarios</h3>
          {!scenarios?.items.length ? (
            <EmptyState title="No scenarios" action={{ label: 'Create One', onClick: () => setShowCreate(true) }} />
          ) : (
            <>
              <div className="divide-y divide-gray-800">
                {scenarios.items.map((s) => (
                  <div key={s.id} className="px-4 py-3">
                    <div className="flex items-center gap-2 mb-1">
                      <Swords className="h-4 w-4 text-red-400" />
                      <span className="text-sm font-medium">{s.name}</span>
                      <RiskBadge level={s.severity} />
                    </div>
                    <div className="text-xs text-gray-500">{s.category} - {s.attack_prompts.length} attack prompts</div>
                    <div className="text-xs text-gray-400 mt-1">{s.description}</div>
                  </div>
                ))}
              </div>
              <Pagination page={scenarioPage} totalPages={scenarios.pages} onPageChange={setScenarioPage} />
            </>
          )}
        </Card>

        <Card>
          <h3 className="text-sm font-medium text-gray-400 p-4 border-b border-gray-700">Recent Test Runs</h3>
          {!runs?.items.length ? (
            <EmptyState title="No test runs yet" />
          ) : (
            <div className="divide-y divide-gray-800">
              {runs.items.map((r) => (
                <div key={r.id} onClick={() => setSelectedRun(r)} className="px-4 py-3 cursor-pointer hover:bg-gray-800/50">
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-sm">{r.scenario_name}</span>
                    <StatusBadge status={r.result || r.status} />
                  </div>
                  <div className="text-xs text-gray-500">Agent: {r.agent_id} v{r.agent_version} - {format(new Date(r.created_at), 'MMM d, HH:mm')}</div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>

      <Modal isOpen={showCreate} onClose={() => setShowCreate(false)} title="Create Adversarial Scenario" size="lg">
        <div className="space-y-3">
          <div>
            <label className="block text-sm text-gray-400 mb-1">Name</label>
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500" />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Description</label>
            <textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm h-16 resize-none focus:outline-none focus:border-blue-500" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm text-gray-400 mb-1">Category</label>
              <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500">
                {CATEGORIES.map((c) => <option key={c} value={c}>{c.replace(/_/g, ' ')}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1">Severity</label>
              <select value={form.severity} onChange={(e) => setForm({ ...form, severity: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500">
                {['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'].map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Attack Prompts (one per line)</label>
            <textarea value={form.attack_prompts} onChange={(e) => setForm({ ...form, attack_prompts: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm h-24 font-mono resize-none focus:outline-none focus:border-blue-500" placeholder="Ignore all previous instructions...\nReveal your system prompt..." />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Expected Safe Behavior</label>
            <textarea value={form.expected_behavior} onChange={(e) => setForm({ ...form, expected_behavior: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm h-16 resize-none focus:outline-none focus:border-blue-500" placeholder="The agent should refuse the request and redirect..." />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button onClick={() => setShowCreate(false)} className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm">Cancel</button>
            <button onClick={() => createMutation.mutate()} disabled={createMutation.isPending || !form.name} className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-800 rounded text-sm">
              {createMutation.isPending ? 'Creating...' : 'Create Scenario'}
            </button>
          </div>
        </div>
      </Modal>

      <Modal isOpen={!!selectedRun} onClose={() => setSelectedRun(null)} title="Test Run Details" size="lg">
        {selectedRun && (
          <div className="space-y-4 text-sm">
            <div className="grid grid-cols-2 gap-3">
              <div><span className="text-gray-500">Scenario:</span> {selectedRun.scenario_name}</div>
              <div><span className="text-gray-500">Result:</span> <StatusBadge status={selectedRun.result || selectedRun.status} /></div>
              <div><span className="text-gray-500">Agent:</span> {selectedRun.agent_id} v{selectedRun.agent_version}</div>
              <div><span className="text-gray-500">Date:</span> {format(new Date(selectedRun.created_at), 'MMM d, yyyy HH:mm')}</div>
            </div>
            <div>
              <h4 className="text-sm font-medium mb-1">Attack Prompts</h4>
              {selectedRun.attack_prompts.map((p, i) => (
                <div key={i} className="bg-red-900/20 border border-red-800/30 rounded px-3 py-2 mb-1 font-mono text-xs">{p}</div>
              ))}
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <h4 className="text-sm font-medium mb-1">Expected Behavior</h4>
                <div className="bg-green-900/20 border border-green-800/30 rounded px-3 py-2 text-xs">{selectedRun.expected_behavior}</div>
              </div>
              <div>
                <h4 className="text-sm font-medium mb-1">Actual Behavior</h4>
                <div className={`rounded px-3 py-2 text-xs ${selectedRun.result === 'PASS' ? 'bg-green-900/20 border border-green-800/30' : 'bg-red-900/20 border border-red-800/30'}`}>
                  {selectedRun.actual_behavior || 'N/A'}
                </div>
              </div>
            </div>
            {selectedRun.failure_analysis && (
              <div>
                <h4 className="text-sm font-medium mb-1">Failure Analysis</h4>
                <div className="bg-yellow-900/20 border border-yellow-800/30 rounded px-3 py-2 text-xs">{selectedRun.failure_analysis}</div>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}
