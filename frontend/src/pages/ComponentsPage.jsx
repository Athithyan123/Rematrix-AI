import { useEffect, useState } from 'react';
import { BrainCircuit } from 'lucide-react';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { AlertBanner } from '@/components/common/AlertBanner';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { ExplainabilityFeatureChart } from '@/components/charts/ExplainabilityFeatureChart';
import { componentService } from '@/services/componentService';

export function ComponentsPage() {
  const [components, setComponents] = useState([]);
  const [selectedId, setSelectedId] = useState('');
  const [method, setMethod] = useState('shap');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    componentService
      .listComponents({ limit: 50 })
      .then((rows) => {
        const list = Array.isArray(rows) ? rows : [];
        setComponents(list);
        if (list.length > 0) setSelectedId(list[0].id);
      })
      .catch((err) => setError(err.message || 'Failed to load component diagnostics.'))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading identified components from MongoDB..." />;

  const active = components.find((c) => c.id === selectedId) || components[0];
  const chartData = active
    ? method === 'shap'
      ? active.shap_values || []
      : active.lime_explanation || []
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-100">
            Component Diagnostics &amp; Explainable AI
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Inspect per-component reusability predictions stored in MongoDB with SHAP and LIME attributions.
          </p>
        </div>

        <div className="inline-flex rounded-lg border border-slate-800 bg-slate-900 p-1">
          <button
            type="button"
            onClick={() => setMethod('shap')}
            className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
              method === 'shap' ? 'bg-emerald-500 text-slate-950' : 'text-slate-300 hover:text-white'
            }`}
          >
            SHAP Attributions
          </button>
          <button
            type="button"
            onClick={() => setMethod('lime')}
            className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
              method === 'lime' ? 'bg-emerald-500 text-slate-950' : 'text-slate-300 hover:text-white'
            }`}
          >
            LIME Local Rules
          </button>
        </div>
      </div>

      {error && <AlertBanner tone="error" message={error} />}

      {!active ? (
        <Card>
          <div className="py-12 text-center text-sm text-slate-400">
            <BrainCircuit className="mx-auto mb-3 h-10 w-10 text-slate-500" />
            <p className="font-semibold text-slate-200">No Detected Components Recorded Yet</p>
            <p className="mt-1 text-xs">
              Upload and analyze a PCB image with active detection weights to view SHAP &amp; LIME explanations.
            </p>
          </div>
        </Card>
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <Card
            title={`${active.label} — Attribution Impact`}
            subtitle={`Explaining reusability score using ${method.toUpperCase()}`}
            headerAction={
              <Badge tone="info">
                <BrainCircuit className="h-3 w-3" />
                {method.toUpperCase()} XAI
              </Badge>
            }
            className="lg:col-span-2"
          >
            <ExplainabilityFeatureChart data={chartData} />
          </Card>

          <Card title="Decision Rationale" subtitle="Persisted MongoDB explanation">
            <div className="space-y-3 text-sm text-slate-300">
              <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                <span className="font-semibold text-emerald-400">Disposition:</span>{' '}
                {active.disposition}
              </div>
              <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                <span className="font-semibold text-slate-200">Rationale:</span>{' '}
                {active.rationale || 'No rationale string stored for this component.'}
              </div>
              {components.length > 1 && (
                <select
                  value={active.id}
                  onChange={(e) => setSelectedId(e.target.value)}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-slate-100"
                >
                  {components.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.label} ({c.category})
                    </option>
                  ))}
                </select>
              )}
            </div>
          </Card>
        </div>
      )}
    </div>
  );
}
