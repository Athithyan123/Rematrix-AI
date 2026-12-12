import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { ChevronLeft, ChevronRight, ExternalLink, UploadCloud } from 'lucide-react';
import { customerService } from '@/services/customerService';
import { historyService } from '@/services/historyService';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { DataTable } from '@/components/common/DataTable';
import { AlertBanner } from '@/components/common/AlertBanner';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { ROUTES } from '@/utils/constants';
import { formatCurrency, formatDateTime } from '@/utils/formatters';

export function AnalysisHistoryPage() {
  const [analyses, setAnalyses] = useState([]);
  const [historyFeed, setHistoryFeed] = useState({ total: 0, total_pages: 1, items: [] });
  const [search, setSearch] = useState('');
  const [actionType, setActionType] = useState('');
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [analysesData, histData] = await Promise.all([
        customerService.listAnalyses(),
        historyService.listHistory({
          search: search.trim() || undefined,
          action_type: actionType || undefined,
          page,
          page_size: 10,
        }),
      ]);
      setAnalyses(analysesData || []);
      setHistoryFeed(histData || { total: 0, total_pages: 1, items: [] });
      setError('');
    } catch (err) {
      setError(err.message || 'Failed to load history from MongoDB.');
    } finally {
      setLoading(false);
    }
  }, [search, actionType, page]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const analysisColumns = [
    {
      key: 'short_id',
      label: 'Analysis ID',
      render: (row) => <span className="font-mono text-xs font-semibold text-[#14532D]">#{row.short_id}</span>,
    },
    { key: 'device_name', label: 'Device Name' },
    { key: 'board_type', label: 'Board Type' },
    { key: 'component_count', label: 'Components' },
    {
      key: 'reusability_status',
      label: 'Reusability Status',
      render: (row) => (
        <Badge variant="light" tone={row.reusability_status.includes('Reusable') ? 'success' : 'info'}>
          {row.reusability_status}
        </Badge>
      ),
    },
    {
      key: 'estimated_value_usd',
      label: 'Est. Value',
      render: (row) => <span className="font-mono">{formatCurrency(row.estimated_value_usd)}</span>,
    },
    {
      key: 'date',
      label: 'Date',
      render: (row) => <span className="text-xs text-slate-500">{formatDateTime(row.date)}</span>,
    },
    {
      key: 'status',
      label: 'Status',
      render: (row) => (
        <Badge variant="light" tone={row.status === 'ANALYZED' ? 'success' : 'warning'}>
          {row.status}
        </Badge>
      ),
    },
    {
      key: 'view',
      label: 'View Details',
      render: (row) => (
        <Link
          to={`${ROUTES.CUSTOMER_ANALYSIS}?scanId=${row.analysis_id}`}
          className="inline-flex items-center gap-1 text-xs font-semibold text-[#14532D] hover:text-[#10B981]"
        >
          <span>Inspect</span>
          <ExternalLink className="h-3.5 w-3.5" />
        </Link>
      ),
    },
  ];

  const feedColumns = [
    {
      key: 'action_type',
      label: 'Module',
      render: (row) => (
        <Badge variant="light" tone="info">
          {row.action_type}
        </Badge>
      ),
    },
    { key: 'title', label: 'Activity' },
    { key: 'category', label: 'Category', render: (row) => row.category || '—' },
    {
      key: 'status',
      label: 'Outcome',
      render: (row) => (
        <Badge variant="light" tone="neutral">
          {row.status}
        </Badge>
      ),
    },
    {
      key: 'created_at',
      label: 'Timestamp',
      render: (row) => <span className="text-xs text-slate-500">{formatDateTime(row.created_at)}</span>,
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#1F2937]">Analysis &amp; Recovery History</h1>
          <p className="mt-1 text-sm text-slate-500">
            Paginated MongoDB audit log of PCB analyses, assessments, valuations, and recommendations.
          </p>
        </div>
        <Link to={ROUTES.CUSTOMER_UPLOAD}>
          <Button variant="brand" icon={UploadCloud}>
            Upload New Image
          </Button>
        </Link>
      </div>

      {error && <AlertBanner variant="light" tone="error" message={error} />}

      {loading ? (
        <LoadingSpinner label="Loading MongoDB history records..." />
      ) : (
        <>
          <Card variant="light" title="All PCB Analyses" subtitle="Strictly scoped to your customer account">
            <DataTable
              variant="light"
              columns={analysisColumns}
              data={analyses}
              emptyMessage="No PCB scan analyses recorded yet."
            />
          </Card>

          <Card
            variant="light"
            title={`Recovery Activity Timeline (${historyFeed.total})`}
            subtitle="Search and filter across all module events in MongoDB"
            headerAction={
              <div className="flex flex-wrap gap-2">
                <input
                  type="search"
                  value={search}
                  onChange={(e) => {
                    setPage(1);
                    setSearch(e.target.value);
                  }}
                  placeholder="Search events or components..."
                  className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs text-[#1F2937] focus:border-[#10B981] focus:outline-none"
                />
                <select
                  value={actionType}
                  onChange={(e) => {
                    setPage(1);
                    setActionType(e.target.value);
                  }}
                  className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-[#1F2937] focus:border-[#10B981] focus:outline-none"
                >
                  <option value="">All Events</option>
                  <option value="ANALYSIS">PCB Analysis</option>
                  <option value="ASSESSMENT">Condition Assessment</option>
                  <option value="REUSABILITY">Reusability Prediction</option>
                  <option value="VALUATION">Recovery Valuation</option>
                  <option value="RECOMMENDATION">AI Recommendation</option>
                  <option value="COLLECTION">Pickup Collection</option>
                </select>
              </div>
            }
          >
            <DataTable
              variant="light"
              columns={feedColumns}
              data={historyFeed.items || []}
              emptyMessage="No matching recovery history events recorded yet."
            />

            {historyFeed.total_pages > 1 && (
              <div className="mt-4 flex items-center justify-end gap-2">
                <Button
                  variant="brandOutline"
                  size="sm"
                  icon={ChevronLeft}
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                >
                  Prev
                </Button>
                <span className="text-xs font-medium text-slate-600">
                  Page {page} of {historyFeed.total_pages}
                </span>
                <Button
                  variant="brandOutline"
                  size="sm"
                  iconRight={ChevronRight}
                  disabled={page >= historyFeed.total_pages}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next
                </Button>
              </div>
            )}
          </Card>
        </>
      )}
    </div>
  );
}
