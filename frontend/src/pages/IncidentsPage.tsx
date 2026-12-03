import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle } from 'lucide-react';
import { incidentsService } from '../services/incidents';
import { SearchInput } from '../components/common/SearchInput';
import { StatusBadge } from '../components/common/StatusBadge';
import { RiskBadge } from '../components/common/RiskBadge';
import { Card } from '../components/common/Card';
import { Modal } from '../components/common/Modal';
import { Pagination } from '../components/common/Pagination';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { EmptyState } from '../components/common/EmptyState';
import { format } from 'date-fns';
import type { Incident, IncidentHistory } from '../types';

export function IncidentsPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [selectedIncident, setSelectedIncident] = useState<Incident | null>(null);
  const [history, setHistory] = useState<IncidentHistory[]>([]);
  const [resolutionNotes, setResolutionNotes] = useState('');
  const queryClient = useQueryClient();

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['incidents', page, search, severityFilter, statusFilter],
    queryFn: () => incidentsService.list({ page, page_size: 20, search, severity: severityFilter || undefined, status: statusFilter || undefined }),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: { status?: string; resolution_notes?: string } }) => incidentsService.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['incidents'] });
      if (selectedIncident) {
        incidentsService.get(selectedIncident.id).then(setSelectedIncident);
        incidentsService.getHistory(selectedIncident.id).then(setHistory);
      }
    },
  });

  const openDetail = async (incident: Incident) => {
    setSelectedIncident(incident);
    setResolutionNotes('');
    const h = await incidentsService.getHistory(incident.id);
    setHistory(h);
  };

  const handleStatusChange = (newStatus: string) => {
    if (!selectedIncident) return;
    updateMutation.mutate({
      id: selectedIncident.id,
      data: { status: newStatus, resolution_notes: resolutionNotes || undefined },
    });
  };

  if (isLoading) return <LoadingSpinner size="lg" />;
  if (error) return <ErrorMessage message="Failed to load incidents" onRetry={refetch} />;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Incident Center</h1>

      <div className="flex gap-4 flex-wrap">
        <div className="flex-1 min-w-[200px]">
          <SearchInput value={search} onChange={setSearch} placeholder="Search incidents..." />
        </div>
        <select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)} className="px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm focus:outline-none focus:border-blue-500">
          <option value="">All Severities</option>
          <option value="CRITICAL">Critical</option>
          <option value="HIGH">High</option>
          <option value="MEDIUM">Medium</option>
          <option value="LOW">Low</option>
        </select>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm focus:outline-none focus:border-blue-500">
          <option value="">All Statuses</option>
          <option value="OPEN">Open</option>
          <option value="INVESTIGATING">Investigating</option>
          <option value="RESOLVED">Resolved</option>
          <option value="FALSE_POSITIVE">False Positive</option>
        </select>
      </div>

      <Card>
        {!data?.items.length ? (
          <EmptyState title="No incidents found" />
        ) : (
          <>
            <div className="divide-y divide-gray-800">
              {data.items.map((inc) => (
                <div key={inc.id} onClick={() => openDetail(inc)} className="flex items-center gap-4 px-4 py-3 cursor-pointer hover:bg-gray-800/50">
                  <AlertTriangle className={`h-4 w-4 ${inc.severity === 'CRITICAL' ? 'text-red-400' : inc.severity === 'HIGH' ? 'text-orange-400' : 'text-yellow-400'}`} />
                  <div className="flex-1 min-w-0">
                    <div className="text-sm font-medium truncate">{inc.title}</div>
                    <div className="text-xs text-gray-500">{inc.category} - Agent: {inc.agent_id}</div>
                  </div>
                  <RiskBadge level={inc.severity} />
                  <StatusBadge status={inc.status} />
                  <span className="text-xs text-gray-500 whitespace-nowrap">{format(new Date(inc.created_at), 'MMM d, HH:mm')}</span>
                </div>
              ))}
            </div>
            <Pagination page={page} totalPages={data.pages} onPageChange={setPage} />
          </>
        )}
      </Card>

      <Modal isOpen={!!selectedIncident} onClose={() => setSelectedIncident(null)} title="Incident Details" size="xl">
        {selectedIncident && (
          <div className="space-y-4">
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div><span className="text-gray-500">Title:</span> {selectedIncident.title}</div>
              <div><span className="text-gray-500">Status:</span> <StatusBadge status={selectedIncident.status} /></div>
              <div><span className="text-gray-500">Severity:</span> <RiskBadge level={selectedIncident.severity} /></div>
              <div><span className="text-gray-500">Category:</span> {selectedIncident.category}</div>
              <div><span className="text-gray-500">Conversation:</span> <span className="font-mono">{selectedIncident.conversation_id}</span></div>
              <div><span className="text-gray-500">Agent:</span> {selectedIncident.agent_id}</div>
              <div className="col-span-2"><span className="text-gray-500">Description:</span> {selectedIncident.description}</div>
            </div>

            {selectedIncident.status !== 'RESOLVED' && selectedIncident.status !== 'FALSE_POSITIVE' && (
              <div className="border-t border-gray-700 pt-4">
                <h4 className="text-sm font-medium mb-2">Update Status</h4>
                <textarea
                  value={resolutionNotes}
                  onChange={(e) => setResolutionNotes(e.target.value)}
                  placeholder="Add notes..."
                  className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm mb-3 h-20 resize-none focus:outline-none focus:border-blue-500"
                />
                <div className="flex gap-2">
                  {selectedIncident.status === 'OPEN' && (
                    <button onClick={() => handleStatusChange('INVESTIGATING')} className="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 rounded text-sm">
                      Start Investigation
                    </button>
                  )}
                  <button onClick={() => handleStatusChange('RESOLVED')} className="px-3 py-1.5 bg-green-600 hover:bg-green-700 rounded text-sm">
                    Resolve
                  </button>
                  <button onClick={() => handleStatusChange('FALSE_POSITIVE')} className="px-3 py-1.5 bg-gray-600 hover:bg-gray-500 rounded text-sm">
                    Mark False Positive
                  </button>
                </div>
              </div>
            )}

            {history.length > 0 && (
              <div className="border-t border-gray-700 pt-4">
                <h4 className="text-sm font-medium mb-2">Audit History</h4>
                <div className="space-y-2">
                  {history.map((h) => (
                    <div key={h.id} className="text-xs bg-gray-700/30 rounded px-3 py-2">
                      <div className="flex items-center justify-between">
                        <span><StatusBadge status={h.old_status} /> &rarr; <StatusBadge status={h.new_status} /></span>
                        <span className="text-gray-500">{format(new Date(h.created_at), 'MMM d, HH:mm:ss')}</span>
                      </div>
                      {h.notes && <div className="text-gray-400 mt-1">{h.notes}</div>}
                      <div className="text-gray-500 mt-1">By: {h.changed_by}</div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </Modal>
    </div>
  );
}
