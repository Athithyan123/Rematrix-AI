import { useEffect, useState } from 'react';
import { MapPin, Navigation, ShieldCheck, Truck } from 'lucide-react';
import { portalService } from '@/services/portalService';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { AlertBanner } from '@/components/common/AlertBanner';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';

export function AgentDashboardPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    portalService
      .getAgentDashboard()
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingSpinner label="Loading verified agent workspace..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Collecting Agent Operations</h1>
          <p className="mt-1 text-sm text-slate-400">
            Verified field dispatch workspace for e-waste pickup management.
          </p>
        </div>
        <Badge tone="success">
          <ShieldCheck className="h-3.5 w-3.5" />
          {data?.verification_status || 'VERIFIED'}
        </Badge>
      </div>

      {error && <AlertBanner tone="error" message={error} />}

      <div className="grid gap-4 sm:grid-cols-2">
        <Card title="Assigned Service Area" subtitle="Active field coverage zone">
          <div className="flex items-center gap-3 text-slate-200">
            <Navigation className="h-5 w-5 text-emerald-400" />
            <span className="font-semibold">{data?.service_area || '—'}</span>
          </div>
        </Card>
        <Card title="Dispatch Base Address" subtitle="Registered operational hub">
          <div className="flex items-center gap-3 text-slate-200">
            <MapPin className="h-5 w-5 text-emerald-400" />
            <span className="text-sm">{data?.address || '—'}</span>
          </div>
        </Card>
      </div>

      <Card title="Active Pickup Queue" subtitle="Upcoming customer PCB collection requests">
        <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-800 py-10 text-center text-sm text-slate-400">
          <Truck className="mb-2 h-8 w-8 text-slate-600" />
          No pickup requests assigned yet. Verified agent status is active.
        </div>
      </Card>
    </div>
  );
}
