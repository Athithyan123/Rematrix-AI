import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertTriangle,
  Calendar,
  Coins,
  Database,
  DollarSign,
  Download,
  Info,
  Layers,
  Plus,
  Recycle,
  RefreshCw,
  ShieldAlert,
  Trash2,
  Wrench,
} from 'lucide-react';
import { Badge } from '../../components/common/Badge';
import { Button } from '../../components/common/Button';
import { Card } from '../../components/common/Card';
import { DataTable } from '../../components/common/DataTable';
import { LoadingSpinner } from '../../components/common/LoadingSpinner';
import { MetricCard } from '../../components/common/MetricCard';
import { RecoveryComparisonChart } from '../../components/charts/customer/RecoveryComparisonChart';
import { assessmentService } from '../../services/assessmentService';
import { customerService } from '../../services/customerService';
import { valuationService } from '../../services/valuationService';

const DEFAULT_ROW = () => ({
  key: `${Date.now()}-${Math.random().toString(16).slice(2, 8)}`,
  component_name: '',
  component_category: 'RAM',
  quantity: 1,
  physical_condition: 'Minor Wear / Fair',
  reusability_assessment: 'Requires Inspection',
  functional_verification_status: 'NOT_VERIFIED_PHOTO_ONLY',
  price_reference_id: '',
});

const MAP_CONDITION_FROM_SCORE = (score) => {
  if (score >= 85) return 'Good / Intact';
  if (score >= 65) return 'Minor Wear / Fair';
  if (score >= 40) return 'Moderate Wear / Repairable';
  if (score >= 20) return 'Damaged / Poor';
  return 'Severe Physical Damage';
};

export function CustomerRecoveryValuePage() {
  const [metadata, setMetadata] = useState(null);
  const [references, setReferences] = useState([]);
  const [history, setHistory] = useState(null);
  const [rows, setRows] = useState([
    {
      ...DEFAULT_ROW(),
      component_name: 'DDR4 Memory Module',
      component_category: 'RAM',
      quantity: 2,
      physical_condition: 'Good / Intact',
      reusability_assessment: 'Potentially Reusable',
      functional_verification_status: 'NOT_VERIFIED_PHOTO_ONLY',
    },
  ]);
  const [persistEstimate, setPersistEstimate] = useState(true);
  const [batchResult, setBatchResult] = useState(null);
  const [selectedDetailIndex, setSelectedDetailIndex] = useState(0);
  const [loading, setLoading] = useState(true);
  const [calculating, setCalculating] = useState(false);
  const [importing, setImporting] = useState(false);
  const [showRefCatalog, setShowRefCatalog] = useState(false);
  const [statusNotice, setStatusNotice] = useState('');
  const [error, setError] = useState('');

  const loadInitialData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [metaData, refList, histData] = await Promise.all([
        valuationService.getMetadata(),
        valuationService.listReferences(),
        valuationService.getHistory(),
      ]);
      setMetadata(metaData);
      setReferences(refList || []);
      setHistory(histData);
    } catch (err) {
      setError(err?.response?.data?.detail || 'Failed to load recovery valuation workspace.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadInitialData();
  }, [loadInitialData]);

  const refById = useMemo(() => {
    const map = {};
    for (const ref of references) {
      map[ref.id] = ref;
    }
    return map;
  }, [references]);

  const handleRowChange = (key, field, value) => {
    setRows((prev) =>
      prev.map((row) => {
        if (row.key !== key) return row;
        const updated = { ...row, [field]: value };
        if (field === 'component_category') {
          updated.price_reference_id = '';
        }
        return updated;
      })
    );
  };

  const handleAddRow = () => {
    setRows((prev) => [...prev, DEFAULT_ROW()]);
  };

  const handleRemoveRow = (key) => {
    setRows((prev) => (prev.length > 1 ? prev.filter((r) => r.key !== key) : prev));
  };

  const handleImportDetectedComponents = async () => {
    setImporting(true);
    setError('');
    setStatusNotice('');
    try {
      const data = await customerService.listComponents();
      const items = Array.isArray(data) ? data : data?.items || [];
      if (items.length === 0) {
        setStatusNotice('No detected PCB components found in your account yet. Upload and analyze an image first.');
        return;
      }
      const mapped = items.slice(0, 20).map((item, idx) => ({
        key: `det-${item.id || idx}-${Date.now()}`,
        component_name: item.label || item.component_name || item.category || 'Detected Component',
        component_category: item.category || item.component_type || 'Circuit board',
        quantity: 1,
        physical_condition: MAP_CONDITION_FROM_SCORE(item.reusability_score ?? 65),
        reusability_assessment:
          item.disposition === 'DIRECT_REUSE' || item.recommended_action === 'DIRECT_REUSE'
            ? 'Potentially Reusable'
            : item.disposition === 'REFURBISH' || item.recommended_action === 'REFURBISH'
            ? 'Potentially Repairable'
            : 'Suitable for Material Recovery',
        functional_verification_status: 'NOT_VERIFIED_PHOTO_ONLY',
        price_reference_id: '',
      }));
      setRows(mapped);
      setStatusNotice(`Imported ${mapped.length} detected component(s) from your scan history.`);
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not import detected components.');
    } finally {
      setImporting(false);
    }
  };

  const handleImportAssessedComponents = async () => {
    setImporting(true);
    setError('');
    setStatusNotice('');
    try {
      const data = await assessmentService.getHistory();
      const items = data?.items || [];
      if (items.length === 0) {
        setStatusNotice('No saved condition assessments found yet.');
        return;
      }
      const mapped = items.slice(0, 20).map((item, idx) => ({
        key: `assess-${item.id || idx}-${Date.now()}`,
        component_name: item.component_name,
        component_category: item.component_category,
        quantity: 1,
        physical_condition: item.visual_condition || 'Minor Wear / Fair',
        reusability_assessment: item.reusability_category || 'Requires Inspection',
        functional_verification_status:
          item.electrical_status === 'TEST_PASSED' ||
          item.electrical_status === 'TEST_MARGINAL' ||
          item.electrical_status === 'TEST_FAILED'
            ? item.electrical_status
            : 'NOT_VERIFIED_PHOTO_ONLY',
        price_reference_id: '',
      }));
      setRows(mapped);
      setStatusNotice(`Imported ${mapped.length} component condition assessment(s).`);
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not import condition assessments.');
    } finally {
      setImporting(false);
    }
  };

  const handleEstimateSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setStatusNotice('');

    const sanitized = rows
      .filter((r) => r.component_name.trim().length >= 2)
      .map((r) => ({
        component_name: r.component_name.trim(),
        component_category: r.component_category,
        quantity: Math.max(1, Number(r.quantity) || 1),
        physical_condition: r.physical_condition,
        reusability_assessment: r.reusability_assessment,
        functional_verification_status: r.functional_verification_status,
        price_reference_id: r.price_reference_id ? r.price_reference_id : null,
      }));

    if (sanitized.length === 0) {
      setError('Please provide a valid component name (at least 2 characters) for at least one item.');
      return;
    }

    setCalculating(true);
    try {
      const result = await valuationService.estimateBatch(sanitized, persistEstimate);
      setBatchResult(result);
      setSelectedDetailIndex(0);
      if (persistEstimate) {
        const refreshedHistory = await valuationService.getHistory();
        setHistory(refreshedHistory);
      }
    } catch (err) {
      setError(err?.response?.data?.detail || 'Recovery value calculation failed.');
    } finally {
      setCalculating(false);
    }
  };

  const handleDeleteHistory = async (estimateId) => {
    setError('');
    try {
      await valuationService.deleteEstimate(estimateId);
      const refreshed = await valuationService.getHistory();
      setHistory(refreshed);
    } catch (err) {
      setError(err?.response?.data?.detail || 'Could not delete estimate record.');
    }
  };

  if (loading) {
    return (
      <div className="flex min-h-[55vh] items-center justify-center">
        <LoadingSpinner size="lg" label="Loading valuation engine and reference prices..." />
      </div>
    );
  }

  const activeDetail = batchResult?.estimates?.[selectedDetailIndex] || null;

  const resultColumns = [
    {
      key: 'component_name',
      label: 'Component',
      render: (row) => (
        <div>
          <p className="font-semibold text-[#1F2937]">{row.component_name}</p>
          <p className="text-xs text-slate-500">{row.component_category}</p>
        </div>
      ),
    },
    {
      key: 'quantity',
      label: 'Qty',
      render: (row) => <span className="font-semibold text-[#1F2937]">{row.quantity}</span>,
    },
    {
      key: 'reuse_value_usd',
      label: 'Reuse Est.',
      render: (row) => (
        <span className="font-semibold text-[#14532D]">${row.reuse_value_usd.toFixed(2)}</span>
      ),
    },
    {
      key: 'repair_value_usd',
      label: 'Repair Est.',
      render: (row) => (
        <span className="font-semibold text-emerald-700">${row.repair_value_usd.toFixed(2)}</span>
      ),
    },
    {
      key: 'material_recovery_value_usd',
      label: 'Material Est.',
      render: (row) => (
        <span className="font-medium text-slate-600">
          ${row.material_recovery_value_usd.toFixed(2)}
        </span>
      ),
    },
    {
      key: 'recommended_pathway',
      label: 'Recommended Total',
      render: (row) => (
        <div>
          <p className="font-bold text-[#1F2937]">${row.recommended_value_usd.toFixed(2)}</p>
          <p className="text-[11px] text-slate-500">
            {row.recommended_pathway} ({row.uncertainty_low_usd.toFixed(2)}–{row.uncertainty_high_usd.toFixed(2)})
          </p>
        </div>
      ),
    },
  ];

  const historyColumns = [
    {
      key: 'component_name',
      label: 'Component',
      render: (row) => (
        <div>
          <p className="font-semibold text-[#1F2937]">{row.component_name}</p>
          <p className="text-xs text-slate-500">
            {row.component_category} · Qty {row.quantity}
          </p>
        </div>
      ),
    },
    {
      key: 'reuse_value_usd',
      label: 'Reuse',
      render: (row) => <span className="text-[#14532D] font-medium">${row.reuse_value_usd.toFixed(2)}</span>,
    },
    {
      key: 'repair_value_usd',
      label: 'Repair',
      render: (row) => <span className="text-emerald-700 font-medium">${row.repair_value_usd.toFixed(2)}</span>,
    },
    {
      key: 'material_recovery_value_usd',
      label: 'Material',
      render: (row) => <span className="text-slate-600">${row.material_recovery_value_usd.toFixed(2)}</span>,
    },
    {
      key: 'recommended_value_usd',
      label: 'Total Est.',
      render: (row) => (
        <div>
          <span className="font-bold text-[#1F2937]">${row.recommended_value_usd.toFixed(2)}</span>
          <p className="text-[11px] text-slate-400">{row.estimation_date}</p>
        </div>
      ),
    },
    {
      key: 'is_demonstration_data',
      label: 'Pricing Basis',
      render: (row) => (
        <Badge tone={row.is_demonstration_data ? 'warning' : 'success'} variant="light">
          {row.is_demonstration_data ? `Demo (${row.price_reference_date})` : 'Verified Ref'}
        </Badge>
      ),
    },
    {
      key: 'actions',
      label: 'Remove',
      render: (row) => (
        <button
          type="button"
          onClick={() => handleDeleteHistory(row.id)}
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
            Recovery Value Estimation
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Compare potential Reuse, Repair/Refurbishment, and Material Recovery economic value using
            documented, dated reference market pricing and uncertainty bounds.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Badge tone={metadata?.is_trained_regression_model ? 'success' : 'info'} variant="light">
            {metadata?.is_trained_regression_model
              ? 'Trained Regression Model Active'
              : 'Parametric Baseline (Regression Pending Training)'}
          </Badge>
          <Badge tone="warning" variant="light">
            Sample Demonstration Prices
          </Badge>
        </div>
      </div>

      {/* Explicit non-guarantee & demonstration data banner */}
      <div className="grid gap-3 md:grid-cols-2">
        <div className="flex items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-amber-950">
          <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
          <div className="text-xs leading-relaxed">
            <p className="font-bold text-amber-900">Not a Guaranteed Selling Price</p>
            <p className="mt-0.5 text-amber-800">
              {metadata?.non_guarantee_disclaimer ||
                'Estimated recovery values are analytical projections and are NOT a guaranteed selling price, buyer offer, or financial appraisal.'}
            </p>
          </div>
        </div>

        <div className="flex items-start gap-3 rounded-2xl border border-emerald-200 bg-emerald-50/70 px-4 py-3 text-[#14532D]">
          <Database className="mt-0.5 h-5 w-5 shrink-0 text-[#10B981]" />
          <div className="text-xs leading-relaxed">
            <p className="font-bold">Documented Demonstration Price Basis</p>
            <p className="mt-0.5 text-slate-700">
              {metadata?.demonstration_data_notice ||
                'Sample reference unit prices are explicitly labeled as demonstration data with catalog version dates.'}
            </p>
          </div>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          <AlertTriangle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {statusNotice && (
        <div className="flex items-center gap-2 rounded-xl border border-sky-200 bg-sky-50 px-4 py-3 text-sm text-sky-900">
          <Info className="h-4 w-4 shrink-0" />
          <span>{statusNotice}</span>
        </div>
      )}

      {/* Estimator Input Workbench */}
      <Card
        variant="light"
        title="Component Valuation Inputs"
        subtitle="Enter identified components or import directly from your scan detections and condition assessments."
        headerAction={
          <div className="flex flex-wrap gap-2">
            <Button
              variant="brandOutline"
              size="sm"
              icon={Download}
              isLoading={importing}
              onClick={handleImportDetectedComponents}
            >
              Import Detected
            </Button>
            <Button
              variant="brandOutline"
              size="sm"
              icon={Layers}
              isLoading={importing}
              onClick={handleImportAssessedComponents}
            >
              Import Assessments
            </Button>
            <Button
              variant="brandOutline"
              size="sm"
              icon={Database}
              onClick={() => setShowRefCatalog((prev) => !prev)}
            >
              {showRefCatalog ? 'Hide Reference Prices' : 'View Reference Prices'}
            </Button>
          </div>
        }
      >
        <form onSubmit={handleEstimateSubmit} className="space-y-4">
          <div className="space-y-3">
            {rows.map((row, idx) => {
              const matchingRefs = references.filter(
                (r) =>
                  r.component_category.toLowerCase() === row.component_category.toLowerCase()
              );
              const selectedRef =
                (row.price_reference_id && refById[row.price_reference_id]) || matchingRefs[0];

              return (
                <div
                  key={row.key}
                  className="rounded-xl border border-slate-200 bg-[#F8FAFC] p-4"
                >
                  <div className="mb-3 flex items-center justify-between">
                    <span className="text-xs font-bold uppercase tracking-wider text-[#14532D]">
                      Component #{idx + 1}
                    </span>
                    <div className="flex items-center gap-2">
                      {selectedRef && (
                        <span className="text-[11px] text-slate-500">
                          Ref Reuse ${selectedRef.reuse_reference_unit_usd.toFixed(2)} · Demo ({selectedRef.reference_date})
                        </span>
                      )}
                      {rows.length > 1 && (
                        <button
                          type="button"
                          onClick={() => handleRemoveRow(row.key)}
                          className="rounded-lg border border-rose-200 bg-white px-2 py-1 text-xs font-medium text-rose-600 hover:bg-rose-50"
                        >
                          Remove
                        </button>
                      )}
                    </div>
                  </div>

                  <div className="grid gap-3 md:grid-cols-3 lg:grid-cols-6">
                    <div className="lg:col-span-2">
                      <label className="mb-1 block text-xs font-semibold text-slate-700">
                        Component Name
                      </label>
                      <input
                        type="text"
                        required
                        minLength={2}
                        value={row.component_name}
                        onChange={(e) =>
                          handleRowChange(row.key, 'component_name', e.target.value)
                        }
                        placeholder="e.g. DDR4 8GB DIMM"
                        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
                      />
                    </div>

                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-700">
                        Category
                      </label>
                      <select
                        value={row.component_category}
                        onChange={(e) =>
                          handleRowChange(row.key, 'component_category', e.target.value)
                        }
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
                        Quantity
                      </label>
                      <input
                        type="number"
                        min={1}
                        max={10000}
                        value={row.quantity}
                        onChange={(e) =>
                          handleRowChange(row.key, 'quantity', Math.max(1, Number(e.target.value) || 1))
                        }
                        className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
                      />
                    </div>

                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-700">
                        Physical Condition
                      </label>
                      <select
                        value={row.physical_condition}
                        onChange={(e) =>
                          handleRowChange(row.key, 'physical_condition', e.target.value)
                        }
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
                        Reusability Assessment
                      </label>
                      <select
                        value={row.reusability_assessment}
                        onChange={(e) =>
                          handleRowChange(row.key, 'reusability_assessment', e.target.value)
                        }
                        className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
                      >
                        {(metadata?.reusability_options || []).map((opt) => (
                          <option key={opt} value={opt}>
                            {opt}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>

                  <div className="mt-3 grid gap-3 md:grid-cols-2">
                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-700">
                        Functional Verification Status
                      </label>
                      <select
                        value={row.functional_verification_status}
                        onChange={(e) =>
                          handleRowChange(
                            row.key,
                            'functional_verification_status',
                            e.target.value
                          )
                        }
                        className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
                      >
                        {(metadata?.functional_verification_statuses || []).map((opt) => (
                          <option key={opt.id} value={opt.id}>
                            {opt.label}
                          </option>
                        ))}
                      </select>
                    </div>

                    <div>
                      <label className="mb-1 block text-xs font-semibold text-slate-700">
                        Reference Market Price Benchmark
                      </label>
                      <select
                        value={row.price_reference_id}
                        onChange={(e) =>
                          handleRowChange(row.key, 'price_reference_id', e.target.value)
                        }
                        className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
                      >
                        <option value="">
                          Category Default ({selectedRef?.item_label || row.component_category})
                        </option>
                        {references.map((ref) => (
                          <option key={ref.id} value={ref.id}>
                            [{ref.component_category}] {ref.item_label} — Reuse ${ref.reuse_reference_unit_usd.toFixed(2)} ({ref.reference_date} Demo)
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-4 border-t border-slate-200 pt-4">
            <div className="flex flex-wrap items-center gap-4">
              <Button variant="brandOutline" size="sm" icon={Plus} onClick={handleAddRow}>
                Add Component Row
              </Button>
              <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700">
                <input
                  type="checkbox"
                  checked={persistEstimate}
                  onChange={(e) => setPersistEstimate(e.target.checked)}
                  className="h-4 w-4 rounded border-slate-300 text-[#14532D] focus:ring-[#10B981]"
                />
                Save estimate to MongoDB history
              </label>
            </div>

            <Button type="submit" variant="brand" icon={Coins} isLoading={calculating}>
              Estimate Recovery Value
            </Button>
          </div>
        </form>
      </Card>

      {/* Expandable Reference Price Catalog */}
      {showRefCatalog && (
        <Card
          variant="light"
          title="Documented Reference Market Price Catalog (Demonstration Data)"
          subtitle="Seeded unit benchmarks with reference dates and transparent source attribution."
        >
          <DataTable
            variant="light"
            data={references}
            columns={[
              { key: 'component_category', label: 'Category' },
              { key: 'item_label', label: 'Reference Benchmark Item' },
              {
                key: 'reuse_reference_unit_usd',
                label: 'Reuse Ref ($)',
                render: (r) => `$${r.reuse_reference_unit_usd.toFixed(2)}`,
              },
              {
                key: 'repair_reference_unit_usd',
                label: 'Repair Ref ($)',
                render: (r) => `$${r.repair_reference_unit_usd.toFixed(2)}`,
              },
              {
                key: 'material_recovery_unit_usd',
                label: 'Material Ref ($)',
                render: (r) => `$${r.material_recovery_unit_usd.toFixed(2)}`,
              },
              { key: 'reference_date', label: 'Date' },
              {
                key: 'is_demonstration_data',
                label: 'Status',
                render: (r) => (
                  <Badge tone={r.is_demonstration_data ? 'warning' : 'success'} variant="light">
                    {r.is_demonstration_data ? 'Sample Demonstration Data' : 'Verified Source'}
                  </Badge>
                ),
              },
            ]}
          />
        </Card>
      )}

      {/* Estimation Results Panel */}
      {batchResult && (
        <div className="space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <MetricCard
              variant="light"
              title="Total Reuse Value"
              value={`$${batchResult.total_reuse_value_usd.toFixed(2)}`}
              subtitle="Direct secondary-market pathway potential"
              icon={DollarSign}
              accent="emerald"
            />
            <MetricCard
              variant="light"
              title="Repair / Refurb Value"
              value={`$${batchResult.total_repair_value_usd.toFixed(2)}`}
              subtitle="Net after estimated minor refurbishment cost"
              icon={Wrench}
              accent="sky"
            />
            <MetricCard
              variant="light"
              title="Material Recovery Value"
              value={`$${batchResult.total_material_recovery_value_usd.toFixed(2)}`}
              subtitle="Copper, gold & precious metal scrap floor"
              icon={Recycle}
              accent="amber"
            />
            <MetricCard
              variant="light"
              title="Total Estimated Recovery"
              value={`$${batchResult.total_estimated_value_usd.toFixed(2)}`}
              subtitle={`Range: $${batchResult.uncertainty_low_usd.toFixed(2)} – $${batchResult.uncertainty_high_usd.toFixed(2)}`}
              icon={Coins}
              accent="emerald"
            />
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-200 bg-white px-5 py-3.5 text-xs text-slate-600 shadow-sm">
            <div className="flex flex-wrap items-center gap-4">
              <span className="inline-flex items-center gap-1.5 font-medium text-[#1F2937]">
                <Calendar className="h-4 w-4 text-[#10B981]" />
                Estimation Date: <strong>{batchResult.estimation_date}</strong>
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Database className="h-4 w-4 text-[#14532D]" />
                Reference Date(s):{' '}
                <strong>{(batchResult.price_reference_dates || []).join(', ')}</strong>
              </span>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {batchResult.is_demonstration_data && (
                <Badge tone="warning" variant="light">
                  Demonstration Price Data — Not Guaranteed
                </Badge>
              )}
              <Badge tone="neutral" variant="light">
                {batchResult.model_status}
              </Badge>
            </div>
          </div>

          <Card
            variant="light"
            title="Component-Wise Recovery Valuation Breakdown"
            subtitle="Click any component row to inspect its unit economics, uncertainty range, and assumptions below."
          >
            <DataTable
              variant="light"
              columns={resultColumns}
              data={batchResult.estimates}
              onRowClick={(row) => {
                const idx = batchResult.estimates.findIndex((e) => e.id === row.id);
                if (idx >= 0) setSelectedDetailIndex(idx);
              }}
            />
          </Card>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card
              variant="light"
              title="Reuse vs. Repair vs. Material Recovery Comparison"
              subtitle="Side-by-side comparison across the three mutually exclusive recovery pathways."
            >
              <RecoveryComparisonChart estimates={batchResult.estimates} />
            </Card>

            <Card
              variant="light"
              title={
                activeDetail
                  ? `Assumptions & Uncertainty: ${activeDetail.component_name}`
                  : 'Assumptions & Uncertainty'
              }
              subtitle="Documented methodology, source citation, and uncertainty disclosure."
            >
              {activeDetail ? (
                <div className="space-y-4 text-sm text-[#1F2937]">
                  <p className="rounded-xl border border-emerald-200 bg-emerald-50/70 p-3 text-xs leading-relaxed text-[#14532D]">
                    {activeDetail.explanation}
                  </p>

                  <div className="grid grid-cols-2 gap-3 text-xs">
                    <div className="rounded-lg border border-slate-200 bg-[#F8FAFC] p-3">
                      <p className="text-slate-500">Recommended Pathway</p>
                      <p className="mt-0.5 font-bold text-[#14532D]">
                        {activeDetail.recommended_pathway}
                      </p>
                    </div>
                    <div className="rounded-lg border border-slate-200 bg-[#F8FAFC] p-3">
                      <p className="text-slate-500">Uncertainty Band</p>
                      <p className="mt-0.5 font-bold text-[#1F2937]">
                        ±{activeDetail.uncertainty_percent}% (${activeDetail.uncertainty_low_usd.toFixed(2)} – $
                        {activeDetail.uncertainty_high_usd.toFixed(2)})
                      </p>
                    </div>
                  </div>

                  <div>
                    <p className="mb-1.5 text-xs font-bold uppercase tracking-wider text-slate-500">
                      Key Valuation Assumptions
                    </p>
                    <ul className="space-y-1.5 text-xs text-slate-700">
                      {(activeDetail.assumptions || []).map((note, i) => (
                        <li key={i} className="flex items-start gap-2">
                          <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[#10B981]" />
                          <span>{note}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="border-t border-slate-200 pt-3 text-xs text-slate-500">
                    <p>
                      <strong>Price Source:</strong> {activeDetail.price_source}
                    </p>
                    <p className="mt-1 italic text-amber-800">{activeDetail.disclaimer}</p>
                  </div>
                </div>
              ) : (
                <p className="text-sm text-slate-500">Select an item to view assumptions.</p>
              )}
            </Card>
          </div>
        </div>
      )}

      {/* Saved History Section */}
      <Card
        variant="light"
        title="Saved Recovery Valuation History"
        subtitle="Persisted estimates stored for your account. Totals reflect non-guaranteed projections."
        headerAction={
          <Button variant="brandOutline" size="sm" icon={RefreshCw} onClick={loadInitialData}>
            Refresh
          </Button>
        }
      >
        <div className="mb-4 grid gap-3 sm:grid-cols-4">
          <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] px-4 py-3">
            <p className="text-xs text-slate-500">Saved Estimates</p>
            <p className="text-lg font-extrabold text-[#1F2937]">
              {history?.total_estimates || 0} ({history?.total_quantity || 0} units)
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] px-4 py-3">
            <p className="text-xs text-slate-500">Cumulative Reuse Est.</p>
            <p className="text-lg font-extrabold text-[#14532D]">
              ${(history?.cumulative_reuse_value_usd || 0).toFixed(2)}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] px-4 py-3">
            <p className="text-xs text-slate-500">Cumulative Repair Est.</p>
            <p className="text-lg font-extrabold text-emerald-700">
              ${(history?.cumulative_repair_value_usd || 0).toFixed(2)}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-[#F8FAFC] px-4 py-3">
            <p className="text-xs text-slate-500">Cumulative Material Est.</p>
            <p className="text-lg font-extrabold text-slate-700">
              ${(history?.cumulative_material_recovery_value_usd || 0).toFixed(2)}
            </p>
          </div>
        </div>

        <DataTable
          variant="light"
          columns={historyColumns}
          data={history?.estimates || []}
          emptyMessage="No saved recovery value estimates yet. Run an estimation above to save your first report."
        />
      </Card>
    </div>
  );
}
