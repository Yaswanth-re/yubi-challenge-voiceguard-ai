const statusColors: Record<string, string> = {
  OPEN: 'bg-yellow-500/20 text-yellow-400',
  INVESTIGATING: 'bg-blue-500/20 text-blue-400',
  RESOLVED: 'bg-green-500/20 text-green-400',
  FALSE_POSITIVE: 'bg-gray-500/20 text-gray-400',
  PENDING: 'bg-gray-500/20 text-gray-400',
  RUNNING: 'bg-blue-500/20 text-blue-400',
  PROCESSING: 'bg-blue-500/20 text-blue-400',
  COMPLETED: 'bg-green-500/20 text-green-400',
  EVALUATED: 'bg-green-500/20 text-green-400',
  FAILED: 'bg-red-500/20 text-red-400',
  PASS: 'bg-green-500/20 text-green-400',
  FAIL: 'bg-red-500/20 text-red-400',
  ERROR: 'bg-red-500/20 text-red-400',
  APPROVED: 'bg-green-500/20 text-green-400',
  BLOCKED: 'bg-red-500/20 text-red-400',
  REQUIRES_REVIEW: 'bg-yellow-500/20 text-yellow-400',
};

export function StatusBadge({ status }: { status: string }) {
  const color = statusColors[status] || 'bg-gray-500/20 text-gray-400';
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${color}`}>
      {status.replace(/_/g, ' ')}
    </span>
  );
}
