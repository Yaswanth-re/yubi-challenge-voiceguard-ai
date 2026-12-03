import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { FileText, Download } from 'lucide-react';
import { reportsService } from '../services/reports';
import { Card } from '../components/common/Card';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorMessage } from '../components/common/ErrorMessage';
import { format, subDays } from 'date-fns';

export function AuditPage() {
  const [reportType, setReportType] = useState<'summary' | 'incidents' | 'compliance'>('summary');
  const [periodStart, setPeriodStart] = useState(format(subDays(new Date(), 30), 'yyyy-MM-dd'));
  const [periodEnd, setPeriodEnd] = useState(format(new Date(), 'yyyy-MM-dd'));

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['report', reportType, periodStart, periodEnd],
    queryFn: () => {
      const params = { period_start: periodStart, period_end: periodEnd };
      switch (reportType) {
        case 'incidents': return reportsService.getIncidentsReport(params);
        case 'compliance': return reportsService.getComplianceReport(params);
        default: return reportsService.getSummary(params);
      }
    },
  });

  const handleExport = async (format: 'csv' | 'pdf') => {
    try {
      const blob = format === 'csv'
        ? await reportsService.exportCsv(reportType, { period_start: periodStart, period_end: periodEnd })
        : await reportsService.exportPdf(reportType, { period_start: periodStart, period_end: periodEnd });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `voiceguard-${reportType}-report.${format}`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    } catch {
      alert(`Export failed. The backend may not support ${format.toUpperCase()} export yet.`);
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Audit Reports</h1>

      <Card className="p-5">
        <div className="flex gap-4 flex-wrap items-end">
          <div>
            <label className="block text-sm text-gray-400 mb-1">Report Type</label>
            <select value={reportType} onChange={(e) => setReportType(e.target.value as typeof reportType)} className="px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500">
              <option value="summary">Summary Report</option>
              <option value="incidents">Incidents Report</option>
              <option value="compliance">Compliance Report</option>
            </select>
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">Start Date</label>
            <input type="date" value={periodStart} onChange={(e) => setPeriodStart(e.target.value)} className="px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500" />
          </div>
          <div>
            <label className="block text-sm text-gray-400 mb-1">End Date</label>
            <input type="date" value={periodEnd} onChange={(e) => setPeriodEnd(e.target.value)} className="px-3 py-2 bg-gray-700 border border-gray-600 rounded text-sm focus:outline-none focus:border-blue-500" />
          </div>
          <div className="flex gap-2">
            <button onClick={() => handleExport('csv')} className="flex items-center gap-1.5 px-3 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm">
              <Download className="h-4 w-4" /> CSV
            </button>
            <button onClick={() => handleExport('pdf')} className="flex items-center gap-1.5 px-3 py-2 bg-gray-700 hover:bg-gray-600 rounded text-sm">
              <Download className="h-4 w-4" /> PDF
            </button>
          </div>
        </div>
      </Card>

      {isLoading && <LoadingSpinner />}
      {error && <ErrorMessage message="Failed to load report" onRetry={refetch} />}

      {data && (
        <Card className="p-5">
          <div className="flex items-center gap-3 mb-4">
            <FileText className="h-5 w-5 text-blue-400" />
            <div>
              <h3 className="text-lg font-medium">{data.title}</h3>
              <p className="text-xs text-gray-500">Generated: {format(new Date(data.generated_at), 'MMM d, yyyy HH:mm')} | Period: {data.period_start} to {data.period_end}</p>
            </div>
          </div>

          {data.summary && Object.keys(data.summary).length > 0 && (
            <div className="bg-gray-700/30 rounded-lg p-4 mb-4">
              <h4 className="text-sm font-medium text-gray-400 mb-2">Summary</h4>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                {Object.entries(data.summary).map(([key, value]) => (
                  <div key={key} className="text-center">
                    <div className="text-xs text-gray-500 capitalize">{key.replace(/_/g, ' ')}</div>
                    <div className="text-lg font-mono">{typeof value === 'number' ? value.toLocaleString() : String(value)}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {data.data.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-700">
                    {Object.keys(data.data[0]).map((key) => (
                      <th key={key} className="px-3 py-2 text-left text-gray-400 font-medium capitalize">{key.replace(/_/g, ' ')}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {data.data.map((row, i) => (
                    <tr key={i} className="border-b border-gray-800">
                      {Object.values(row).map((val, j) => (
                        <td key={j} className="px-3 py-2">{String(val ?? '-')}</td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}
    </div>
  );
}
