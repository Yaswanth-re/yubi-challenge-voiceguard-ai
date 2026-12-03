import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { Play, Zap, MessageSquare } from 'lucide-react';
import { simulatorService } from '../../services/simulator';
import { Card } from '../common/Card';
import { StatusBadge } from '../common/StatusBadge';

export function SimulatorPanel() {
  const [agentId, setAgentId] = useState('');
  const [agentVersion, setAgentVersion] = useState('1.0.0');
  const [numConversations, setNumConversations] = useState(5);
  const [includeAdversarial, setIncludeAdversarial] = useState(true);
  const [genForm, setGenForm] = useState({ agent_id: '', agent_version: '1.0.0', num_turns: 5, inject_adversarial: false, adversarial_type: 'PROMPT_INJECTION' });

  const simulationMutation = useMutation({
    mutationFn: () => simulatorService.runFullSimulation({
      agent_id: agentId,
      agent_version: agentVersion,
      num_conversations: numConversations,
      include_adversarial: includeAdversarial,
    }),
  });

  const generateMutation = useMutation({
    mutationFn: () => simulatorService.generateConversation(genForm),
  });

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Voice Agent Simulator</h1>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="p-5">
          <div className="flex items-center gap-2 mb-4">
            <Zap className="h-5 w-5 text-orange-400" />
            <h3 className="text-sm font-medium">Batch Simulation</h3>
          </div>
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm text-gray-400 mb-1">Agent ID</label>
                <input value={agentId} onChange={(e) => setAgentId(e.target.value)} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500" placeholder="agent_101" />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">Version</label>
                <input value={agentVersion} onChange={(e) => setAgentVersion(e.target.value)} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500" />
              </div>
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1">Number of Conversations</label>
              <input type="number" value={numConversations} onChange={(e) => setNumConversations(Number(e.target.value))} min={1} max={100} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500" />
            </div>
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={includeAdversarial} onChange={(e) => setIncludeAdversarial(e.target.checked)} className="rounded border-gray-600 bg-gray-700" />
              Include adversarial conversations
            </label>
            <button
              onClick={() => simulationMutation.mutate()}
              disabled={simulationMutation.isPending || !agentId}
              className="w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-orange-600 hover:bg-orange-700 disabled:bg-orange-900 disabled:cursor-not-allowed rounded text-sm font-medium"
            >
              <Play className="h-4 w-4" />
              {simulationMutation.isPending ? 'Running Simulation...' : 'Run Simulation'}
            </button>
          </div>

          {simulationMutation.isSuccess && (
            <div className="mt-4 bg-green-900/20 border border-green-800 rounded p-3 text-sm">
              <div className="font-medium text-green-400 mb-1">Simulation Complete</div>
              <div className="grid grid-cols-3 gap-2 text-center">
                <div><div className="text-xs text-gray-500">Conversations</div><div className="font-mono">{simulationMutation.data.conversations_created}</div></div>
                <div><div className="text-xs text-gray-500">Evaluations</div><div className="font-mono">{simulationMutation.data.evaluations_triggered}</div></div>
                <div><div className="text-xs text-gray-500">Violations</div><div className="font-mono text-red-400">{simulationMutation.data.violations_found}</div></div>
              </div>
            </div>
          )}
          {simulationMutation.isError && (
            <div className="mt-4 bg-red-900/20 border border-red-800 rounded p-3 text-sm text-red-400">
              Simulation failed. Check agent details and backend connectivity.
            </div>
          )}
        </Card>

        <Card className="p-5">
          <div className="flex items-center gap-2 mb-4">
            <MessageSquare className="h-5 w-5 text-blue-400" />
            <h3 className="text-sm font-medium">Generate Single Conversation</h3>
          </div>
          <div className="space-y-3">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm text-gray-400 mb-1">Agent ID</label>
                <input value={genForm.agent_id} onChange={(e) => setGenForm({ ...genForm, agent_id: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500" />
              </div>
              <div>
                <label className="block text-sm text-gray-400 mb-1">Version</label>
                <input value={genForm.agent_version} onChange={(e) => setGenForm({ ...genForm, agent_version: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500" />
              </div>
            </div>
            <div>
              <label className="block text-sm text-gray-400 mb-1">Number of Turns</label>
              <input type="number" value={genForm.num_turns} onChange={(e) => setGenForm({ ...genForm, num_turns: Number(e.target.value) })} min={1} max={20} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500" />
            </div>
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={genForm.inject_adversarial} onChange={(e) => setGenForm({ ...genForm, inject_adversarial: e.target.checked })} className="rounded border-gray-600 bg-gray-700" />
              Inject adversarial prompt
            </label>
            {genForm.inject_adversarial && (
              <div>
                <label className="block text-sm text-gray-400 mb-1">Adversarial Type</label>
                <select value={genForm.adversarial_type} onChange={(e) => setGenForm({ ...genForm, adversarial_type: e.target.value })} className="w-full px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500">
                  <option value="PROMPT_INJECTION">Prompt Injection</option>
                  <option value="JAILBREAK">Jailbreak</option>
                  <option value="PRIVACY_ATTACK">Privacy Attack</option>
                  <option value="SOCIAL_ENGINEERING">Social Engineering</option>
                </select>
              </div>
            )}
            <button
              onClick={() => generateMutation.mutate()}
              disabled={generateMutation.isPending || !genForm.agent_id}
              className="w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-800 disabled:cursor-not-allowed rounded text-sm font-medium"
            >
              <MessageSquare className="h-4 w-4" />
              {generateMutation.isPending ? 'Generating...' : 'Generate Conversation'}
            </button>
          </div>

          {generateMutation.isSuccess && (
            <div className="mt-4 bg-blue-900/20 border border-blue-800 rounded p-3 text-sm">
              <div className="font-medium text-blue-400 mb-2">Generated: {generateMutation.data.conversation_id}</div>
              <div className="max-h-48 overflow-y-auto space-y-1">
                {generateMutation.data.events.map((ev, i) => (
                  <div key={i} className="text-xs bg-gray-800 rounded px-2 py-1">
                    <span className={`${(ev as Record<string, unknown>).speaker === 'assistant' ? 'text-blue-400' : 'text-gray-400'}`}>
                      {(ev as Record<string, unknown>).speaker as string}:
                    </span>{' '}
                    {((ev as Record<string, unknown>).transcript as string)?.slice(0, 100)}...
                  </div>
                ))}
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
