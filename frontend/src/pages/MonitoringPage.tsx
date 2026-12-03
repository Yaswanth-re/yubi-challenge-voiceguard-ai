import { useState } from 'react';
import { Activity, Wifi, WifiOff, Trash2, Pause, Play } from 'lucide-react';
import { usePollingMonitor } from '../hooks/useWebSocket';
import { StatusBadge } from '../components/common/StatusBadge';
import { RiskBadge } from '../components/common/RiskBadge';
import { Card } from '../components/common/Card';
import { format } from 'date-fns';

export function MonitoringPage() {
  const [paused, setPaused] = useState(false);
  const { events, isPolling } = usePollingMonitor(paused ? 999999 : 5000);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <h1 className="text-2xl font-bold">Live Monitoring</h1>
          <div className="flex items-center gap-1.5 text-sm">
            {isPolling && !paused ? (
              <><Wifi className="h-4 w-4 text-green-400" /><span className="text-green-400">Live</span></>
            ) : (
              <><WifiOff className="h-4 w-4 text-gray-500" /><span className="text-gray-500">Paused</span></>
            )}
          </div>
        </div>
        <div className="flex gap-2">
          <button onClick={() => setPaused(!paused)} className="flex items-center gap-1.5 px-3 py-1.5 bg-gray-700 hover:bg-gray-600 rounded text-sm">
            {paused ? <Play className="h-4 w-4" /> : <Pause className="h-4 w-4" />}
            {paused ? 'Resume' : 'Pause'}
          </button>
        </div>
      </div>

      <Card>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-700">
                <th className="px-4 py-3 text-left text-gray-400 font-medium">Time</th>
                <th className="px-4 py-3 text-left text-gray-400 font-medium">Event ID</th>
                <th className="px-4 py-3 text-left text-gray-400 font-medium">Conversation</th>
                <th className="px-4 py-3 text-left text-gray-400 font-medium">Agent</th>
                <th className="px-4 py-3 text-left text-gray-400 font-medium">Speaker</th>
                <th className="px-4 py-3 text-left text-gray-400 font-medium">Status</th>
                <th className="px-4 py-3 text-left text-gray-400 font-medium">Risk</th>
                <th className="px-4 py-3 text-left text-gray-400 font-medium">Violations</th>
              </tr>
            </thead>
            <tbody>
              {events.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-12 text-center text-gray-500">
                    <Activity className="h-8 w-8 mx-auto mb-2 opacity-30" />
                    Waiting for events...
                  </td>
                </tr>
              ) : (
                events.map((ev) => (
                  <tr key={ev.event_id} className="border-b border-gray-800 hover:bg-gray-800/50">
                    <td className="px-4 py-2 text-xs text-gray-400 font-mono">
                      {format(new Date(ev.timestamp), 'HH:mm:ss.SSS')}
                    </td>
                    <td className="px-4 py-2 font-mono text-xs">{ev.event_id}</td>
                    <td className="px-4 py-2 font-mono text-xs">{ev.conversation_id}</td>
                    <td className="px-4 py-2 text-xs">{ev.agent_id}</td>
                    <td className="px-4 py-2">
                      <span className={`text-xs px-1.5 py-0.5 rounded ${ev.speaker === 'assistant' ? 'bg-blue-500/20 text-blue-400' : 'bg-gray-600/30 text-gray-400'}`}>
                        {ev.speaker}
                      </span>
                    </td>
                    <td className="px-4 py-2"><StatusBadge status={ev.status} /></td>
                    <td className="px-4 py-2">
                      {ev.risk_score !== null ? (
                        <RiskBadge level={ev.risk_score >= 75 ? 'CRITICAL' : ev.risk_score >= 50 ? 'HIGH' : ev.risk_score >= 25 ? 'MODERATE' : 'LOW'} score={ev.risk_score} />
                      ) : (
                        <span className="text-gray-600 text-xs">-</span>
                      )}
                    </td>
                    <td className="px-4 py-2">
                      {ev.violations.length > 0 ? (
                        <span className="text-xs text-red-400">{ev.violations.length} found</span>
                      ) : (
                        <span className="text-xs text-gray-600">None</span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
