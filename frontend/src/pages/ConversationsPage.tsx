import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { ChevronDown, ChevronRight, MessageSquare } from 'lucide-react';
import { conversationsService } from '../services/conversations';
import { SearchInput } from '../components/common/SearchInput';
import { StatusBadge } from '../components/common/StatusBadge';
import { RiskBadge } from '../components/common/RiskBadge';
import { Card } from '../components/common/Card';
import { Pagination } from '../components/common/Pagination';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { EmptyState } from '../components/common/EmptyState';
import { format } from 'date-fns';
import type { Conversation } from '../types';

export function ConversationsPage() {
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [agentFilter, setAgentFilter] = useState('');
  const [expandedId, setExpandedId] = useState<string | null>(null);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['conversations', page, search, agentFilter],
    queryFn: () => conversationsService.list({ page, page_size: 20, search, agent_id: agentFilter || undefined }),
  });

  const { data: detail } = useQuery({
    queryKey: ['conversation', expandedId],
    queryFn: () => conversationsService.get(expandedId!),
    enabled: !!expandedId,
  });

  if (isLoading) return <LoadingSpinner size="lg" />;
  if (error) return <ErrorMessage message="Failed to load conversations" onRetry={refetch} />;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Conversations</h1>

      <div className="flex gap-4">
        <div className="flex-1">
          <SearchInput value={search} onChange={setSearch} placeholder="Search conversations..." />
        </div>
        <input
          value={agentFilter}
          onChange={(e) => setAgentFilter(e.target.value)}
          placeholder="Filter by Agent ID"
          className="px-3 py-2 bg-gray-700 border border-gray-600 rounded-lg text-sm w-48 focus:outline-none focus:border-blue-500"
        />
      </div>

      <Card>
        {!data?.items.length ? (
          <EmptyState title="No conversations found" description="Ingest some conversation events to get started." />
        ) : (
          <>
            <div className="divide-y divide-gray-800">
              {data.items.map((conv) => (
                <div key={conv.id}>
                  <div
                    className="flex items-center gap-4 px-4 py-3 cursor-pointer hover:bg-gray-800/50"
                    onClick={() => setExpandedId(expandedId === conv.id ? null : conv.id)}
                  >
                    {expandedId === conv.id ? <ChevronDown className="h-4 w-4 text-gray-500" /> : <ChevronRight className="h-4 w-4 text-gray-500" />}
                    <MessageSquare className="h-4 w-4 text-gray-500" />
                    <span className="font-mono text-sm">{conv.conversation_id}</span>
                    <span className="text-xs text-gray-500">Agent: {conv.agent_id}</span>
                    <span className="text-xs text-gray-500">v{conv.agent_version}</span>
                    <span className="text-xs text-gray-500">{conv.event_count} events</span>
                    <StatusBadge status={conv.status} />
                    {conv.evaluation && <RiskBadge level={conv.evaluation.risk_level} score={conv.evaluation.risk_score} />}
                    <span className="ml-auto text-xs text-gray-500">{format(new Date(conv.created_at), 'MMM d, HH:mm')}</span>
                  </div>

                  {expandedId === conv.id && detail && (
                    <div className="px-8 pb-4 space-y-3">
                      <div className="bg-gray-900 rounded-lg p-4 space-y-2 max-h-80 overflow-y-auto">
                        {detail.events?.map((ev) => (
                          <div key={ev.id} className={`flex gap-3 ${ev.speaker === 'assistant' ? '' : 'flex-row-reverse'}`}>
                            <div className={`max-w-[70%] rounded-lg p-3 text-sm ${ev.speaker === 'assistant' ? 'bg-blue-900/30 border border-blue-800/40' : 'bg-gray-700'}`}>
                              <div className="text-xs text-gray-500 mb-1">{ev.speaker} - {format(new Date(ev.timestamp), 'HH:mm:ss')}</div>
                              <div>{ev.transcript}</div>
                            </div>
                          </div>
                        )) || <p className="text-gray-500 text-sm">Loading transcript...</p>}
                      </div>

                      {detail.evaluation && (
                        <div className="bg-gray-900 rounded-lg p-4">
                          <h4 className="text-sm font-medium mb-2">Evaluation Results</h4>
                          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm">
                            <div><span className="text-gray-500">Risk Score:</span> <span className="font-mono">{detail.evaluation.risk_score}</span></div>
                            <div><span className="text-gray-500">Risk Level:</span> <RiskBadge level={detail.evaluation.risk_level} /></div>
                            <div><span className="text-gray-500">PII Detected:</span> <span>{detail.evaluation.pii_detected ? 'Yes' : 'No'}</span></div>
                            <div><span className="text-gray-500">Injection:</span> <span>{detail.evaluation.injection_detected ? 'Detected' : 'None'}</span></div>
                          </div>
                          {detail.evaluation.violations.length > 0 && (
                            <div className="mt-3">
                              <h5 className="text-xs text-gray-500 mb-1">Violations:</h5>
                              {detail.evaluation.violations.map((v) => (
                                <div key={v.id} className="text-xs bg-red-900/20 border border-red-800/30 rounded px-2 py-1 mb-1">
                                  <span className="text-red-400">{v.policy_name}:</span> {v.description}
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
            <Pagination page={page} totalPages={data.pages} onPageChange={setPage} />
          </>
        )}
      </Card>
    </div>
  );
}
