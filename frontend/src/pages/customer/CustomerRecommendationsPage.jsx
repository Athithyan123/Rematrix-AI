import { useCallback, useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowRightCircle,
  BrainCircuit,
  CheckCircle2,
  Coins,
  Cpu,
  Download,
  Info,
  Layers,
  Recycle,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Trash2,
  Wrench,
} from 'lucide-react';
import { Badge } from '../../components/common/Badge';
import { Button } from '../../components/common/Button';
import { Card } from '../../components/common/Card';
import { DataTable } from '../../components/common/DataTable';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { ExplainabilityFeatureChart } from '../../components/charts/ExplainabilityFeatureChart';
import { assessmentService } from '../../services/assessmentService';
import { customerService } from '../../services/customerService';
import { recommendationService } from '../../services/recommendationService';
import { valuationService } from '../../services/valuationService';

const PATHWAY_STYLES = {
  Reuse: { tone: 'success', icon: CheckCircle2, label: 'Direct Reuse' },
  Refurbishment: { tone: 'info', icon: Sparkles, label: 'Refurbishment' },
  Repair: { tone: 'warning', icon: Wrench, label: 'Repair' },
  Recycling: { tone: 'neutral', icon: Recycle, label: 'Material Recycling' },
};

export function CustomerRecommendationsPage() {
  const [metadata, setMetadata] = useState(null);
  const [history, setHistory] = useState(null);
  const [scanComponents, setScanComponents] = useState([]);
  const [activeRec, setActiveRec] = useState(null);
  const [xaiMethod, setXaiMethod] = useState('shap');
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [importing, setImporting] = useState(false);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');

  const [form, setForm] = useState({
    component_name: 'Desktop x86 CPU',
    component_category: 'CPU',
    physical_condition: 'Good / Intact',
    functional_test_status: 'TEST_PASSED',
    reusability_assessment: 'Potentially Reusable',
    estimated_recovery_value_usd: 42.0,
    damage_indicator_count: 0,
    severe_damage_present: false,
    preferred_algorithm: 'auto',
    persist: true,
  });

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [metaData, histData, compsData] = await Promise.all([
        recommendationService.getMetadata(),
        recommendationService.getHistory(),
        customerService.listComponents().catch(() => []),
      ]);
      setMetadata(metaData);
      setHistory(histData);
      const compList = Array.isArray(compsData) ? compsData : compsData?.items || [];
      setScanComponents(compList);
      if (histData?.items?.length > 0 && !activeRec) {
        setActiveRec(histData.items[0]);
      }
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to load Explainable AI workspace.');
    } finally {
      setLoading(false);
    }
  }, [activeRec]);

  useEffect(() => {
    loadWorkspace();
  }, [loadWorkspace]);

  const handleImportLatestAssessment = async () => {
    setImporting(true);
    setError('');
    setNotice('');
    try {
      const data = await assessmentService.getHistory();
      const items = data?.items || [];
      if (items.length === 0) {
        setNotice('No condition assessments found yet. Run a component assessment first.');
        return;
      }
      const latest = items[0];
      const dmgCount = Array.isArray(latest.visible_damage_indicators)
        ? latest.visible_damage_indicators.length
        : 0;
      const severe = (latest.visible_damage_indicators || []).some((flag) =>
        ['burn_marks', 'pcb_delamination', 'cracked_casing'].includes(flag)
      );
      setForm((prev) => ({
        ...prev,
        component_name: latest.component_name,
        component_category: latest.component_category,
        physical_condition: latest.visual_condition || prev.physical_condition,
        reusability_assessment: latest.reusability_category || prev.reusability_assessment,
        functional_test_status:
          ['TEST_PASSED', 'TEST_MARGINAL', 'TEST_FAILED'].includes(latest.electrical_status)
            ? latest.electrical_status
            : 'NOT_VERIFIED_PHOTO_ONLY',
        damage_indicator_count: dmgCount,
        severe_damage_present: severe,
      }));
      setNotice(`Loaded inputs from latest condition assessment (${latest.component_name}).`);
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not import condition assessment.');
    } finally {
      setImporting(false);
    }
  };

  const handleImportLatestValuation = async () => {
    setImporting(true);
    setError('');
    setNotice('');
    try {
      const data = await valuationService.getHistory();
      const items = data?.estimates || [];
      if (items.length === 0) {
        setNotice('No saved recovery value estimates found yet. Run a valuation first.');
        return;
      }
      const latest = items[0];
      setForm((prev) => ({
        ...prev,
        component_name: latest.component_name,
        component_category: latest.component_category,
        physical_condition: latest.physical_condition,
        reusability_assessment: latest.reusability_assessment,
        functional_test_status: latest.functional_verification_status,
        estimated_recovery_value_usd: Number(latest.recommended_value_usd || 0),
      }));
      setNotice(`Loaded component & estimated value ($${latest.recommended_value_usd.toFixed(2)}) from valuation history.`);
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not import valuation estimate.');
    } finally {
      setImporting(false);
    }
  };

  const handleImportDetectedScanComponent = (comp) => {
    const score = Number(comp.reusability_score ?? 65);
    const cond =
      score >= 85
        ? 'Good / Intact'
        : score >= 65
        ? 'Minor Wear / Fair'
        : score >= 40
        ? 'Moderate Wear / Repairable'
        : 'Damaged / Poor';
    const reus =
      comp.disposition === 'DIRECT_REUSE'
        ? 'Potentially Reusable'
        : comp.disposition === 'REFURBISH'
        ? 'Potentially Repairable'
        : 'Suitable for Material Recovery';

    setForm((prev) => ({
      ...prev,
      component_name: comp.label || comp.category,
      component_category: comp.category || 'Circuit board',
      physical_condition: cond,
      reusability_assessment: reus,
      functional_test_status: 'NOT_VERIFIED_PHOTO_ONLY',
      estimated_recovery_value_usd: Number(comp.estimated_value_usd || 0),
      damage_indicator_count: comp.defect_probability >= 0.45 ? 1 : 0,
      severe_damage_present: comp.defect_probability >= 0.75,
    }));
    setNotice(`Loaded scan-detected component "${comp.label}" (${comp.device_name}) into form.`);
  };

  const handlePredictSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    setNotice('');
    try {
      const payload = {
        ...form,
        estimated_recovery_value_usd: Math.max(0, Number(form.estimated_recovery_value_usd) || 0),
        damage_indicator_count: Math.max(0, Number(form.damage_indicator_count) || 0),
      };
      const result = await recommendationService.predict(payload);
      setActiveRec(result);
      if (form.persist) {
        const refreshed = await recommendationService.getHistory();
        setHistory(refreshed);
      }
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to compute recovery recommendation.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteRecord = async (recId) => {
    setError('');
    try {
      await recommendationService.deleteRecommendation(recId);
      const refreshed = await recommendationService.getHistory();
      setHistory(refreshed);
      if (activeRec?.id === recId) {
        setActiveRec(refreshed.items?.[0] || null);
      }
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to delete recommendation.');
    }
  };

  if (loading) {
    return (
      <div className="flex min-h-[55vh] items-center justify-center">
        <LoadingSpinner size="lg" label="Loading Explainable AI recommendation engine..." />
      </div>
    );
  }

  const activeStyle =
    (activeRec && PATHWAY_STYLES[activeRec.recommended_pathway]) || PATHWAY_STYLES.Refurbishment;
  const ActiveIcon = activeStyle.icon;
  const chartData = activeRec
    ? xaiMethod === 'shap'
      ? activeRec.shap_feature_importance || []
      : activeRec.lime_local_explanation || []
    : [];

  const historyColumns = [
    {
      key: 'component_name',
      label: 'Component',
      render: (row) => (
        <div>
          <p className="font-semibold text-[#1F2937]">{row.component_name}</p>
          <p className="text-xs text-slate-500">
            {row.component_category} · ${Number(row.estimated_recovery_value_usd).toFixed(2)}
          </p>
        </div>
      ),
    },
    {
      key: 'recommended_pathway',
      label: 'Recommended Pathway',
      render: (row) => {
        const st = PATHWAY_STYLES[row.recommended_pathway] || PATHWAY_STYLES.Refurbishment;
        return (
          <Badge tone={st.tone} variant="light">
            {row.recommended_pathway}
          </Badge>
        );
      },
    },
    {
      key: 'confidence_score',
      label: 'Confidence',
      render: (row) => (
        <span className="font-semibold text-[#14532D]">
          {(row.confidence_score * 100).toFixed(1)}%
        </span>
      ),
    },
    {
      key: 'active_algorithm',
      label: 'Model Mode',
      render: (row) => (
        <Badge tone={row.is_trained_model ? 'success' : 'warning'} variant="light">
          {row.is_trained_model ? row.active_algorithm : 'Rule Prototype'}
        </Badge>
      ),
    },
    {
      key: 'actions',
      label: 'Delete',
      render: (row) => (
        <button
          type="button"
          onClick={(e) => {
            e.stopPropagation();
            handleDeleteRecord(row.id);
          }}
          className="inline-flex items-center gap-1 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1 text-xs font-medium text-rose-700 hover:bg-rose-100"
        >
          <Trash2 className="h-3.5 w-3.5" />
          Delete
        </button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-extrabold tracking-tight text-[#14532D]">
            Explainable AI &amp; Recovery Recommendations
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Recommend Reuse, Repair, Refurbishment, or Recycling pathways with transparent SHAP
            feature importance and LIME local explanations.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Badge tone={metadata?.is_trained_model ? 'success' : 'warning'} variant="light">
            {metadata?.is_trained_model
              ? `Trained ML Model (${metadata.active_algorithm})`
              : 'Rule-Based Prototype (Pending ML Training)'}
          </Badge>
        </div>
      </div>

      {/* Transparency / Prototype disclosure banner */}
      <div className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50/80 px-4 py-3 text-amber-950">
        <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
        <div className="text-xs leading-relaxed">
          <p className="font-bold text-amber-900">Model &amp; Explanation Transparency Notice</p>
          <p className="mt-0.5 text-amber-800">
            {activeRec?.transparency_notice || metadata?.prototype_disclosure}
          </p>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {notice && (
        <div className="flex items-center gap-2 rounded-xl border border-sky-200 bg-sky-50 px-4 py-3 text-sm text-sky-900">
          <Info className="h-4 w-4 shrink-0" />
          <span>{notice}</span>
        </div>
      )}

      {/* Input workbench */}
      <Card
        variant="light"
        title="Component Features for Recovery Pathway Classification"
        subtitle="Provide physical condition, functional test status, reusability grade, and estimated value — or import from recent assessments/valuations."
        headerAction={
          <div className="flex flex-wrap gap-2">
            <Button
              variant="brandOutline"
              size="sm"
              icon={Layers}
              isLoading={importing}
              onClick={handleImportLatestAssessment}
            >
              Import Latest Assessment
            </Button>
            <Button
              variant="brandOutline"
              size="sm"
              icon={Coins}
              isLoading={importing}
              onClick={handleImportLatestValuation}
            >
              Import Latest Valuation
            </Button>
          </div>
        }
      >
        <form onSubmit={handlePredictSubmit} className="space-y-4">
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Component Name
              </label>
              <input
                type="text"
                required
                minLength={2}
                value={form.component_name}
                onChange={(e) => setForm((p) => ({ ...p, component_name: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Component Category
              </label>
              <select
                value={form.component_category}
                onChange={(e) => setForm((p) => ({ ...p, component_category: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
              >
                {(metadata?.component_categories || []).map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Physical Condition
              </label>
              <select
                value={form.physical_condition}
                onChange={(e) => setForm((p) => ({ ...p, physical_condition: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
              >
                {(metadata?.physical_conditions || []).map((cond) => (
                  <option key={cond} value={cond}>
                    {cond}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Functional Test Status
              </label>
              <select
                value={form.functional_test_status}
                onChange={(e) => setForm((p) => ({ ...p, functional_test_status: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
              >
                {(metadata?.functional_test_statuses || []).map((opt) => (
                  <option key={opt.id} value={opt.id}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Reusability Assessment
              </label>
              <select
                value={form.reusability_assessment}
                onChange={(e) => setForm((p) => ({ ...p, reusability_assessment: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
              >
                {(metadata?.reusability_options || []).map((opt) => (
                  <option key={opt} value={opt}>
                    {opt}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Estimated Recovery Value ($)
              </label>
              <input
                type="number"
                min={0}
                step="0.01"
                value={form.estimated_recovery_value_usd}
                onChange={(e) =>
                  setForm((p) => ({ ...p, estimated_recovery_value_usd: e.target.value }))
                }
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                Damage Indicator Count
              </label>
              <input
                type="number"
                min={0}
                max={20}
                value={form.damage_indicator_count}
                onChange={(e) => setForm((p) => ({ ...p, damage_indicator_count: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
              />
            </div>

            <div>
              <label className="mb-1 block text-xs font-semibold text-slate-700">
                ML Backend Preference
              </label>
              <select
                value={form.preferred_algorithm}
                onChange={(e) => setForm((p) => ({ ...p, preferred_algorithm: e.target.value }))}
                className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
              >
                <option value="auto">Auto (RF / XGBoost / Prototype)</option>
                <option value="random_forest">Random Forest (when trained)</option>
                <option value="xgboost">XGBoost (when trained)</option>
              </select>
            </div>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-4 border-t border-slate-200 pt-3">
            <div className="flex flex-wrap items-center gap-5">
              <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700">
                <input
                  type="checkbox"
                  checked={form.severe_damage_present}
                  onChange={(e) =>
                    setForm((p) => ({ ...p, severe_damage_present: e.target.checked }))
                  }
                  className="h-4 w-4 rounded border-slate-300 text-[#14532D] focus:ring-[#10B981]"
                />
                Severe structural / thermal damage present
              </label>
              <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700">
                <input
                  type="checkbox"
                  checked={form.persist}
                  onChange={(e) => setForm((p) => ({ ...p, persist: e.target.checked }))}
                  className="h-4 w-4 rounded border-slate-300 text-[#14532D] focus:ring-[#10B981]"
                />
                Save recommendation to MongoDB history
              </label>
            </div>

            <Button type="submit" variant="brand" icon={BrainCircuit} isLoading={submitting}>
              Recommend &amp; Explain Pathway
            </Button>
          </div>
        </form>

        {scanComponents.length > 0 && (
          <div className="mt-4 border-t border-slate-200 pt-3">
            <p className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
              Quick Load from Scan Detections
            </p>
            <div className="flex flex-wrap gap-2">
              {scanComponents.slice(0, 6).map((comp) => (
                <button
                  key={comp.id}
                  type="button"
                  onClick={() => handleImportDetectedScanComponent(comp)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-[#F8FAFC] px-3 py-1.5 text-xs font-medium text-[#1F2937] hover:border-[#10B981] hover:bg-emerald-50"
                >
                  <Cpu className="h-3.5 w-3.5 text-[#10B981]" />
                  {comp.label} ({comp.device_name})
                </button>
              ))}
            </div>
          </div>
        )}
      </Card>

      {/* Active Recommendation Result & SHAP/LIME Visualization */}
      {activeRec ? (
        <div className="space-y-6">
          <div className="grid gap-6 lg:grid-cols-12">
            {/* Summary & Class Distribution */}
            <Card
              variant="light"
              title={activeRec.component_name}
              subtitle={`${activeRec.component_category} · ${activeRec.physical_condition}`}
              headerAction={
                <Badge variant="light" tone={activeStyle.tone}>
                  {activeRec.recommended_pathway}
                </Badge>
              }
              className="lg:col-span-5"
            >
              <div className="space-y-4">
                <div className="flex items-center justify-between rounded-2xl border border-emerald-200 bg-emerald-50/70 p-4">
                  <div className="flex items-center gap-3">
                    <div className="rounded-xl bg-[#14532D] p-2.5 text-white">
                      <ActiveIcon className="h-6 w-6" />
                    </div>
                    <div>
                      <p className="text-xs font-semibold uppercase tracking-wider text-[#14532D]">
                        Recommended Pathway
                      </p>
                      <p className="text-xl font-extrabold text-[#14532D]">
                        {activeRec.recommended_pathway}
                      </p>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-slate-600">Confidence</p>
                    <p className="text-xl font-extrabold text-[#1F2937]">
                      {(activeRec.confidence_score * 100).toFixed(1)}%
                    </p>
                  </div>
                </div>

                <p className="text-xs leading-relaxed text-slate-700">
                  {activeRec.explanation_summary}
                </p>

                <div>
                  <p className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                    Pathway Suitability Distribution
                  </p>
                  <div className="space-y-2">
                    {(metadata?.recovery_categories || ['Reuse', 'Refurbishment', 'Repair', 'Recycling']).map(
                      (cat) => {
                        const prob = Number(activeRec.class_probabilities?.[cat] || 0);
                        const pct = Math.round(prob * 1000) / 10;
                        const isWinner = cat === activeRec.recommended_pathway;
                        return (
                          <div key={cat}>
                            <div className="mb-1 flex justify-between text-xs">
                              <span className={isWinner ? 'font-bold text-[#14532D]' : 'text-slate-600'}>
                                {cat}
                              </span>
                              <span className="font-semibold text-[#1F2937]">{pct.toFixed(1)}%</span>
                            </div>
                            <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                              <div
                                className={`h-full rounded-full ${
                                  isWinner ? 'bg-[#10B981]' : 'bg-slate-300'
                                }`}
                                style={{ width: `${Math.min(100, Math.max(2, pct))}%` }}
                              />
                            </div>
                          </div>
                        );
                      }
                    )}
                  </div>
                </div>

                <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-3">
                  <p className="flex items-center gap-1.5 text-xs font-bold text-[#14532D]">
                    <ArrowRightCircle className="h-4 w-4 text-[#10B981]" />
                    Recommended Next Action
                  </p>
                  <p className="mt-1 text-xs leading-relaxed text-slate-700">
                    {activeRec.recommended_next_action}
                  </p>
                </div>
              </div>
            </Card>

            {/* SHAP & LIME Explanation Chart + Factors */}
            <Card
              variant="light"
              title={`${xaiMethod === 'shap' ? 'SHAP Feature Importance' : 'LIME Local Explanation'}`}
              subtitle={
                xaiMethod === 'shap'
                  ? `Method: ${activeRec.shap_method}`
                  : `Method: ${activeRec.lime_method}`
              }
              headerAction={
                <div className="inline-flex rounded-xl border border-slate-200 bg-[#F8FAFC] p-1">
                  <button
                    type="button"
                    onClick={() => setXaiMethod('shap')}
                    className={`rounded-lg px-3 py-1 text-xs font-semibold transition-colors ${
                      xaiMethod === 'shap'
                        ? 'bg-[#14532D] text-white'
                        : 'text-slate-600 hover:text-[#14532D]'
                    }`}
                  >
                    SHAP Importance
                  </button>
                  <button
                    type="button"
                    onClick={() => setXaiMethod('lime')}
                    className={`rounded-lg px-3 py-1 text-xs font-semibold transition-colors ${
                      xaiMethod === 'lime'
                        ? 'bg-[#14532D] text-white'
                        : 'text-slate-600 hover:text-[#14532D]'
                    }`}
                  >
                    LIME Local Rules
                  </button>
                </div>
              }
              className="lg:col-span-7"
            >
              <ExplainabilityFeatureChart variant="light" data={chartData} />

              <div className="mt-4 border-t border-slate-200 pt-4">
                <p className="mb-2 text-xs font-bold uppercase tracking-wider text-slate-500">
                  Important Decision Factors
                </p>
                <div className="grid gap-2 sm:grid-cols-2">
                  {(activeRec.important_decision_factors || []).map((item, i) => (
                    <div
                      key={i}
                      className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-3 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-bold text-[#1F2937]">{item.factor}</span>
                        <Badge
                          variant="light"
                          tone={item.direction === 'SUPPORTS' ? 'success' : 'danger'}
                        >
                          {item.impact >= 0 ? `+${item.impact.toFixed(3)}` : item.impact.toFixed(3)}
                        </Badge>
                      </div>
                      <p className="mt-1 text-slate-600">{item.summary}</p>
                    </div>
                  ))}
                </div>
              </div>
            </Card>
          </div>
        </div>
      ) : (
        <Card variant="light">
          <div className="py-10 text-center">
            <BrainCircuit className="mx-auto h-10 w-10 text-slate-400" />
            <p className="mt-3 text-sm font-semibold text-[#1F2937]">
              No Saved Recommendations Yet
            </p>
            <p className="mt-1 text-xs text-slate-500">
              Submit the form above or import an assessment/valuation to inspect SHAP and LIME explanations.
            </p>
          </div>
        </Card>
      )}

      {/* Recommendation History */}
      <Card
        variant="light"
        title="Explainable Recommendation History"
        subtitle="Click any row to inspect its SHAP/LIME feature explanations and recommended next action."
        headerAction={
          <Button variant="brandOutline" size="sm" icon={RefreshCw} onClick={loadWorkspace}>
            Refresh
          </Button>
        }
      >
        <div className="mb-4 grid gap-3 sm:grid-cols-5">
          <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] px-4 py-2.5">
            <p className="text-[11px] text-slate-500">Total Saved</p>
            <p className="text-base font-extrabold text-[#1F2937]">
              {history?.total_recommendations || 0}
            </p>
          </div>
          {['Reuse', 'Refurbishment', 'Repair', 'Recycling'].map((cat) => (
            <div key={cat} className="rounded-xl border border-slate-200 bg-[#F8FAFC] px-4 py-2.5">
              <p className="text-[11px] text-slate-500">{cat}</p>
              <p className="text-base font-extrabold text-[#14532D]">
                {history?.pathway_distribution?.[cat] || 0}
              </p>
            </div>
          ))}
        </div>

        <DataTable
          variant="light"
          columns={historyColumns}
          data={history?.items || []}
          onRowClick={(row) => setActiveRec(row)}
          emptyMessage="No saved recommendations recorded yet."
        />
      </Card>
    </div>
  );
}
