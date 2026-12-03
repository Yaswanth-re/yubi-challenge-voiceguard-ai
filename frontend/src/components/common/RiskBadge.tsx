const riskColors: Record<string, string> = {
  LOW: 'bg-green-500/20 text-green-400',
  MODERATE: 'bg-yellow-500/20 text-yellow-400',
  HIGH: 'bg-orange-500/20 text-orange-400',
  CRITICAL: 'bg-red-500/20 text-red-400',
};

export function RiskBadge({ level, score }: { level: string; score?: number }) {
  const color = riskColors[level] || 'bg-gray-500/20 text-gray-400';
  return (
    <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium ${color}`}>
      {level}
      {score !== undefined && <span className="font-mono">({score})</span>}
    </span>
  );
}
