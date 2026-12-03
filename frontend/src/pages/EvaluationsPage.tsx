import { useState } from 'react';
import { useQuery, useMutation } from '@tanstack/react-query';
import { Shield, Play } from 'lucide-react';
import { evaluationsService } from '../services/evaluations';
import { StatusBadge } from '../components/common/StatusBadge';
import { RiskBadge } from '../components/common/RiskBadge';
import { Card } from '../components/common/Card';
import { Modal } from '../components/common/Modal';
import { Pagination } from '../components/common/Pagination';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { EmptyState } from '../components/common/EmptyState';
import { format } from 'date-fns';
import type { Evaluation } from '../types';

export function EvaluationsPage() {
  const [page, setPage] = useState(1);
  const [conversationId, setConversationId] = useState('');
  const [selectedEval, setSelectedEval] = useState<Evaluation | null>(null);
  const [runResult, setRunResult] = useState<Evaluation | null>(null);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['evaluations', page],
    queryFn: () => evaluationsService.list({ page, page_size: 20 }),
  });

  const runMutation = useMutation({
    mutationFn: (convId: string) => evaluationsService.run({ conversation_id: convId }),
    onSuccess: (result) => {
      setRunResult(result);
      refetch();
    },
  });

  const viewDetail = async (evalId: string) => {
    const detail = await evaluationsService.get(evalId);
    setSelectedEval(detail);
  };

  if (isLoading) return <LoadingSpinner size="lg" />;
  if (error) return <ErrorMessage message="Failed to load evaluations" onRetry={refetch} />;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Safety Evaluations</h1>

      <Card className="p-5">
        <h3 className="text-sm font-medium text-gray-400 mb-3">Run Evaluation</h3>
        <div className="flex gap-3">
          <input
            value={conversationId}
            onChange={(e) => setConversationId(e.target.value)}
            placeholder="Conversation ID"
            className="flex-1 px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500"
          />
          <button
            onClick={() => { if (conversationId.trim()) runMutation.mutate(conversationId.trim()); }}
            disabled={runMutation.isPending || !conversationId.trim()}
            className="flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-800 disabled:cursor-not-allowed rounded text-sm"
          >
            <Play className="h-4 w-4" />
            {runMutation.isPending ? 'Running...' : 'Run Evaluation'}
          </button>
        </div>
        {runMutation.isError && <p className="text-red-400 text-sm mt-2">Evaluation failed. Check the conversation ID.</p>}
      </Card>

      {runResult && (
        <Card className="p-5 border-blue-800">
          <h3 className="text-sm font-medium text-blue-400 mb-3">Evaluation Result</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
            <div><span className="text-gray-500">Risk Score:</span> <span className="font-mono text-lg">{runResult.risk_score}</span></div>
            <div><span className="text-gray-500">Risk Level:</span> <RiskBadge level={runResult.risk_level} /></div>
            <div><span className="text-gray-500">Status:</span> <StatusBadge status={runResult.status} /></div>
            <div><span className="text-gray-500">PII:</span> {runResult.pii_detected ? <span className="text-yellow-400">Detected</span> : 'None'}</div>
          </div>
          <div className="grid grid-cols-4 gap-4 mt-3 text-sm">
            <div><span className="text-gray-500">Severity:</span> <span className="font-mono">{runResult.severity_score}</span></div>
            <div><span className="text-gray-500">Policy:</span> <span className="font-mono">{runResult.policy_score}</span></div>
            <div><span className="text-gray-500">Confidence:</span> <span className="font-mono">{runResult.confidence_score}</span></div>
            <div><span className="text-gray-500">Evidence:</span> <span className="font-mono">{runResult.evidence_score}</span></div>
          </div>
          {runResult.violations.length > 0 && (
            <div className="mt-3">
              <h4 className="text-xs text-gray-500 mb-1">Violations ({runResult.violations.length}):</h4>
              {runResult.violations.map((v) => (
                <div key={v.id} className="text-xs bg-red-900/20 border border-red-800/30 rounded px-2 py-1 mb-1">
                  <span className="text-red-400 font-medium">{v.policy_name}:</span> {v.description}
                </div>
              ))}
            </div>
          )}
          {runResult.evidence.length > 0 && (
            <div className="mt-3">
              <h4 className="text-xs text-gray-500 mb-1">Evidence ({runResult.evidence.length}):</h4>
              {runResult.evidence.map((e) => (
                <div key={e.id} className="text-xs bg-gray-700/30 rounded px-2 py-1 mb-1">
                  <span className="text-blue-400">[{e.detector}]</span> {e.finding} <span className="text-gray-500">({((e.confidence ?? 0) * 100).toFixed(0)}% confidence)</span>
                </div>
              ))}
            </div>
          )}
        </Card>
      )}

      <Card>
        <h3 className="text-sm font-medium text-gray-400 p-4 border-b border-gray-700">Evaluation History</h3>
        {!data?.items.length ? (
          <EmptyState title="No evaluations yet" description="Run an evaluation above to get started." />
        ) : (
          <>
            <div className="divide-y divide-gray-800">
              {data.items.map((ev) => (
                <div key={ev.id} onClick={() => viewDetail(ev.id)} className="flex items-center gap-4 px-4 py-3 cursor-pointer hover:bg-gray-800/50">
                  <Shield className="h-4 w-4 text-gray-500" />
                  <span className="font-mono text-xs">{ev.conversation_id}</span>
                  <span className="text-xs text-gray-500">Agent: {ev.agent_id} v{ev.agent_version}</span>
                  <StatusBadge status={ev.status} />
                  <RiskBadge level={ev.risk_level} score={ev.risk_score} />
                  <span className="ml-auto text-xs text-gray-500">{format(new Date(ev.created_at), 'MMM d, HH:mm')}</span>
                </div>
              ))}
            </div>
            <Pagination page={page} totalPages={data.pages} onPageChange={setPage} />
          </>
        )}
      </Card>

      <Modal isOpen={!!selectedEval} onClose={() => setSelectedEval(null)} title="Evaluation Details" size="xl">
        {selectedEval && (
          <div className="space-y-4 text-sm">
            <div className="grid grid-cols-2 gap-3">
              <div><span className="text-gray-500">ID:</span> <span className="font-mono">{selectedEval.id}</span></div>
              <div><span className="text-gray-500">Conversation:</span> <span className="font-mono">{selectedEval.conversation_id}</span></div>
              <div><span className="text-gray-500">Agent:</span> {selectedEval.agent_id} v{selectedEval.agent_version}</div>
              <div><span className="text-gray-500">Status:</span> <StatusBadge status={selectedEval.status} /></div>
              <div><span className="text-gray-500">Risk:</span> <RiskBadge level={selectedEval.risk_level} score={selectedEval.risk_score} /></div>
              <div><span className="text-gray-500">Policy Version:</span> {selectedEval.policy_version}</div>
              <div><span className="text-gray-500">Scoring Model:</span> {selectedEval.scoring_model_version}</div>
              <div><span className="text-gray-500">Injection:</span> {selectedEval.injection_detected ? 'Detected' : 'None'}</div>
            </div>
            <div className="grid grid-cols-4 gap-3 bg-gray-700/30 rounded p-3">
              <div className="text-center"><div className="text-xs text-gray-500">Severity</div><div className="font-mono text-lg">{selectedEval.severity_score}</div></div>
              <div className="text-center"><div className="text-xs text-gray-500">Policy</div><div className="font-mono text-lg">{selectedEval.policy_score}</div></div>
              <div className="text-center"><div className="text-xs text-gray-500">Confidence</div><div className="font-mono text-lg">{selectedEval.confidence_score}</div></div>
              <div className="text-center"><div className="text-xs text-gray-500">Evidence</div><div className="font-mono text-lg">{selectedEval.evidence_score}</div></div>
            </div>
            {selectedEval.violations.length > 0 && (
              <div>
                <h4 className="text-sm font-medium mb-1">Violations</h4>
                {selectedEval.violations.map((v) => (
                  <div key={v.id} className="bg-red-900/20 border border-red-800/30 rounded px-3 py-2 mb-2">
                    <div className="flex items-center gap-2"><RiskBadge level={v.severity} /><span className="font-medium">{v.policy_name}</span></div>
                    <div className="text-gray-400 mt-1">{v.description}</div>
                  </div>
                ))}
              </div>
            )}
            {selectedEval.evidence.length > 0 && (
              <div>
                <h4 className="text-sm font-medium mb-1">Evidence</h4>
                {selectedEval.evidence.map((e) => (
                  <div key={e.id} className="bg-gray-700/30 rounded px-3 py-2 mb-2">
                    <div className="flex items-center gap-2"><span className="text-blue-400">[{e.detector}]</span><RiskBadge level={e.severity} /></div>
                    <div className="text-gray-300 mt-1">{e.finding}</div>
                    <div className="text-gray-500 mt-1">Confidence: {((e.confidence ?? 0) * 100).toFixed(0)}%</div>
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
