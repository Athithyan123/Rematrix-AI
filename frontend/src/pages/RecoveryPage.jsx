import { useEffect, useState } from 'react';
import { Wrench } from 'lucide-react';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { DataTable } from '@/components/common/DataTable';
import { AlertBanner } from '@/components/common/AlertBanner';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { customerService } from '@/services/customerService';
import { recoveryService } from '@/services/recoveryService';
import { formatCurrency } from '@/utils/formatters';

export function RecoveryPage() {
  const [sequence, setSequence] = useState([]);
  const [strategy, setStrategy] = useState('MAX_VALUE_PER_MINUTE');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    async function loadLatestPlan() {
      try {
        const analyses = await customerService.listAnalyses();
        const analyzed = analyses.find((a) => a.status === 'ANALYZED');
        if (!analyzed) {
          setSequence([]);
          return;
        }
        const plan = await recoveryService.getRecoveryPlan(analyzed.analysis_id);
        setStrategy(plan.strategy || 'MAX_VALUE_PER_MINUTE');
        setSequence(plan.sequence || []);
      } catch (err) {
        if (err.status !== 404) {
          setError(err.message || 'Unable to load recovery optimization sequence.');
        }
      } finally {
        setLoading(false);
      }
    }
    loadLatestPlan();
  }, []);

  if (loading) return <LoadingSpinner label="Loading recovery sequence plan from MongoDB..." />;

  const columns = [
    {
      key: 'priority',
      label: 'Order',
      render: (row) => <Badge tone="info">#{row.priority}</Badge>,
    },
    { key: 'label', label: 'Component', render: (row) => row.label || row.component || 'Component' },
    { key: 'method', label: 'Recommended Extraction', render: (row) => row.recommended_action || row.method || '—' },
    {
      key: 'estimated_minutes',
      label: 'Est. Time',
      render: (row) => <span className="font-mono text-xs">{row.estimated_minutes ?? '—'} min</span>,
    },
    {
      key: 'estimated_value_usd',
      label: 'Est. Value',
      render: (row) => (
        <span className="font-mono text-emerald-400">
          {formatCurrency(row.estimated_value_usd ?? row.net_value_usd ?? 0)}
        </span>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-100">Recovery Sequence Optimization</h1>
        <p className="mt-1 text-sm text-slate-400">
          Prioritized component extraction order retrieved from your analyzed PCB scans in MongoDB.
        </p>
      </div>

      {error && <AlertBanner tone="error" message={error} />}

      <Card
        title="Optimized Extraction Schedule"
        subtitle={`Strategy: ${strategy}`}
        headerAction={
          <Badge tone="success">
            <Wrench className="h-3 w-3" />
            Value-to-Effort Ranked
          </Badge>
        }
      >
        <DataTable
          columns={columns}
          data={sequence}
          emptyMessage="No analyzed PCB extraction schedule exists yet. Upload and analyze a scan first."
        />
      </Card>
    </div>
  );
}
