import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, Cpu, Trash2, UploadCloud } from 'lucide-react';
import { assessmentService } from '@/services/assessmentService';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { DataTable } from '@/components/common/DataTable';
import { AlertBanner } from '@/components/common/AlertBanner';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { AssessmentResultCard } from '@/components/assessment/AssessmentResultCard';
import { AssessmentDistributionChart } from '@/components/assessment/AssessmentDistributionChart';
import { formatDateTime, formatScore } from '@/utils/formatters';

const DEFAULT_CATEGORIES = [
  'RAM',
  'CPU',
  'Motherboard',
  'Capacitor',
  'Resistor',
  'Circuit board',
  'Power supply component',
  'Storage device',
  'Connector',
  'Electronic cable',
];

const DEFAULT_DAMAGE_OPTIONS = [
  { id: 'burn_marks', label: 'Burn Marks / Charring' },
  { id: 'corrosion_oxidation', label: 'Corrosion / Oxidation' },
  { id: 'bent_missing_pins', label: 'Bent or Missing Pins' },
  { id: 'cracked_casing', label: 'Cracked / Chipped Package' },
  { id: 'swollen_capacitor', label: 'Swollen / Leaking Capacitor' },
  { id: 'solder_pad_damage', label: 'Damaged Solder Pads' },
  { id: 'pcb_delamination', label: 'Delamination / Blistering' },
  { id: 'physical_contamination', label: 'Flux / Dust Contamination' },
];

export function CustomerReusabilityPage() {
  const [metadata, setMetadata] = useState(null);
  const [history, setHistory] = useState({ total_assessments: 0, distribution: [], items: [] });
  const [activeAssessment, setActiveAssessment] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  // Form State
  const [componentName, setComponentName] = useState('');
  const [componentCategory, setComponentCategory] = useState('RAM');
  const [imageFile, setImageFile] = useState(null);
  const [imagePreview, setImagePreview] = useState(null);
  const [damageIndicators, setDamageIndicators] = useState([]);
  const [physical, setPhysical] = useState({
    pin_condition: 'INTACT',
    casing_condition: 'INTACT',
    thermal_discoloration: 'NONE',
    solder_residue: 'CLEAN',
    notes: '',
  });
  const [functional, setFunctional] = useState({
    test_performed: false,
    test_status: 'PASSED',
    measured_notes: '',
  });

  const loadData = useCallback(async () => {
    try {
      const [meta, hist] = await Promise.all([
        assessmentService.getMetadata(),
        assessmentService.getHistory(),
      ]);
      setMetadata(meta);
      setHistory(hist);
      setActiveAssessment((prev) => prev || hist.items?.[0] || null);
      setError('');
    } catch (err) {
      setError(err.message || 'Unable to load component assessment module.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    return () => {
      if (imagePreview) URL.revokeObjectURL(imagePreview);
    };
  }, [imagePreview]);

  const handleImageChange = (file) => {
    if (imagePreview) URL.revokeObjectURL(imagePreview);
    if (!file) {
      setImageFile(null);
      setImagePreview(null);
      return;
    }
    setImageFile(file);
    setImagePreview(URL.createObjectURL(file));
  };

  const toggleDamage = (id) => {
    setDamageIndicators((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!componentName.trim()) {
      setError('Component name is required.');
      return;
    }
    setError('');
    setSubmitting(true);
    try {
      const fd = new FormData();
      fd.append('component_name', componentName.trim());
      fd.append('component_category', componentCategory);
      fd.append('visible_damage_indicators', JSON.stringify(damageIndicators));
      fd.append('physical_inspection', JSON.stringify(physical));
      fd.append(
        'functional_test_info',
        JSON.stringify(
          functional.test_performed
            ? functional
            : { test_performed: false, test_status: 'NOT_TESTED', measured_notes: '' }
        )
      );
      if (imageFile) fd.append('image', imageFile);

      const created = await assessmentService.predict(fd);
      setActiveAssessment(created);
      await loadData();
    } catch (err) {
      setError(err.message || 'Assessment failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await assessmentService.deleteAssessment(id);
      if (activeAssessment?.id === id) setActiveAssessment(null);
      await loadData();
    } catch (err) {
      setError(err.message || 'Unable to delete assessment.');
    }
  };

  if (loading) return <LoadingSpinner label="Loading component condition assessment..." />;

  const categories = metadata?.component_categories || DEFAULT_CATEGORIES;
  const damageCatalog = metadata?.damage_indicators || DEFAULT_DAMAGE_OPTIONS;

  const historyColumns = [
    { key: 'component_name', label: 'Component' },
    { key: 'component_category', label: 'Category' },
    { key: 'visual_condition', label: 'Physical Condition' },
    {
      key: 'electrical_status',
      label: 'Electrical Status',
      render: (row) => (
        <Badge variant="light" tone={row.electrical_status === 'TEST_PASSED' ? 'success' : 'warning'}>
          {row.electrical_status === 'NOT_VERIFIED_PHOTO_ONLY' ? 'Not Tested' : row.electrical_status}
        </Badge>
      ),
    },
    {
      key: 'reusability_category',
      label: 'Reusability Category',
      render: (row) => (
        <Badge
          variant="light"
          tone={
            row.reusability_category === 'Potentially Reusable'
              ? 'success'
              : row.reusability_category === 'Suitable for Material Recovery'
                ? 'danger'
                : 'warning'
          }
        >
          {row.reusability_category}
        </Badge>
      ),
    },
    {
      key: 'confidence_score',
      label: 'Confidence',
      render: (row) => <span className="font-mono text-xs">{formatScore(row.confidence_score, true)}</span>,
    },
    {
      key: 'created_at',
      label: 'Date',
      render: (row) => <span className="text-xs text-slate-500">{formatDateTime(row.created_at)}</span>,
    },
    {
      key: 'actions',
      label: 'Actions',
      render: (row) => (
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={(e) => {
              e.stopPropagation();
              setActiveAssessment(row);
            }}
            className="text-xs font-semibold text-[#14532D] hover:underline"
          >
            View
          </button>
          <button
            type="button"
            aria-label={`Delete ${row.component_name}`}
            onClick={(e) => {
              e.stopPropagation();
              handleDelete(row.id);
            }}
            className="text-rose-500 hover:text-rose-700"
          >
            <Trash2 className="h-3.5 w-3.5" />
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
            Component Condition &amp; Reusability Assessment
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Evaluate physical condition, visible damage, and functional test inputs separately before reuse.
          </p>
        </div>

        <Badge variant="light" tone={metadata?.is_trained_model ? 'success' : 'warning'}>
          <Cpu className="h-3.5 w-3.5" />
          {metadata?.is_trained_model ? 'Trained Classifier Active' : 'Prototype · Pending Training'}
        </Badge>
      </div>

      {metadata && !metadata.is_trained_model && (
        <AlertBanner
          variant="light"
          tone="warning"
          title="Prototype Mode (Labelled Model Training Pending)"
          message={`${metadata.disclaimer} Until a labelled dataset is trained via ai_engine/scripts/train_assessment_model.py, predictions run through the transparent rule-based prototype.`}
        />
      )}

      {error && <AlertBanner variant="light" tone="error" message={error} />}

      {/* Assessment Input Form + Visualization */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card
          variant="light"
          title="Assess Component Condition"
          subtitle="Combine visual inspection with optional electrical bench testing"
          className="lg:col-span-7"
        >
          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="assess-name" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                  Component Name
                </label>
                <input
                  id="assess-name"
                  type="text"
                  required
                  value={componentName}
                  onChange={(e) => setComponentName(e.target.value)}
                  placeholder="e.g., Kingston 8GB DDR4 SODIMM"
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
                />
              </div>
              <div>
                <label htmlFor="assess-category" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                  Component Category
                </label>
                <select
                  id="assess-category"
                  value={componentCategory}
                  onChange={(e) => setComponentCategory(e.target.value)}
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
                >
                  {categories.map((cat) => (
                    <option key={cat} value={cat}>
                      {cat}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            {/* Component Image Upload */}
            <div>
              <label className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                Component Image (Optional · Extracted via OpenCV)
              </label>
              <div className="flex flex-wrap items-center gap-4">
                <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-dashed border-slate-300 bg-[#F8FAFC] px-4 py-2.5 text-xs font-semibold text-[#14532D] hover:border-[#10B981]">
                  <UploadCloud className="h-4 w-4 text-[#10B981]" />
                  <span>{imageFile ? imageFile.name : 'Choose Component Photo (JPG/PNG/WEBP)'}</span>
                  <input
                    type="file"
                    accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
                    className="hidden"
                    onChange={(e) => handleImageChange(e.target.files?.[0] || null)}
                  />
                </label>
                {imagePreview && (
                  <img
                    src={imagePreview}
                    alt="Component preview"
                    className="h-12 w-12 rounded-lg border border-slate-200 object-cover"
                  />
                )}
              </div>
            </div>

            {/* Visible Damage Indicators */}
            <div>
              <span className="mb-2 block text-xs font-semibold text-[#1F2937]">
                Visible Damage Indicators
              </span>
              <div className="grid gap-2 sm:grid-cols-2">
                {damageCatalog.map((item) => {
                  const active = damageIndicators.includes(item.id);
                  return (
                    <label
                      key={item.id}
                      className={`flex cursor-pointer items-center gap-2 rounded-xl border px-3 py-2 text-xs font-medium ${
                        active
                          ? 'border-amber-400 bg-amber-50 text-amber-900'
                          : 'border-slate-200 bg-[#F8FAFC] text-slate-600'
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={active}
                        onChange={() => toggleDamage(item.id)}
                        className="h-3.5 w-3.5 accent-[#14532D]"
                      />
                      <span>{item.label}</span>
                    </label>
                  );
                })}
              </div>
            </div>

            {/* Physical Inspection Inputs */}
            <div className="grid gap-3 sm:grid-cols-4">
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-slate-600">Pin Condition</label>
                <select
                  value={physical.pin_condition}
                  onChange={(e) => setPhysical({ ...physical, pin_condition: e.target.value })}
                  className="w-full rounded-lg border border-slate-200 bg-[#F8FAFC] px-2.5 py-2 text-xs"
                >
                  <option value="INTACT">Intact</option>
                  <option value="BENT">Bent</option>
                  <option value="CORRODED">Corroded</option>
                  <option value="MISSING">Missing</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-slate-600">Casing</label>
                <select
                  value={physical.casing_condition}
                  onChange={(e) => setPhysical({ ...physical, casing_condition: e.target.value })}
                  className="w-full rounded-lg border border-slate-200 bg-[#F8FAFC] px-2.5 py-2 text-xs"
                >
                  <option value="INTACT">Intact</option>
                  <option value="SCRATCHED">Scratched</option>
                  <option value="CRACKED">Cracked</option>
                  <option value="BULGING">Bulging</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-slate-600">Thermal Mark</label>
                <select
                  value={physical.thermal_discoloration}
                  onChange={(e) => setPhysical({ ...physical, thermal_discoloration: e.target.value })}
                  className="w-full rounded-lg border border-slate-200 bg-[#F8FAFC] px-2.5 py-2 text-xs"
                >
                  <option value="NONE">None</option>
                  <option value="MINOR">Minor</option>
                  <option value="SEVERE">Severe</option>
                </select>
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-slate-600">Solder Residue</label>
                <select
                  value={physical.solder_residue}
                  onChange={(e) => setPhysical({ ...physical, solder_residue: e.target.value })}
                  className="w-full rounded-lg border border-slate-200 bg-[#F8FAFC] px-2.5 py-2 text-xs"
                >
                  <option value="CLEAN">Clean</option>
                  <option value="MODERATE">Moderate</option>
                  <option value="HEAVY">Heavy</option>
                </select>
              </div>
            </div>

            {/* Optional Functional Test Information */}
            <div className="rounded-2xl border border-slate-200 bg-[#F8FAFC] p-4">
              <label className="flex cursor-pointer items-center gap-2 text-xs font-bold text-[#1F2937]">
                <input
                  type="checkbox"
                  checked={functional.test_performed}
                  onChange={(e) => setFunctional({ ...functional, test_performed: e.target.checked })}
                  className="h-4 w-4 accent-[#14532D]"
                />
                <span>Include Electrical / Functional Bench Test Information (Optional)</span>
              </label>

              {functional.test_performed && (
                <div className="mt-3 grid gap-3 sm:grid-cols-2">
                  <div>
                    <label className="mb-1 block text-[11px] font-semibold text-slate-600">
                      Electrical Test Result
                    </label>
                    <select
                      value={functional.test_status}
                      onChange={(e) => setFunctional({ ...functional, test_status: e.target.value })}
                      className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-xs"
                    >
                      <option value="PASSED">Passed Bench Test</option>
                      <option value="MARGINAL">Marginal / Drift Detected</option>
                      <option value="FAILED">Failed Functional Test</option>
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-[11px] font-semibold text-slate-600">
                      Measured Parameters / Notes
                    </label>
                    <input
                      type="text"
                      value={functional.measured_notes}
                      onChange={(e) => setFunctional({ ...functional, measured_notes: e.target.value })}
                      placeholder="e.g., ESR 0.12 ohm, MemTest pass"
                      className="w-full rounded-lg border border-slate-200 bg-white px-2.5 py-2 text-xs"
                    />
                  </div>
                </div>
              )}
            </div>

            <Button type="submit" variant="brand" size="lg" icon={CheckCircle2} isLoading={submitting}>
              Assess Condition &amp; Reusability
            </Button>
          </form>
        </Card>

        <Card
          variant="light"
          title="Assessment Distribution"
          subtitle={`Total saved assessments: ${history.total_assessments}`}
          className="lg:col-span-5"
        >
          <AssessmentDistributionChart data={history.distribution} />
        </Card>
      </div>

      {/* Selected / Latest Result View */}
      {activeAssessment && <AssessmentResultCard assessment={activeAssessment} />}

      {/* Assessment History */}
      <Card
        variant="light"
        title="Assessment History"
        subtitle="Click any row to inspect component image, physical vs electrical status, and next action"
      >
        <DataTable
          variant="light"
          columns={historyColumns}
          data={history.items}
          onRowClick={setActiveAssessment}
          emptyMessage="No condition assessments saved yet. Submit the form above to assess your first component."
        />
      </Card>
    </div>
  );
}
