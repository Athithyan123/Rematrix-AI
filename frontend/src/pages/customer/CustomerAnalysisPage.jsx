import { useCallback, useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  Box,
  CheckCircle2,
  Cpu,
  Eye,
  Gauge,
  Image as ImageIcon,
  Layers,
  Play,
  UploadCloud,
} from 'lucide-react';
import { customerService } from '@/services/customerService';
import { scanService } from '@/services/scanService';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { MetricCard } from '@/components/common/MetricCard';
import { DataTable } from '@/components/common/DataTable';
import { AlertBanner } from '@/components/common/AlertBanner';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { ROUTES } from '@/utils/constants';
import { formatCurrency, formatScore } from '@/utils/formatters';

function formatBbox(bbox) {
  if (!bbox || bbox.x1 === undefined) return '—';
  return `[${Math.round(bbox.x1)}, ${Math.round(bbox.y1)}, ${Math.round(bbox.x2)}, ${Math.round(bbox.y2)}]`;
}

export function CustomerAnalysisPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const selectedScanId = searchParams.get('scanId');

  const [analyses, setAnalyses] = useState([]);
  const [detail, setDetail] = useState(null);
  const [uploadedUrl, setUploadedUrl] = useState(null);
  const [annotatedUrl, setAnnotatedUrl] = useState(null);
  const [viewMode, setViewMode] = useState('split'); // 'split' | 'uploaded' | 'annotated'
  const [showOverlayBoxes, setShowOverlayBoxes] = useState(true);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState('');

  const loadScanData = useCallback(async (targetScanId) => {
    setLoading(true);
    setError('');
    try {
      const items = await customerService.listAnalyses();
      setAnalyses(items);
      const activeId = targetScanId || items[0]?.analysis_id;
      if (!activeId) {
        setDetail(null);
        setLoading(false);
        return;
      }
      const res = await customerService.getAnalysisDetail(activeId);
      setDetail(res);
      setViewMode(res.has_annotated_image ? 'split' : 'uploaded');
    } catch (err) {
      setError(err.message || 'Unable to load analysis details.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadScanData(selectedScanId);
  }, [selectedScanId, loadScanData]);

  // Fetch authenticated original and annotated images when active scan changes
  useEffect(() => {
    let active = true;
    let origBlobUrl = null;
    let annBlobUrl = null;

    setUploadedUrl(null);
    setAnnotatedUrl(null);

    if (!detail?.analysis_id) return undefined;

    scanService
      .fetchScanImageUrl(detail.analysis_id)
      .then((url) => {
        origBlobUrl = url;
        if (active) setUploadedUrl(url);
      })
      .catch(() => {});

    if (detail.has_annotated_image) {
      scanService
        .fetchAnnotatedImageUrl(detail.analysis_id)
        .then((url) => {
          annBlobUrl = url;
          if (active) setAnnotatedUrl(url);
        })
        .catch(() => {});
    }

    return () => {
      active = false;
      if (origBlobUrl) URL.revokeObjectURL(origBlobUrl);
      if (annBlobUrl) URL.revokeObjectURL(annBlobUrl);
    };
  }, [detail?.analysis_id, detail?.has_annotated_image]);

  const handleRunInference = async () => {
    if (!detail?.analysis_id) return;
    setAnalyzing(true);
    setError('');
    setDetail((current) => current ? { ...current, status: 'PROCESSING' } : current);
    try {
      await scanService.analyzeScan(detail.analysis_id);
      await loadScanData(detail.analysis_id);
    } catch (err) {
      setError(err.message || 'AI inference failed.');
    } finally {
      setAnalyzing(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading AI component identification..." />;

  const components = detail?.components || [];
  const confSummary = detail?.confidence_summary || {
    count: 0,
    mean_confidence: 0,
    min_confidence: 0,
    max_confidence: 0,
  };
  const componentCounts = detail?.component_counts || components.reduce((counts, component) => {
    const name = component.model_class || component.category || 'Unknown';
    counts[name] = (counts[name] || 0) + 1;
    return counts;
  }, {});

  const columns = [
    { key: 'label', label: 'Component Name' },
    {
      key: 'model_class',
      label: 'Model Class',
      render: (row) => row.canonical_category || row.model_class || row.category,
    },
    {
      key: 'confidence',
      label: 'Confidence Score',
      render: (row) => (
        <span className="font-mono text-xs font-bold text-[#14532D]">{formatScore(row.confidence, true)}</span>
      ),
    },
    {
      key: 'bbox',
      label: 'Bounding Box [x1, y1, x2, y2]',
      render: (row) => <span className="font-mono text-xs text-slate-600">{formatBbox(row.bbox)}</span>,
    },
    {
      key: 'visual_condition',
      label: 'Visual Condition',
      render: (row) => {
        const condition = row.visual_condition || 'Insufficient Visual Evidence';
        const toneMap = {
          'Good Visual Condition': 'success',
          'Moderate Visual Condition': 'warning',
          'Poor Visual Condition': 'danger',
          'Insufficient Visual Evidence': 'neutral',
        };
        const tone = toneMap[condition] || 'neutral';
        const details = [
          row.assessment_reasoning && `Reasoning: ${row.assessment_reasoning}`,
          row.visual_feature_indicators?.observed_indicators?.length
            ? `Indicators: ${row.visual_feature_indicators.observed_indicators.join(', ')}`
            : null,
          row.image_quality_limitations?.length
            ? `Quality: ${row.image_quality_limitations.join('; ')}`
            : null,
        ].filter(Boolean).join(' | ');
        return (
          <Badge
            tone={tone}
            variant="light"
            className="cursor-default"
            title={details || 'No additional condition details available.'}
          >
            {condition}
          </Badge>
        );
      },
    },
    {
      key: 'reusability_score',
      label: 'Visual Estimate*',
      render: (row) => <span className="font-semibold">{formatScore(row.reusability_score)}</span>,
    },
    {
      key: 'estimated_value_usd',
      label: 'Estimated Value*',
      render: (row) => <span className="font-mono">{formatCurrency(row.estimated_value_usd)}</span>,
    },
  ];

  const imgWidth = detail?.image_width || 1000;
  const imgHeight = detail?.image_height || 750;

  return (
    <div className="space-y-6">
      {/* Header & Scan Selector */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#1F2937]">AI Component Identification</h1>
          <p className="mt-1 text-sm text-slate-500">
            YOLO + PyTorch + OpenCV component detection, bounding boxes, confidence scores, and annotated imagery.
          </p>
        </div>
        {detail && <Badge variant="light" tone={detail.status === 'ANALYZED' ? 'success' : 'warning'}>{detail.status}</Badge>}

        <div className="flex flex-wrap items-center gap-2.5">
          {analyses.length > 0 && (
            <select
              value={detail?.analysis_id || ''}
              onChange={(e) => setSearchParams({ scanId: e.target.value })}
              className="rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm font-medium text-[#1F2937] focus:border-[#10B981] focus:outline-none"
            >
              {analyses.map((a) => (
                <option key={a.analysis_id} value={a.analysis_id}>
                  #{a.short_id} · {a.device_name}
                </option>
              ))}
            </select>
          )}
          {detail && (
            <Button variant="brand" size="sm" icon={Play} isLoading={analyzing} onClick={handleRunInference}>
              {detail.status === 'UPLOADED' ? 'Analyze Image' : 'Run Detection Again'}
            </Button>
          )}
        </div>
      </div>

      {error && <AlertBanner variant="light" tone="error" message={error} />}
      {detail?.status === 'PROCESSING' && (
        <AlertBanner variant="light" tone="info" title="Analysis in progress" message="The uploaded image is being processed by the configured detector." />
      )}

      {!detail ? (
        <Card variant="light">
          <div className="py-12 text-center">
            <Cpu className="mx-auto h-10 w-10 text-slate-400" />
            <p className="mt-3 text-sm font-semibold text-[#1F2937]">No Uploaded E-Waste Images Yet</p>
            <p className="mt-1 text-xs text-slate-500">
              Upload an e-waste photograph to inspect detected components, bounding boxes, and annotated output.
            </p>
            <Link to={ROUTES.CUSTOMER_UPLOAD} className="mt-4 inline-block">
              <Button variant="brand" size="sm" icon={UploadCloud}>
                Upload E-Waste Image
              </Button>
            </Link>
          </div>
        </Card>
      ) : (
        <>
          {/* Honest Pending Model Training / Config Banner */}
          {detail.status === 'MODEL_UNAVAILABLE' && (
            <AlertBanner
              variant="light"
              tone="warning"
              title="Model Training or Weight Configuration Pending"
              message={
                detail.analysis_message ||
                'Trained YOLO component detection weights are not currently configured on the backend. No detection results or accuracy numbers are invented.'
              }
            />
          )}

          <AlertBanner
            variant="light"
            tone="info"
            title="Visual detection only"
            message="Detected classes and boxes do not test electrical operation or prove condition, reusability, or value. Any displayed score is a heuristic estimate unless separately validated; bench testing is required."
          />

          {/* Detection Summary KPI Cards */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <MetricCard
              variant="light"
              title="Total Component Count"
              value={detail.total_component_count ?? components.length}
              subtitle="Detected by YOLO"
              icon={Layers}
              accent="emerald"
            />
            <MetricCard
              variant="light"
              title="Mean Confidence"
              value={confSummary.count > 0 ? formatScore(confSummary.mean_confidence, true) : '—'}
              subtitle={confSummary.count > 0 ? 'Actual model confidence' : 'Awaiting model inference'}
              icon={Gauge}
              accent="sky"
            />
            <MetricCard
              variant="light"
              title="Image Resolution"
              value={detail.image_width && detail.image_height ? `${detail.image_width}×${detail.image_height}` : '—'}
              subtitle={detail.board_type}
              icon={ImageIcon}
              accent="violet"
            />
            <MetricCard
              variant="light"
              title="Annotated Image"
              value={detail.has_annotated_image ? 'Generated' : 'Not Available'}
              subtitle={`Status: ${detail.status}`}
              icon={Box}
              accent="amber"
            />
          </div>

          {/* Image Comparison Viewer: Uploaded Image + SVG Bounding Box Overlay vs OpenCV Annotated Image */}
          <Card
            variant="light"
            title={`Visual Inspection — ${detail.device_name}`}
            subtitle={`${detail.model_name || 'Detection model'} · Original upload: ${detail.image_filename}`}
            headerAction={
              <div className="flex flex-wrap items-center gap-2">
                {components.length > 0 && (
                  <button
                    type="button"
                    onClick={() => setShowOverlayBoxes((prev) => !prev)}
                    className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-semibold ${
                      showOverlayBoxes
                        ? 'border-[#10B981] bg-emerald-50 text-[#14532D]'
                        : 'border-slate-200 bg-white text-slate-600'
                    }`}
                  >
                    <Eye className="h-3.5 w-3.5" />
                    {showOverlayBoxes ? 'Overlay On' : 'Overlay Off'}
                  </button>
                )}
                {detail.has_annotated_image && (
                  <div className="inline-flex rounded-lg border border-slate-200 bg-[#F8FAFC] p-0.5 text-xs">
                    {['split', 'uploaded', 'annotated'].map((mode) => (
                      <button
                        key={mode}
                        type="button"
                        onClick={() => setViewMode(mode)}
                        className={`rounded-md px-2.5 py-1 font-semibold capitalize ${
                          viewMode === mode ? 'bg-[#14532D] text-white' : 'text-slate-600'
                        }`}
                      >
                        {mode}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            }
          >
            <div className={`grid gap-6 ${viewMode === 'split' && annotatedUrl ? 'lg:grid-cols-2' : 'grid-cols-1'}`}>
              {(viewMode === 'split' || viewMode === 'uploaded') && (
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-xs font-semibold text-[#1F2937]">
                    <span>Uploaded Image {showOverlayBoxes && components.length > 0 ? '+ Interactive BBoxes' : ''}</span>
                    <Badge variant="light" tone="info">Original</Badge>
                  </div>
                  <div className="relative overflow-hidden rounded-2xl border border-slate-200 bg-[#F8FAFC]">
                    {uploadedUrl ? (
                      <>
                        <img
                          src={uploadedUrl}
                          alt={detail.device_name}
                          className="block h-auto w-full object-contain"
                        />
                        {showOverlayBoxes && components.length > 0 && (
                          <svg
                            viewBox={`0 0 ${imgWidth} ${imgHeight}`}
                            className="pointer-events-none absolute inset-0 h-full w-full"
                            preserveAspectRatio="none"
                          >
                            {components.map((comp) => {
                              const b = comp.bbox || {};
                              if (b.x1 === undefined) return null;
                              const bw = Math.max(1, (b.x2 || 0) - (b.x1 || 0));
                              const bh = Math.max(1, (b.y2 || 0) - (b.y1 || 0));
                              return (
                                <g key={comp.id}>
                                  <rect
                                    x={b.x1}
                                    y={b.y1}
                                    width={bw}
                                    height={bh}
                                    fill="rgba(16, 185, 129, 0.12)"
                                    stroke="#10B981"
                                    strokeWidth={Math.max(2, imgWidth / 300)}
                                  />
                                  <text
                                    x={b.x1}
                                    y={Math.max(14, (b.y1 || 0) - 4)}
                                    fill="#10B981"
                                    fontSize={Math.max(12, imgWidth / 45)}
                                    fontWeight="700"
                                  >
                                    {comp.category} ({Math.round(comp.confidence * 100)}%)
                                  </text>
                                </g>
                              );
                            })}
                          </svg>
                        )}
                      </>
                    ) : (
                      <div className="flex h-64 items-center justify-center text-xs text-slate-400">
                        Loading uploaded image...
                      </div>
                    )}
                  </div>
                </div>
              )}

              {(viewMode === 'split' || viewMode === 'annotated') && (
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-xs font-semibold text-[#1F2937]">
                    <span>AI Annotated Output (OpenCV + YOLO)</span>
                    <Badge variant="light" tone={annotatedUrl ? 'success' : 'warning'}>
                      {annotatedUrl ? 'Annotated' : 'Pending Model'}
                    </Badge>
                  </div>
                  <div className="flex min-h-64 items-center justify-center overflow-hidden rounded-2xl border border-slate-200 bg-[#F8FAFC]">
                    {annotatedUrl ? (
                      <img
                        src={annotatedUrl}
                        alt={`Annotated ${detail.device_name}`}
                        className="block h-auto w-full object-contain"
                      />
                    ) : (
                      <div className="p-6 text-center text-xs text-slate-500">
                        <CheckCircle2 className="mx-auto mb-2 h-6 w-6 text-slate-400" />
                        Annotated image is generated only when trained YOLO weights produce component detections.
                      </div>
                    )}
                  </div>
                </div>
              )}
            </div>
          </Card>

          <Card variant="light" title="Detected Class Counts" subtitle="Counts use the model's native class names.">
            {Object.keys(componentCounts).length ? (
              <div className="flex flex-wrap gap-2">
                {Object.entries(componentCounts).map(([name, count]) => (
                  <Badge key={name} variant="light" tone="info">{name}: {count}</Badge>
                ))}
              </div>
            ) : <p className="text-sm text-slate-500">No component counts are available.</p>}
          </Card>

          {/* Detected Components & Bounding Box Table */}
          <Card
            variant="light"
            title="Detected Electronic Components"
            subtitle={`Total Component Count: ${detail.total_component_count ?? components.length}`}
          >
            <DataTable
              variant="light"
              columns={columns}
              data={components}
              emptyMessage={
                detail.status === 'MODEL_UNAVAILABLE'
                  ? 'Model training or weight configuration is pending — no fake detections displayed.'
                  : 'No detections recorded for this image yet.'
              }
            />
          </Card>

          {/* Disclaimer: visual and recovery value estimates are rule-based approximations */}
          <p className="mt-3 text-xs text-slate-500">
            *Visual and recovery value estimates are rule-based approximations and do not guarantee
            electrical functionality, reusability or actual market value.
          </p>

          {/* Additional disclosure: visual condition assessments are preliminary image-based evaluations */}
          <p className="mt-2 text-xs text-slate-500">
            Visual condition assessments are preliminary image-based evaluations and do not establish
            electrical functionality. Physical inspection and bench testing may be required to confirm
            component reusability.
          </p>
        </>
      )}
    </div>
  );
}
