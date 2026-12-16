import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowDown,
  ArrowUp,
  ChevronLeft,
  ChevronRight,
  Download,
  Eye,
  Search,
  UploadCloud,
  X,
} from 'lucide-react';
import { historyService } from '@/services/historyService';
import { useAuth } from '@/hooks/useAuth';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { DataTable } from '@/components/common/DataTable';
import { AlertBanner } from '@/components/common/AlertBanner';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { ROUTES, USER_ROLES } from '@/utils/constants';
import { formatCurrency, formatDateTime } from '@/utils/formatters';

const PAGE_SIZE = 10;

function SortLabel({ label, field, sortBy, sortOrder, onSort }) {
  const active = sortBy === field;
  const Icon = sortOrder === 'asc' ? ArrowUp : ArrowDown;

  return (
    <button
      type="button"
      onClick={() => onSort(field)}
      className="inline-flex items-center gap-1 font-semibold hover:text-[#14532D]"
      aria-label={`Sort by ${label}`}
    >
      {label}
      {active && <Icon className="h-3.5 w-3.5" />}
    </button>
  );
}

function TrackingStatuses({ row }) {
  const collection = row.collection_requests?.[0];
  const delivery = row.delivery_requests?.[0];

  if (!collection && !delivery) return <span className="text-xs text-slate-400">No requests</span>;

  return (
    <div className="flex min-w-32 flex-col items-start gap-1">
      {collection && (
        <Badge variant="light" tone="info">
          Collection: {collection.status}
        </Badge>
      )}
      {delivery && (
        <Badge variant="light" tone={delivery.status === 'COMPLETED' ? 'success' : 'warning'}>
          Recycler: {delivery.status}
        </Badge>
      )}
    </div>
  );
}

function AnalysisDetailDialog({ report, imageUrl, onClose }) {
  const analysis = report.analysis;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4">
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="analysis-detail-title"
        className="max-h-[92vh] w-full max-w-5xl overflow-y-auto rounded-2xl bg-white p-5 shadow-2xl sm:p-7"
      >
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wide text-emerald-700">
              Analysis #{analysis.analysis_id.slice(-8).toUpperCase()}
            </p>
            <h2 id="analysis-detail-title" className="mt-1 text-xl font-bold text-slate-900">
              {analysis.device_name}
            </h2>
            <p className="mt-1 text-sm text-slate-500">
              {analysis.board_type} · {analysis.model_name || 'Model not recorded'} · {formatDateTime(analysis.created_at)} · {analysis.status}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close analysis details"
            className="rounded-lg p-2 text-slate-500 hover:bg-slate-100"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <AlertBanner
          variant="light"
          tone="info"
          title="Visual detection only"
          message="Component labels and boxes do not test electrical operation or prove reusability. Any untrained score or recovery value is a heuristic estimate; bench testing is required."
        />

        <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1.1fr)_minmax(0,1fr)]">
          <section>
            <h3 className="mb-2 text-sm font-bold text-slate-800">Uploaded image</h3>
            {imageUrl ? (
              <img
                src={imageUrl}
                alt={`Uploaded image for ${analysis.device_name}`}
                className="max-h-[28rem] w-full rounded-xl border border-slate-200 bg-slate-50 object-contain"
              />
            ) : (
              <div className="flex h-48 items-center justify-center rounded-xl border border-dashed border-slate-300 text-sm text-slate-400">
                Image preview unavailable
              </div>
            )}
            <div className="mt-4 rounded-xl bg-emerald-50 p-4">
              <p className="text-xs font-semibold uppercase text-emerald-800">Estimated recovery value</p>
              <p className="mt-1 text-2xl font-bold text-slate-900">
                {formatCurrency(report.reusability_summary?.estimated_recovery_value_usd)}
              </p>
              <p className="mt-1 text-xs text-slate-600">
                Values are estimates based on recorded analysis data, not a recycler offer.
              </p>
            </div>
          </section>

          <section className="space-y-5">
            <div>
              <h3 className="mb-2 text-sm font-bold text-slate-800">Customer information</h3>
              <p className="text-sm text-slate-700">{report.customer.full_name}</p>
              <p className="text-xs text-slate-500">{report.customer.email}</p>
            </div>
            <div>
              <h3 className="mb-2 text-sm font-bold text-slate-800">
                Identified components ({report.components.length})
              </h3>
              {report.components.length ? (
                <div className="space-y-2">
                  {report.components.map((component) => (
                    <div key={component.id} className="rounded-xl border border-slate-200 p-3">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <p className="text-sm font-semibold text-slate-900">
                          {component.name} <span className="font-normal text-slate-500">({component.model_class || component.category})</span>
                        </p>
                        <Badge variant="light" tone={component.reusability?.is_trained_model ? 'info' : 'warning'}>
                          {component.reusability?.is_trained_model
                            ? component.reusability.disposition
                            : (component.reusability ? 'Visual estimate only' : 'Not assessed')}
                        </Badge>
                      </div>
                      <p className="mt-1 text-xs text-slate-500">
                        {component.category} · Condition: {component.condition_assessment?.visual_condition || component.condition || 'Unknown'}
                        {component.reusability?.score != null && ` · Score ${component.reusability.score}/100`}
                      </p>
                      {component.condition_assessment?.electrical_status && (
                        <p className="mt-1 text-xs text-slate-600">
                          Electrical: {component.condition_assessment.electrical_status}
                        </p>
                      )}
                      {component.recommendation?.next_action && (
                        <p className="mt-1 text-xs text-emerald-800">
                          Recommended: {component.recommendation.next_action}
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              ) : (
                <p className="rounded-xl bg-slate-50 p-3 text-sm text-slate-500">No components were identified.</p>
              )}
            </div>
          </section>
        </div>

        <section className="mt-6 grid gap-5 md:grid-cols-2">
          <div>
            <h3 className="mb-2 text-sm font-bold text-slate-800">Previous collection requests</h3>
            {report.collection_requests.length ? (
              <ul className="space-y-2">
                {report.collection_requests.map((request) => (
                  <li key={request.id} className="rounded-lg bg-slate-50 p-3 text-xs text-slate-700">
                    <span className="font-semibold">{request.device_name}</span>
                    <span> · {request.status} · {formatDateTime(request.created_at)}</span>
                    {request.matched_recycler_name && <span> · {request.matched_recycler_name}</span>}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-500">No collection requests linked to this analysis.</p>
            )}
          </div>
          <div>
            <h3 className="mb-2 text-sm font-bold text-slate-800">Recycler delivery status</h3>
            {report.delivery_requests.length ? (
              <ul className="space-y-2">
                {report.delivery_requests.map((delivery) => (
                  <li key={delivery.id} className="rounded-lg bg-slate-50 p-3 text-xs text-slate-700">
                    <span className="font-semibold">{delivery.batch_title || 'Recycler delivery'}</span>
                    <span> · {delivery.status} · {delivery.recycler_name || 'Recycler not assigned'}</span>
                    {delivery.status_notes && <p className="mt-1 text-slate-500">{delivery.status_notes}</p>}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-slate-500">No recycler deliveries linked to this analysis.</p>
            )}
          </div>
        </section>

        {report.valuations.length > 0 && (
          <section className="mt-6">
            <h3 className="mb-2 text-sm font-bold text-slate-800">Price sources and assumptions</h3>
            {report.valuations.map((valuation, index) => (
              <div key={`${valuation.component_name}-${index}`} className="mb-2 rounded-lg bg-slate-50 p-3 text-xs text-slate-600">
                <p className="font-semibold text-slate-800">
                  {valuation.component_name}: {valuation.price_source || valuation.reference?.price_source || 'Source not recorded'}
                  {valuation.price_reference_date && ` · ${valuation.price_reference_date}`}
                </p>
                {(valuation.assumptions || []).map((assumption) => (
                  <p key={assumption} className="mt-1">- {assumption}</p>
                ))}
                {valuation.disclaimer && <p className="mt-1">{valuation.disclaimer}</p>}
              </div>
            ))}
          </section>
        )}
      </div>
    </div>
  );
}

export function AnalysisHistoryPage() {
  const { user } = useAuth();
  const isAdministrator = user?.role === USER_ROLES.ADMINISTRATOR;
  const [history, setHistory] = useState({ total: 0, total_pages: 1, items: [] });
  const [imageUrls, setImageUrls] = useState({});
  const [search, setSearch] = useState('');
  const [analysisStatus, setAnalysisStatus] = useState('');
  const [disposition, setDisposition] = useState('');
  const [sortBy, setSortBy] = useState('date');
  const [sortOrder, setSortOrder] = useState('desc');
  const [page, setPage] = useState(1);
  const [selectedReport, setSelectedReport] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [downloadingId, setDownloadingId] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const data = await historyService.listAnalysisHistory({
        search: search.trim() || undefined,
        status_filter: analysisStatus || undefined,
        disposition_filter: disposition || undefined,
        sort_by: sortBy,
        sort_order: sortOrder,
        page,
        page_size: PAGE_SIZE,
      });
      setHistory(data);
      setError('');
    } catch (err) {
      setError(err.message || 'Failed to load analysis history.');
    } finally {
      setLoading(false);
    }
  }, [analysisStatus, disposition, page, search, sortBy, sortOrder]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    let active = true;
    const objectUrls = [];

    async function loadImages() {
      try {
        const imageEntries = await Promise.all(
          history.items
            .filter((item) => item.image_id)
            .map(async (item) => {
              const url = await historyService.fetchAnalysisImageUrl(item.analysis_id);
              objectUrls.push(url);
              return [item.analysis_id, url];
            })
        );
        if (active) setImageUrls(Object.fromEntries(imageEntries));
      } catch (err) {
        if (active) setError(err.message || 'Could not load an uploaded image preview.');
      }
    }

    setImageUrls({});
    if (history.items.length) loadImages();

    return () => {
      active = false;
      objectUrls.forEach((url) => URL.revokeObjectURL(url));
    };
  }, [history.items]);

  const updateSort = (field) => {
    setPage(1);
    if (sortBy === field) {
      setSortOrder((current) => (current === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortBy(field);
      setSortOrder(field === 'device_name' ? 'asc' : 'desc');
    }
  };

  const openDetails = async (analysisId) => {
    setDetailLoading(true);
    setError('');
    try {
      const report = await historyService.getAnalysisHistoryDetail(analysisId);
      setSelectedReport(report);
    } catch (err) {
      setError(err.message || 'Unable to load the complete analysis.');
    } finally {
      setDetailLoading(false);
    }
  };

  const downloadReport = async (analysisId) => {
    setDownloadingId(analysisId);
    setError('');
    try {
      const blob = await historyService.downloadAnalysisReport(analysisId);
      const objectUrl = URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = objectUrl;
      anchor.download = `rematrix-analysis-${analysisId.slice(-8).toUpperCase()}.pdf`;
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(objectUrl);
    } catch (err) {
      setError(err.message || 'Unable to download the PDF report.');
    } finally {
      setDownloadingId('');
    }
  };

  const columns = [
    {
      key: 'image',
      label: 'Image',
      render: (row) => imageUrls[row.analysis_id] ? (
        <img
          src={imageUrls[row.analysis_id]}
          alt={`Uploaded ${row.device_name}`}
          className="h-12 w-16 rounded-lg border border-slate-200 bg-slate-50 object-cover"
        />
      ) : (
        <span className="flex h-12 w-16 items-center justify-center rounded-lg border border-dashed border-slate-200 text-[10px] text-slate-400">
          Preview
        </span>
      ),
    },
    {
      key: 'analysis_id',
      label: 'Analysis ID',
      render: (row) => <span className="font-mono text-xs font-semibold text-[#14532D]">#{row.short_id}</span>,
    },
    { key: 'device_name', label: <SortLabel label="Device" field="device_name" sortBy={sortBy} sortOrder={sortOrder} onSort={updateSort} /> },
    {
      key: 'component_count',
      label: <SortLabel label="Components" field="component_count" sortBy={sortBy} sortOrder={sortOrder} onSort={updateSort} />,
    },
    {
      key: 'reusability_status',
      label: 'Reusability estimate',
      render: (row) => (
        <Badge
          variant="light"
          tone={row.reusability_status.startsWith('Visual estimate only')
            ? 'warning'
            : row.reusability_disposition === 'DIRECT_REUSE' ? 'success' : 'info'}
        >
          {row.reusability_status}
        </Badge>
      ),
    },
    {
      key: 'estimated_value_usd',
      label: <SortLabel label="Recovery value" field="estimated_value_usd" sortBy={sortBy} sortOrder={sortOrder} onSort={updateSort} />,
      render: (row) => <span className="font-mono">{formatCurrency(row.estimated_value_usd)}</span>,
    },
    {
      key: 'recommended_method',
      label: 'Recovery method',
      render: (row) => <span className="max-w-40 whitespace-normal text-xs">{row.recommended_method.replaceAll('_', ' ')}</span>,
    },
    {
      key: 'date',
      label: <SortLabel label="Analysis date" field="date" sortBy={sortBy} sortOrder={sortOrder} onSort={updateSort} />,
      render: (row) => <span className="text-xs text-slate-500">{formatDateTime(row.date)}</span>,
    },
    {
      key: 'status',
      label: 'Analysis status',
      render: (row) => (
        <Badge variant="light" tone={row.status === 'ANALYZED' ? 'success' : 'warning'}>
          {row.status}
        </Badge>
      ),
    },
    { key: 'tracking', label: 'Collection / delivery', render: (row) => <TrackingStatuses row={row} /> },
    {
      key: 'actions',
      label: 'Report',
      render: (row) => (
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => openDetails(row.analysis_id)}
            aria-label={`View full analysis for ${row.device_name}`}
            title="View complete analysis"
            className="rounded-lg p-2 text-emerald-800 hover:bg-emerald-50"
          >
            <Eye className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => downloadReport(row.analysis_id)}
            disabled={downloadingId === row.analysis_id}
            aria-label={`Download PDF report for ${row.device_name}`}
            title="Download PDF"
            className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 disabled:opacity-50"
          >
            <Download className="h-4 w-4" />
          </button>
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#1F2937]">
            {isAdministrator ? 'Recovery History & Reports' : 'Analysis & Recovery History'}
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            {isAdministrator
              ? 'Review authorized customer analysis records, recovery outcomes, and generated reports.'
              : 'Search your e-waste analyses, track collections, inspect results, and download professional PDF reports.'}
          </p>
        </div>
        {!isAdministrator && (
          <Link to={ROUTES.CUSTOMER_UPLOAD}>
            <Button variant="brand" icon={UploadCloud}>Upload New Image</Button>
          </Link>
        )}
      </div>

      {error && <AlertBanner variant="light" tone="error" message={error} />}

      <Card
        variant="light"
        title={`Analysis Records (${history.total})`}
        subtitle={isAdministrator
          ? 'Records and report content are loaded from MongoDB under administrator access.'
          : 'Records and report content are loaded from MongoDB and scoped to your account.'}
        headerAction={
          <div className="flex flex-wrap items-center gap-2">
            <label className="relative">
              <Search className="pointer-events-none absolute left-2.5 top-2 h-4 w-4 text-slate-400" />
              <input
                type="search"
                value={search}
                onChange={(event) => {
                  setPage(1);
                  setSearch(event.target.value);
                }}
                placeholder="Search ID, device, category..."
                className="w-56 rounded-lg border border-slate-200 bg-white py-1.5 pl-8 pr-3 text-xs text-slate-800 focus:border-emerald-500 focus:outline-none"
              />
            </label>
            <select
              value={analysisStatus}
              onChange={(event) => {
                setPage(1);
                setAnalysisStatus(event.target.value);
              }}
              aria-label="Filter by analysis status"
              className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700"
            >
              <option value="">All statuses</option>
              <option value="ANALYZED">Analyzed</option>
              <option value="UPLOADED">Uploaded</option>
              <option value="MODEL_UNAVAILABLE">Model unavailable</option>
              <option value="FAILED">Failed</option>
            </select>
            <select
              value={disposition}
              onChange={(event) => {
                setPage(1);
                setDisposition(event.target.value);
              }}
              aria-label="Filter by recovery estimate category"
              className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700"
            >
              <option value="">All recovery estimate categories</option>
              <option value="DIRECT_REUSE">Direct reuse category</option>
              <option value="REFURBISH">Refurbish category</option>
              <option value="MATERIAL_RECYCLE">Material recycle category</option>
              <option value="PENDING">Pending assessment</option>
            </select>
          </div>
        }
      >
        {loading ? (
          <LoadingSpinner label="Loading analysis history..." />
        ) : (
          <>
            <DataTable
              variant="light"
              columns={columns}
              data={history.items}
              emptyMessage="No analysis records match these filters."
            />
            <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
              <p className="text-xs text-slate-500">
                Showing {history.items.length ? (page - 1) * PAGE_SIZE + 1 : 0}
                {'–'}{Math.min(page * PAGE_SIZE, history.total)} of {history.total} analyses
              </p>
              <div className="flex items-center gap-2">
                <Button
                  variant="brandOutline"
                  size="sm"
                  icon={ChevronLeft}
                  disabled={page <= 1 || loading}
                  onClick={() => setPage((current) => Math.max(1, current - 1))}
                >
                  Previous
                </Button>
                <span className="text-xs font-medium text-slate-600">
                  Page {page} of {history.total_pages}
                </span>
                <Button
                  variant="brandOutline"
                  size="sm"
                  iconRight={ChevronRight}
                  disabled={page >= history.total_pages || loading}
                  onClick={() => setPage((current) => current + 1)}
                >
                  Next
                </Button>
              </div>
            </div>
          </>
        )}
      </Card>

      {detailLoading && <LoadingSpinner label="Loading complete analysis details..." />}
      {selectedReport && (
        <AnalysisDetailDialog
          report={selectedReport}
          imageUrl={imageUrls[selectedReport.analysis.analysis_id]}
          onClose={() => setSelectedReport(null)}
        />
      )}
    </div>
  );
}
