import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Cpu,
  Image as ImageIcon,
  Loader2,
  Play,
  Trash2,
} from 'lucide-react';
import { scanService } from '@/services/scanService';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { AlertBanner } from '@/components/common/AlertBanner';
import { ROUTES } from '@/utils/constants';
import { formatCurrency, formatDateTime, formatFileSize } from '@/utils/formatters';

const STATUS_BADGE_MAP = {
  UPLOADED: { label: 'Uploaded · Ready for AI', tone: 'info' },
  ANALYZED: { label: 'Analyzed', tone: 'success' },
  MODEL_UNAVAILABLE: { label: 'AI Model Unavailable', tone: 'warning' },
  FAILED: { label: 'Analysis Failed', tone: 'danger' },
};

export function UploadedScanCard({
  scan,
  analysisResult,
  isAnalyzing,
  onAnalyze,
  onDelete,
}) {
  const [imageUrl, setImageUrl] = useState(null);
  const [imageLoadError, setImageLoadError] = useState(false);

  useEffect(() => {
    let active = true;
    let objectUrl = null;

    scanService
      .fetchScanImageUrl(scan.id)
      .then((url) => {
        objectUrl = url;
        if (active) setImageUrl(url);
      })
      .catch(() => {
        if (active) setImageLoadError(true);
      });

    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [scan.id]);

  const statusMeta = STATUS_BADGE_MAP[scan.status] || { label: scan.status, tone: 'neutral' };
  const components = analysisResult?.components || [];

  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="grid gap-5 md:grid-cols-12">
        {/* Authenticated Secure Image Preview */}
        <div className="md:col-span-4">
          <div className="relative flex aspect-4/3 w-full items-center justify-center overflow-hidden rounded-xl border border-slate-200 bg-[#F8FAFC]">
            {imageUrl ? (
              <img
                src={imageUrl}
                alt={scan.board_name}
                className="h-full w-full object-cover"
              />
            ) : imageLoadError ? (
              <div className="p-4 text-center text-xs text-slate-400">
                <ImageIcon className="mx-auto mb-1 h-6 w-6" />
                Preview unavailable
              </div>
            ) : (
              <Loader2 className="h-6 w-6 animate-spin text-[#10B981]" />
            )}

            {isAnalyzing && (
              <div className="absolute inset-0 flex flex-col items-center justify-center bg-slate-950/60 text-white backdrop-blur-xs">
                <Loader2 className="h-7 w-7 animate-spin text-[#10B981]" />
                <span className="mt-2 text-xs font-semibold">Running AI Inspection...</span>
              </div>
            )}
          </div>
        </div>

        {/* Metadata, Status & Controls */}
        <div className="flex flex-col justify-between space-y-4 md:col-span-8">
          <div>
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <h3 className="text-base font-bold text-[#1F2937]">{scan.board_name}</h3>
                <p className="text-xs text-slate-500">
                  Category: <span className="font-semibold text-[#14532D]">{scan.board_type}</span> ·{' '}
                  {scan.image_filename}
                </p>
              </div>
              <Badge variant="light" tone={statusMeta.tone}>
                {statusMeta.label}
              </Badge>
            </div>

            <div className="mt-3 grid grid-cols-2 gap-2 rounded-xl border border-slate-100 bg-[#F8FAFC] p-3 text-xs sm:grid-cols-4">
              <div>
                <p className="text-slate-400">Size</p>
                <p className="font-semibold text-[#1F2937]">{formatFileSize(scan.file_size_bytes)}</p>
              </div>
              <div>
                <p className="text-slate-400">Dimensions</p>
                <p className="font-mono font-semibold text-[#1F2937]">
                  {scan.image_width && scan.image_height
                    ? `${scan.image_width}×${scan.image_height}`
                    : 'Verified'}
                </p>
              </div>
              <div>
                <p className="text-slate-400">Format</p>
                <p className="font-mono uppercase text-[#1F2937]">
                  {scan.mime_type?.replace('image/', '') || 'IMG'}
                </p>
              </div>
              <div>
                <p className="text-slate-400">Uploaded</p>
                <p className="text-[#1F2937]">{formatDateTime(scan.created_at)}</p>
              </div>
            </div>

            {/* Honest Status / Model Unavailability Banner */}
            {scan.status === 'MODEL_UNAVAILABLE' && (
              <AlertBanner
                variant="light"
                tone="warning"
                title="AI Model Unavailable — No Detections Generated"
                message={
                  scan.analysis_message ||
                  'Trained YOLO component detection weights are not currently loaded on the server. Your image has been safely stored without fabricated results.'
                }
                className="mt-3"
              />
            )}

            {scan.status === 'ANALYZED' && (
              <div className="mt-3 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-xs">
                  <span className="inline-flex items-center gap-1.5 font-bold text-[#14532D]">
                    <CheckCircle2 className="h-4 w-4 text-[#10B981]" />
                    {analysisResult
                      ? `Detected ${analysisResult.detected_count} component(s)`
                      : 'AI Analysis Completed'}
                  </span>
                  {analysisResult && (
                    <span className="font-mono font-bold text-[#14532D]">
                      Value estimate: {formatCurrency(analysisResult.recovery_summary?.total_estimated_value_usd || 0)}
                    </span>
                  )}
                </div>

                {analysisResult && (
                  <p className="text-[11px] text-slate-500">
                    Visual detection does not test electrical operation or prove reusability. Scores and value are estimates; bench testing is required.
                  </p>
                )}

                {Object.keys(analysisResult?.component_counts || {}).length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {Object.entries(analysisResult.component_counts).map(([name, count]) => (
                      <Badge key={name} variant="light" tone="info">{name}: {count}</Badge>
                    ))}
                  </div>
                )}

                {components.length > 0 && (
                  <div className="space-y-1.5">
                    {components.map((comp) => (
                      <div
                        key={comp.component_id}
                        className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-100 bg-[#F8FAFC] px-3 py-2 text-xs"
                      >
                        <span className="inline-flex items-center gap-1.5 font-semibold text-[#1F2937]">
                          <Cpu className="h-3.5 w-3.5 text-[#10B981]" />
                          {comp.label} · {comp.model_class || comp.category}
                        </span>
                        <div className="flex items-center gap-2">
                          <span>Visual estimate: {comp.reusability_score}/100</span>
                          <Badge variant="light" tone={comp.reusability_is_trained ? 'info' : 'warning'}>
                            {comp.reusability_is_trained ? comp.disposition : 'Heuristic only'}
                          </Badge>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {scan.status === 'FAILED' && (
              <AlertBanner
                variant="light"
                tone="error"
                title="Analysis Failed"
                message={scan.analysis_message || 'An error occurred during AI analysis.'}
                className="mt-3"
              />
            )}
          </div>

          {/* Action Buttons */}
          <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="brand"
                size="sm"
                icon={Play}
                isLoading={isAnalyzing}
                onClick={() => onAnalyze(scan.id)}
              >
                {scan.status === 'UPLOADED' ? 'Analyze Image' : 'Re-run AI Analysis'}
              </Button>

              {scan.status === 'ANALYZED' && (
                <Link to={`${ROUTES.CUSTOMER_ANALYSIS}?scanId=${scan.id}`}>
                  <Button variant="brandOutline" size="sm" iconRight={ArrowRight}>
                    Full Analysis Details
                  </Button>
                </Link>
              )}

              {scan.status === 'MODEL_UNAVAILABLE' && (
                <span className="inline-flex items-center gap-1 text-[11px] font-medium text-amber-700">
                  <AlertTriangle className="h-3.5 w-3.5" />
                  Stored safely; ready once weights load
                </span>
              )}
            </div>

            <Button
              variant="outline"
              size="sm"
              className="border-slate-200 text-rose-600 hover:bg-rose-50"
              icon={Trash2}
              disabled={isAnalyzing}
              onClick={() => onDelete(scan.id)}
            >
              Remove
            </Button>
          </div>
        </div>
      </div>
    </article>
  );
}
