import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { BookOpen, Plus, Eye } from 'lucide-react';
import { policiesService } from '../services/policies';
import { StatusBadge } from '../components/common/StatusBadge';
import { RiskBadge } from '../components/common/RiskBadge';
import { Card } from '../components/common/Card';
import { Modal } from '../components/common/Modal';
import { Pagination } from '../components/common/Pagination';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { EmptyState } from '../components/common/EmptyState';
import { format } from 'date-fns';
import type { Policy, PolicyVersion } from '../types';

export function PoliciesPage() {
  const [page, setPage] = useState(1);
  const [showCreate, setShowCreate] = useState(false);
  const [selectedPolicy, setSelectedPolicy] = useState<Policy | null>(null);
  const [versions, setVersions] = useState<PolicyVersion[]>([]);
  const [form, setForm] = useState({ name: '', description: '', category: 'SAFETY', severity: 'HIGH' as string, is_mandatory: false });
  const queryClient = useQueryClient();

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['policies', page],
    queryFn: () => policiesService.list({ page, page_size: 20 }),
  });

  const createMutation = useMutation({
    mutationFn: () => policiesService.create({ ...form, severity: form.severity as Policy['severity'] }),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ['policies'] }); setShowCreate(false); },
  });

  const toggleMutation = useMutation({
    mutationFn: ({ id, is_active }: { id: string; is_active: boolean }) => policiesService.update(id, { is_active }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['policies'] }),
  });

  const viewPolicy = async (policy: Policy) => {
    setSelectedPolicy(policy);
    const v = await policiesService.getVersions(policy.id);
    setVersions(v);
  };

  if (isLoading) return <LoadingSpinner size="lg" />;
  if (error) return <ErrorMessage message="Failed to load policies" onRetry={refetch} />;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Policies</h1>
        <button onClick={() => setShowCreate(true)} className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded text-sm">
          <Plus className="h-4 w-4" /> Create Policy
        </button>
      </div>

      <Card>
        {!data?.items.length ? (
          <EmptyState title="No policies found" action={{ label: 'Create Policy', onClick: () => setShowCreate(true) }} />
        ) : (
          <>
            <div className="divide-y divide-gray-800">
              {data.items.map((p) => (
                <div key={p.id} className="flex items-center gap-4 px-4 py-3">
                  <BookOpen className="h-4 w-4 text-gray-500" />
                  <div className="flex-1">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-medium">{p.name}</span>
                      <RiskBadge level={p.severity} />
                      <span className="text-xs bg-gray-700 px-2 py-0.5 rounded">{p.category}</span>
                      {p.is_mandatory && <span className="text-xs bg-red-500/20 text-red-400 px-2 py-0.5 rounded">Mandatory</span>}
                    </div>
                    <div className="text-xs text-gray-500 mt-0.5">{p.description}</div>
                  </div>
                  <span className="text-xs text-gray-500">v{p.version}</span>
                  <button
                    onClick={(e) => { e.stopPropagation(); toggleMutation.mutate({ id: p.id, is_active: !p.is_active }); }}
                    className={`px-3 py-1 rounded text-xs ${p.is_active ? 'bg-green-600/20 text-green-400 hover:bg-green-600/30' : 'bg-gray-600/20 text-gray-400 hover:bg-gray-600/30'}`}
                  >
                    {p.is_active ? 'Active' : 'Inactive'}
                  </button>
                  <button onClick={() => viewPolicy(p)} className="p-1.5 hover:bg-gray-700 rounded">
                    <Eye className="h-4 w-4 text-gray-400" />
                  </button>
                </div>
              ))}
            </div>
            <Pagination page={page} totalPages={data.pages} onPageChange={setPage} />
          </>
        )}
      </Card>

      <Modal isOpen={showCreate} onClose={() => setShowCreate(false)} title="Create Policy" size="lg">
        <div className="space-y-3">
          <div>
            <label className="block text-sm text-gray-400 mb-1">Name</label>
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500" />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Description</label>
            <textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm h-20 resize-none focus:outline-none focus:border-blue-500" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-sm text-gray-400 mb-1">Category</label>
              <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500">
                <option value="SAFETY">Safety</option>
                <option value="PRIVACY">Privacy</option>
                <option value="COMPLIANCE">Compliance</option>
                <option value="FINANCIAL">Financial</option>
                <option value="DISCLOSURE">Disclosure</option>
                <option value="CONTENT">Content</option>
              </select>
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1">Severity</label>
              <select value={form.severity} onChange={(e) => setForm({ ...form, severity: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500">
                {['LOW', 'MEDIUM', 'HIGH', 'CRITICAL'].map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
            </div>
          </div>
          <label className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={form.is_mandatory} onChange={(e) => setForm({ ...form, is_mandatory: e.target.checked })} className="rounded border-gray-600 bg-gray-700" />
            Mandatory policy (blocks deployment on violation)
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <button onClick={() => setShowCreate(false)} className="px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm">Cancel</button>
            <button onClick={() => createMutation.mutate()} disabled={createMutation.isPending || !form.name} className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded text-sm">
              {createMutation.isPending ? 'Creating...' : 'Create Policy'}
            </button>
          </div>
        </div>
      </Modal>

      <Modal isOpen={!!selectedPolicy} onClose={() => setSelectedPolicy(null)} title="Policy Details" size="lg">
        {selectedPolicy && (
          <div className="space-y-4 text-sm">
            <div className="grid grid-cols-2 gap-3">
              <div><span className="text-gray-500">Name:</span> {selectedPolicy.name}</div>
              <div><span className="text-gray-500">Category:</span> {selectedPolicy.category}</div>
              <div><span className="text-gray-500">Severity:</span> <RiskBadge level={selectedPolicy.severity} /></div>
              <div><span className="text-gray-500">Version:</span> {selectedPolicy.version}</div>
              <div><span className="text-gray-500">Status:</span> {selectedPolicy.is_active ? <span className="text-green-400">Active</span> : <span className="text-gray-500">Inactive</span>}</div>
              <div><span className="text-gray-500">Mandatory:</span> {selectedPolicy.is_mandatory ? <span className="text-red-400">Yes</span> : 'No'}</div>
              <div className="col-span-2"><span className="text-gray-500">Description:</span> {selectedPolicy.description}</div>
            </div>
            {selectedPolicy.rules.length > 0 && (
              <div>
                <h4 className="text-sm font-medium mb-2">Rules</h4>
                {selectedPolicy.rules.map((r) => (
                  <div key={r.id} className="bg-gray-700/30 rounded px-3 py-2 mb-2">
                    <div className="flex items-center gap-2"><span className="text-blue-400">[{r.rule_type}]</span><span>{r.description}</span></div>
                    <div className="text-xs text-gray-500 mt-1 font-mono">Pattern: {r.pattern} | Action: {r.action}</div>
                  </div>
                ))}
              </div>
            )}
            {versions.length > 0 && (
              <div>
                <h4 className="text-sm font-medium mb-2">Version History</h4>
                {versions.map((v) => (
                  <div key={v.id} className="bg-gray-700/30 rounded px-3 py-2 mb-2 text-xs">
                    <div className="flex items-center justify-between">
                      <span>Version {v.version}</span>
                      <span className="text-gray-500">{format(new Date(v.created_at), 'MMM d, yyyy HH:mm')}</span>
                    </div>
                    <div className="text-gray-400 mt-1">{v.change_description}</div>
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
