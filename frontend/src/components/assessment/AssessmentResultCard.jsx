import { useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Cpu,
  Image as ImageIcon,
  Info,
  Wrench,
  Zap,
} from 'lucide-react';
import { assessmentService } from '@/services/assessmentService';
import { Badge } from '@/components/common/Badge';
import { Card } from '@/components/common/Card';
import { AlertBanner } from '@/components/common/AlertBanner';
import { formatDateTime, formatScore } from '@/utils/formatters';

const CATEGORY_TONES = {
  'Potentially Reusable': 'success',
  'Requires Inspection': 'info',
  'Potentially Repairable': 'warning',
  'Suitable for Material Recovery': 'danger',
};

const ELECTRICAL_BADGE = {
  NOT_VERIFIED_PHOTO_ONLY: { label: 'Not Electrically Tested (Photo Only)', tone: 'warning' },
  TEST_PASSED: { label: 'Functional Test: PASSED', tone: 'success' },
  TEST_MARGINAL: { label: 'Functional Test: MARGINAL', tone: 'warning' },
  TEST_FAILED: { label: 'Functional Test: FAILED', tone: 'danger' },
};

export function AssessmentResultCard({ assessment }) {
  const [imageUrl, setImageUrl] = useState(null);

  useEffect(() => {
    let active = true;
    let objectUrl = null;
    setImageUrl(null);

    if (!assessment?.has_image) return undefined;

    assessmentService
      .fetchImageUrl(assessment.id)
      .then((url) => {
        objectUrl = url;
        if (active) setImageUrl(url);
      })
      .catch(() => {});

    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [assessment?.id, assessment?.has_image]);

  if (!assessment) return null;

  const categoryTone = CATEGORY_TONES[assessment.reusability_category] || 'neutral';
  const elecMeta = ELECTRICAL_BADGE[assessment.electrical_status] || {
    label: assessment.electrical_status,
    tone: 'neutral',
  };
  const confidencePct = Math.round(Number(assessment.confidence_score || 0) * 100);
  const features = assessment.extracted_image_features || {};

  return (
    <Card
      variant="light"
      title={assessment.component_name}
      subtitle={`Category: ${assessment.component_category} · Assessed ${formatDateTime(assessment.created_at)}`}
      headerAction={
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="light" tone={assessment.is_trained_model ? 'success' : 'warning'}>
            {assessment.is_trained_model ? 'Trained Model' : 'Prototype (Pending Training)'}
          </Badge>
          <Badge variant="light" tone={categoryTone}>
            {assessment.reusability_category}
          </Badge>
        </div>
      }
    >
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Component Image */}
        <div className="lg:col-span-4">
          <div className="flex aspect-4/3 items-center justify-center overflow-hidden rounded-2xl border border-slate-200 bg-[#F8FAFC]">
            {imageUrl ? (
              <img
                src={imageUrl}
                alt={assessment.component_name}
                className="h-full w-full object-cover"
              />
            ) : (
              <div className="p-6 text-center text-xs text-slate-400">
                <ImageIcon className="mx-auto mb-2 h-8 w-8" />
                {assessment.has_image ? 'Loading component image...' : 'No component image uploaded'}
              </div>
            )}
          </div>

          {features.opencv_available && (
            <div className="mt-3 grid grid-cols-2 gap-2 rounded-xl border border-slate-100 bg-[#F8FAFC] p-3 text-[11px]">
              <div>
                <p className="text-slate-400">Burn Mask Ratio</p>
                <p className="font-mono font-semibold text-[#1F2937]">
                  {(Number(features.dark_burn_pixel_ratio || 0) * 100).toFixed(1)}%
                </p>
              </div>
              <div>
                <p className="text-slate-400">Oxidation Tint</p>
                <p className="font-mono font-semibold text-[#1F2937]">
                  {(Number(features.oxidation_tint_ratio || 0) * 100).toFixed(1)}%
                </p>
              </div>
              <div>
                <p className="text-slate-400">Edge Density</p>
                <p className="font-mono font-semibold text-[#1F2937]">
                  {(Number(features.edge_density || 0) * 100).toFixed(1)}%
                </p>
              </div>
              <div>
                <p className="text-slate-400">Sharpness</p>
                <p className="font-mono font-semibold text-[#1F2937]">{features.laplacian_sharpness}</p>
              </div>
            </div>
          )}
        </div>

        {/* Assessment Details */}
        <div className="space-y-4 lg:col-span-8">
          {/* Separated Physical vs Electrical Verification */}
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-3.5">
              <p className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
                <Cpu className="h-3.5 w-3.5 text-[#14532D]" />
                Physical / Visual Condition
              </p>
              <p className="mt-1.5 text-sm font-bold text-[#1F2937]">{assessment.visual_condition}</p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-3.5">
              <p className="flex items-center gap-1.5 text-xs font-semibold text-slate-500">
                <Zap className="h-3.5 w-3.5 text-amber-600" />
                Functional / Electrical Verification
              </p>
              <div className="mt-1.5">
                <Badge variant="light" tone={elecMeta.tone}>
                  {elecMeta.label}
                </Badge>
              </div>
            </div>
          </div>

          {/* Reusability Category & Confidence Score */}
          <div className="rounded-xl border border-slate-200 bg-white p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <p className="text-xs font-semibold text-slate-500">Reusability Assessment Category</p>
                <p className="mt-0.5 text-lg font-extrabold text-[#14532D]">
                  {assessment.reusability_category}
                </p>
              </div>
              <div className="text-right">
                <p className="text-xs font-semibold text-slate-500">Confidence Score</p>
                <p className="font-mono text-lg font-extrabold text-[#1F2937]">
                  {formatScore(assessment.confidence_score, true)}
                </p>
              </div>
            </div>
            <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-slate-100">
              <div
                className="h-full rounded-full bg-[#10B981] transition-all duration-300"
                style={{ width: `${Math.min(100, Math.max(0, confidencePct))}%` }}
              />
            </div>
          </div>

          {/* Explanation */}
          <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4">
            <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-slate-600">
              <Info className="h-3.5 w-3.5 text-[#10B981]" />
              Explanation
            </p>
            <p className="mt-1.5 text-sm leading-relaxed text-[#1F2937]">{assessment.explanation}</p>
          </div>

          {/* Suggested Next Action */}
          <div className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-4">
            <p className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wider text-[#14532D]">
              {assessment.reusability_category === 'Potentially Repairable' ? (
                <Wrench className="h-3.5 w-3.5 text-[#10B981]" />
              ) : assessment.reusability_category === 'Suitable for Material Recovery' ? (
                <AlertTriangle className="h-3.5 w-3.5 text-rose-600" />
              ) : (
                <CheckCircle2 className="h-3.5 w-3.5 text-[#10B981]" />
              )}
              Suggested Next Action
            </p>
            <p className="mt-1.5 flex items-start gap-2 text-sm font-medium text-[#14532D]">
              <ArrowRight className="mt-0.5 h-4 w-4 shrink-0 text-[#10B981]" />
              <span>{assessment.suggested_next_action}</span>
            </p>
          </div>

          {!assessment.functional_test_info?.test_performed && (
            <AlertBanner
              variant="light"
              tone="info"
              title="Visual Assessment Notice"
              message="A photograph cannot establish whether an electronic component is electrically functional. Run bench testing before placing into active service."
            />
          )}
        </div>
      </div>
    </Card>
  );
}
