import { useCallback, useEffect, useState } from 'react';
import {
  Building2,
  CheckCircle2,
  Factory,
  MapPin,
  Navigation,
  Package,
  RefreshCw,
  ShieldCheck,
  Truck,
  Wrench,
  XCircle,
} from 'lucide-react';
import { portalService } from '@/services/portalService';
import { recyclerService } from '@/services/recyclerService';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { MetricCard } from '@/components/common/MetricCard';
import { AlertBanner } from '@/components/common/AlertBanner';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { DELIVERY_STATUS_META } from '@/utils/constants';
import { formatDateTime } from '@/utils/formatters';

const NEXT_STAGE_BUTTON = {
  PENDING: { next: 'ACCEPTED', label: 'Accept Delivery', icon: CheckCircle2, variant: 'primary' },
  MATCHED: { next: 'ACCEPTED', label: 'Accept Matched Batch', icon: CheckCircle2, variant: 'primary' },
  ACCEPTED: { next: 'IN_TRANSIT', label: 'Mark In Transit', icon: Truck, variant: 'secondary' },
  IN_TRANSIT: { next: 'RECEIVED', label: 'Confirm Received', icon: Package, variant: 'secondary' },
  RECEIVED: { next: 'PROCESSING', label: 'Start Processing', icon: Wrench, variant: 'primary' },
  PROCESSING: { next: 'COMPLETED', label: 'Mark Completed', icon: CheckCircle2, variant: 'primary' },
};

export function RecyclerDashboardPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [actionMessage, setActionMessage] = useState('');
  const [updatingId, setUpdatingId] = useState('');
  const [loading, setLoading] = useState(true);

  const loadDashboard = useCallback(async () => {
    try {
      const res = await portalService.getRecyclerDashboard();
      setData(res);
      setError('');
    } catch (err) {
      setError(err.message || 'Unable to load recycler console.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const handleStatusChange = async (deliveryId, nextStatus, statusNotes) => {
    setUpdatingId(deliveryId);
    setActionMessage('');
    setError('');
    try {
      const updated = await recyclerService.updateDeliveryStatus(deliveryId, {
        status: nextStatus,
        status_notes: statusNotes || `Facility status updated to ${nextStatus}.`,
      });
      setActionMessage(`Updated batch "${updated.batch_title}" to ${updated.status}.`);
      await loadDashboard();
    } catch (err) {
      setError(err.message || 'Failed to update delivery status.');
    } finally {
      setUpdatingId('');
    }
  };

  if (loading) return <LoadingSpinner label="Loading verified recycler console..." />;

  const deliveries = data?.delivery_requests || data?.matched_batches || [];
  const summary = data?.status_summary || {};
  const activeCount =
    (summary.PENDING || 0) +
    (summary.MATCHED || 0) +
    (summary.ACCEPTED || 0) +
    (summary.IN_TRANSIT || 0) +
    (summary.RECEIVED || 0) +
    (summary.PROCESSING || 0);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Recycler Facility Operations</h1>
          <p className="mt-1 text-sm text-slate-400">
            Verified partner portal for matched e-waste intake, recovery processing, and status updates.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="secondary" size="sm" icon={RefreshCw} onClick={loadDashboard}>
            Refresh
          </Button>
          <Badge tone="success">
            <ShieldCheck className="h-3.5 w-3.5" />
            {data?.verification_status || 'VERIFIED'}
          </Badge>
        </div>
      </div>

      {error && <AlertBanner tone="error" message={error} />}
      {actionMessage && <AlertBanner tone="success" message={actionMessage} />}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <MetricCard title="Matched Deliveries" value={deliveries.length} icon={Factory} accent="sky" />
        <MetricCard title="Active Pipeline" value={activeCount} icon={Truck} accent="amber" />
        <MetricCard title="Processing" value={summary.PROCESSING || 0} icon={Wrench} accent="violet" />
        <MetricCard title="Completed" value={summary.COMPLETED || 0} icon={CheckCircle2} accent="emerald" />
      </div>

      <div className="grid gap-4 lg:grid-cols-3">
        <Card title="Facility Profile" subtitle="Verified recycling organization">
          <div className="space-y-2 text-xs text-slate-300">
            <div className="flex items-center gap-2.5 text-sm font-semibold text-slate-100">
              <Building2 className="h-4 w-4 text-emerald-400" />
              <span>{data?.organization_name || '—'}</span>
            </div>
            <p className="flex items-start gap-2 text-slate-400">
              <Navigation className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
              <span>Service Area: {data?.service_location || 'Not specified'}</span>
            </p>
            <p className="flex items-start gap-2 text-slate-400">
              <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-400" />
              <span>{data?.address || '—'}</span>
            </p>
          </div>
        </Card>

        <Card title="Accepted Categories" subtitle="E-waste & component rules">
          <div className="space-y-2">
            <div className="flex flex-wrap gap-1.5">
              {(data?.accepted_categories || []).map((cat) => (
                <Badge key={cat} tone="info">
                  {cat}
                </Badge>
              ))}
            </div>
            {(data?.accepted_component_categories || []).length > 0 && (
              <div className="flex flex-wrap gap-1 border-t border-slate-800 pt-2">
                {data.accepted_component_categories.map((comp) => (
                  <Badge key={comp} tone="neutral">
                    {comp}
                  </Badge>
                ))}
              </div>
            )}
          </div>
        </Card>

        <Card title="Recycling Services" subtitle="Registered facility capabilities">
          <div className="flex flex-wrap gap-1.5">
            {(data?.recycling_services || []).length === 0 ? (
              <p className="text-xs text-slate-400">Standard recovery services active.</p>
            ) : (
              data.recycling_services.map((srv) => (
                <Badge key={srv} tone="success">
                  {srv}
                </Badge>
              ))
            )}
          </div>
        </Card>
      </div>

      <Card title="Matched E-Waste Delivery Requests" subtitle="Accept incoming batches and update recycling stages">
        {deliveries.length === 0 ? (
          <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-slate-800 py-10 text-center text-sm text-slate-400">
            <Factory className="mb-2 h-8 w-8 text-slate-600" />
            No matched delivery requests awaiting intake yet. Verified recycler status is active.
          </div>
        ) : (
          <div className="space-y-3">
            {deliveries.map((del) => {
              const stMeta = DELIVERY_STATUS_META[del.status] || { label: del.status, tone: 'neutral' };
              const nextAction = NEXT_STAGE_BUTTON[del.status];
              const canReject = del.status === 'PENDING' || del.status === 'MATCHED';
              const isBusy = updatingId === del.id;
              return (
                <div
                  key={del.id}
                  className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-slate-950/60 p-4"
                >
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-semibold text-slate-100">{del.batch_title}</span>
                      <Badge tone={stMeta.tone}>{stMeta.label}</Badge>
                      {del.match_score !== null && del.match_score !== undefined && (
                        <Badge tone="info">{del.match_score}% Match</Badge>
                      )}
                    </div>
                    <p className="text-xs text-slate-400">
                      Customer: {del.customer_name} ({del.customer_email}) · {del.quantity} unit(s) ·{' '}
                      {del.estimated_weight_kg} kg · Goal: {del.recovery_requirement}
                    </p>
                    <p className="text-xs text-slate-400">
                      Pickup Origin: {del.pickup_address} · Dispatched {formatDateTime(del.created_at)}
                    </p>
                    {(del.component_categories || []).length > 0 && (
                      <div className="flex flex-wrap gap-1 pt-1">
                        {del.component_categories.map((c) => (
                          <Badge key={c} tone="neutral">
                            {c}
                          </Badge>
                        ))}
                      </div>
                    )}
                    {del.notes && <p className="text-xs text-slate-300">Notes: {del.notes}</p>}
                  </div>

                  <div className="flex flex-wrap items-center gap-2">
                    {nextAction && (
                      <Button
                        variant={nextAction.variant}
                        size="sm"
                        icon={nextAction.icon}
                        isLoading={isBusy}
                        onClick={() => handleStatusChange(del.id, nextAction.next)}
                      >
                        {nextAction.label}
                      </Button>
                    )}
                    {canReject && (
                      <Button
                        variant="danger"
                        size="sm"
                        icon={XCircle}
                        isLoading={isBusy}
                        onClick={() => handleStatusChange(del.id, 'REJECTED', 'Declined by recycler facility')}
                      >
                        Decline
                      </Button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </Card>
    </div>
  );
}
