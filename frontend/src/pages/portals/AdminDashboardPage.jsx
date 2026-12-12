import { useCallback, useEffect, useState } from 'react';
import {
  Building2,
  CheckCircle2,
  Database,
  Edit3,
  PackageCheck,
  ShieldCheck,
  Truck,
  Users,
  X,
  XCircle,
} from 'lucide-react';
import { portalService } from '@/services/portalService';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { MetricCard } from '@/components/common/MetricCard';
import { AlertBanner } from '@/components/common/AlertBanner';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import {
  COMPONENT_CATEGORIES,
  DELIVERY_STATUS_META,
  EWASTE_CATEGORIES,
  RECYCLING_SERVICES,
  ROLE_META,
} from '@/utils/constants';
import { formatDateTime } from '@/utils/formatters';

const ADMIN_DELIVERY_STATUSES = [
  'PENDING',
  'MATCHED',
  'ACCEPTED',
  'IN_TRANSIT',
  'RECEIVED',
  'PROCESSING',
  'COMPLETED',
  'REJECTED',
  'CANCELLED',
];

export function AdminDashboardPage() {
  const [activeTab, setActiveTab] = useState('verifications'); // 'verifications' | 'recyclers' | 'deliveries'
  const [overview, setOverview] = useState(null);
  const [accounts, setAccounts] = useState([]);
  const [recyclers, setRecyclers] = useState([]);
  const [deliveries, setDeliveries] = useState([]);
  const [recyclerSearch, setRecyclerSearch] = useState('');
  const [deliveryStatusFilter, setDeliveryStatusFilter] = useState('');

  const [editingRecycler, setEditingRecycler] = useState(null);
  const [editForm, setEditForm] = useState(null);
  const [savingEdit, setSavingEdit] = useState(false);

  const [seedingDemo, setSeedingDemo] = useState(false);
  const [error, setError] = useState('');
  const [actionMessage, setActionMessage] = useState('');
  const [loading, setLoading] = useState(true);

  const loadData = useCallback(async () => {
    try {
      const [ov, verifList, recList, delList] = await Promise.all([
        portalService.getAdminOverview(),
        portalService.getPendingVerifications(),
        portalService.getAdminRecyclers(),
        portalService.getAdminDeliveries(),
      ]);
      setOverview(ov);
      setAccounts(verifList);
      setRecyclers(recList);
      setDeliveries(delList);
      setError('');
    } catch (err) {
      setError(err.message || 'Unable to load administrator governance data.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleDecision = async (userId, status) => {
    setActionMessage('');
    try {
      const updated = await portalService.reviewUserVerification(userId, {
        status,
        notes: status === 'VERIFIED' ? 'Approved via Administrator Console' : 'Verification rejected',
      });
      setActionMessage(`Updated ${updated.email} to ${updated.verification_status}.`);
      await loadData();
    } catch (err) {
      setError(err.message);
    }
  };

  const handleSeedDemo = async () => {
    setSeedingDemo(true);
    setActionMessage('');
    setError('');
    try {
      const res = await portalService.seedDemoRecyclers();
      setActionMessage(res.message);
      await loadData();
    } catch (err) {
      setError(err.message || 'Failed to seed sample demonstration recyclers.');
    } finally {
      setSeedingDemo(false);
    }
  };

  const openRecyclerEditor = (rec) => {
    setEditingRecycler(rec);
    setEditForm({
      organization_name: rec.organization_name || '',
      contact_person: rec.contact_person || '',
      mobile_number: rec.mobile_number || '',
      address: rec.address || '',
      service_location: rec.service_location || '',
      capabilities_summary: rec.capabilities_summary || '',
      accepted_categories: rec.accepted_categories || [],
      accepted_component_categories: rec.accepted_component_categories || [],
      recycling_services: rec.recycling_services || [],
      verification_status: rec.verification_status || 'PENDING_VERIFICATION',
      is_active: rec.is_active !== false,
      verification_notes: rec.verification_notes || '',
    });
  };

  const toggleEditList = (field, val) => {
    setEditForm((prev) => ({
      ...prev,
      [field]: prev[field].includes(val) ? prev[field].filter((x) => x !== val) : [...prev[field], val],
    }));
  };

  const handleSaveRecycler = async (e) => {
    e.preventDefault();
    if (!editingRecycler || !editForm) return;
    setSavingEdit(true);
    setError('');
    setActionMessage('');
    try {
      const updated = await portalService.updateAdminRecycler(editingRecycler.id, editForm);
      setActionMessage(`Saved updates for ${updated.organization_name}.`);
      setEditingRecycler(null);
      await loadData();
    } catch (err) {
      setError(err.message || 'Unable to save recycler changes.');
    } finally {
      setSavingEdit(false);
    }
  };

  const handleAdminDeliveryUpdate = async (deliveryId, status, recyclerId = undefined) => {
    setError('');
    setActionMessage('');
    try {
      const updated = await portalService.updateAdminDelivery(deliveryId, {
        status,
        recycler_id: recyclerId || undefined,
        status_notes: `Administrator updated status to ${status}.`,
      });
      setActionMessage(`Delivery "${updated.batch_title}" updated to ${updated.status}.`);
      await loadData();
    } catch (err) {
      setError(err.message || 'Failed to update delivery request.');
    }
  };

  if (loading) return <LoadingSpinner label="Loading administrator governance queue..." />;

  const filteredRecyclers = recyclers.filter((r) => {
    const q = recyclerSearch.trim().toLowerCase();
    if (!q) return true;
    return (
      r.organization_name?.toLowerCase().includes(q) ||
      r.service_location?.toLowerCase().includes(q) ||
      r.email?.toLowerCase().includes(q)
    );
  });

  const filteredDeliveries = deliveries.filter(
    (d) => !deliveryStatusFilter || d.status === deliveryStatusFilter
  );
  const verifiedRecyclersList = recyclers.filter((r) => r.verification_status === 'VERIFIED' && r.is_active);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-100">Administrator Governance Console</h1>
          <p className="mt-1 text-sm text-slate-400">
            Verify operational partners, manage recycling facilities, and monitor e-waste delivery statuses.
          </p>
        </div>

        <div className="inline-flex rounded-xl border border-slate-800 bg-slate-900 p-1">
          {[
            { id: 'verifications', label: `Approvals (${accounts.length})`, icon: ShieldCheck },
            { id: 'recyclers', label: `Manage Recyclers (${recyclers.length})`, icon: Building2 },
            { id: 'deliveries', label: `Deliveries (${deliveries.length})`, icon: PackageCheck },
          ].map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
                  active ? 'bg-emerald-500 text-slate-950' : 'text-slate-300 hover:bg-slate-800'
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      {error && <AlertBanner tone="error" message={error} />}
      {actionMessage && <AlertBanner tone="success" message={actionMessage} />}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <MetricCard title="Total Users" value={overview?.total_users ?? 0} icon={Users} accent="sky" />
        <MetricCard
          title="Pending Reviews"
          value={overview?.pending_verifications ?? 0}
          icon={ShieldCheck}
          accent="amber"
        />
        <MetricCard
          title="Verified Agents"
          value={overview?.verified_agents ?? 0}
          icon={CheckCircle2}
          accent="emerald"
        />
        <MetricCard
          title="Verified Recyclers"
          value={overview?.verified_recyclers ?? 0}
          icon={Building2}
          accent="violet"
        />
        <MetricCard
          title="Active Deliveries"
          value={overview?.active_deliveries ?? 0}
          icon={Truck}
          accent="sky"
        />
      </div>

      {/* TAB 1: VERIFICATION QUEUE */}
      {activeTab === 'verifications' && (
        <Card title="Agent & Recycler Verification Queue" subtitle="Approve or reject operational accounts">
          {accounts.length === 0 ? (
            <p className="py-8 text-center text-sm text-slate-400">
              No collecting agent or recycler applications yet.
            </p>
          ) : (
            <div className="space-y-3">
              {accounts.map((acc) => {
                const tone =
                  acc.verification_status === 'VERIFIED'
                    ? 'success'
                    : acc.verification_status === 'REJECTED'
                      ? 'danger'
                      : 'warning';
                return (
                  <div
                    key={acc.id}
                    className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-slate-950/60 p-4"
                  >
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-slate-100">{acc.full_name}</span>
                        <Badge tone="info">{ROLE_META[acc.role]?.label || acc.role}</Badge>
                        <Badge tone={tone}>{acc.verification_status}</Badge>
                      </div>
                      <p className="text-xs text-slate-400">
                        {acc.email} · {acc.mobile_number}
                      </p>
                      {acc.agent_profile && (
                        <p className="text-xs text-slate-400">
                          Service Area: {acc.agent_profile.service_area} · Doc:{' '}
                          {acc.agent_profile.id_document_filename}
                        </p>
                      )}
                      {acc.recycler_profile && (
                        <>
                          <p className="text-xs text-slate-300">
                            Org: {acc.recycler_profile.organization_name} · Coverage:{' '}
                            {acc.recycler_profile.service_location || acc.recycler_profile.address}
                          </p>
                          <p className="text-xs text-slate-400">
                            Categories: {acc.recycler_profile.accepted_categories.join(', ')}
                          </p>
                          {(acc.recycler_profile.business_documents || []).length > 0 && (
                            <p className="text-xs text-slate-400">
                              Docs:{' '}
                              {acc.recycler_profile.business_documents.map((d) => d.filename).join(', ')}
                            </p>
                          )}
                        </>
                      )}
                    </div>

                    <div className="flex items-center gap-2">
                      <Button
                        variant="primary"
                        size="sm"
                        icon={CheckCircle2}
                        onClick={() => handleDecision(acc.id, 'VERIFIED')}
                      >
                        Verify
                      </Button>
                      <Button
                        variant="danger"
                        size="sm"
                        icon={XCircle}
                        onClick={() => handleDecision(acc.id, 'REJECTED')}
                      >
                        Reject
                      </Button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </Card>
      )}

      {/* TAB 2: MANAGE RECYCLERS */}
      {activeTab === 'recyclers' && (
        <Card
          title="Recycler Organization Management"
          subtitle="Edit facility services, locations, accepted categories, and development sample data"
          headerAction={
            <div className="flex flex-wrap items-center gap-2">
              <input
                type="search"
                value={recyclerSearch}
                onChange={(e) => setRecyclerSearch(e.target.value)}
                placeholder="Search recyclers..."
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 focus:border-emerald-400 focus:outline-none"
              />
              <Button
                variant="secondary"
                size="sm"
                icon={Database}
                isLoading={seedingDemo}
                onClick={handleSeedDemo}
              >
                Load Sample Recyclers (Demo)
              </Button>
            </div>
          }
        >
          {filteredRecyclers.length === 0 ? (
            <p className="py-8 text-center text-sm text-slate-400">
              No recycler organizations recorded yet.
            </p>
          ) : (
            <div className="space-y-3">
              {filteredRecyclers.map((rec) => {
                const verTone =
                  rec.verification_status === 'VERIFIED'
                    ? 'success'
                    : rec.verification_status === 'REJECTED'
                      ? 'danger'
                      : 'warning';
                return (
                  <div
                    key={rec.id}
                    className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-slate-950/60 p-4"
                  >
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-slate-100">{rec.organization_name}</span>
                        <Badge tone={verTone}>{rec.verification_status}</Badge>
                        {!rec.is_active && <Badge tone="danger">Inactive</Badge>}
                        {rec.is_demonstration_data && <Badge tone="warning">Sample Demo</Badge>}
                      </div>
                      <p className="text-xs text-slate-400">
                        {rec.contact_person} · {rec.email} · {rec.mobile_number}
                      </p>
                      <p className="text-xs text-slate-400">
                        Location: {rec.service_location || rec.address}
                      </p>
                      <div className="flex flex-wrap gap-1 pt-1">
                        {(rec.recycling_services || []).map((srv) => (
                          <Badge key={srv} tone="info">
                            {srv}
                          </Badge>
                        ))}
                      </div>
                    </div>

                    <div className="flex items-center gap-2">
                      <Button
                        variant="secondary"
                        size="sm"
                        icon={Edit3}
                        onClick={() => openRecyclerEditor(rec)}
                      >
                        Manage
                      </Button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </Card>
      )}

      {/* TAB 3: DELIVERY REQUESTS & RECYCLING MONITOR */}
      {activeTab === 'deliveries' && (
        <Card
          title="Delivery Requests & Recycling Status Monitor"
          subtitle="Track e-waste dispatches across customers and recycling partners"
          headerAction={
            <select
              value={deliveryStatusFilter}
              onChange={(e) => setDeliveryStatusFilter(e.target.value)}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100"
            >
              <option value="">All Statuses</option>
              {ADMIN_DELIVERY_STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          }
        >
          {filteredDeliveries.length === 0 ? (
            <p className="py-8 text-center text-sm text-slate-400">
              No recycling delivery requests match the selected filter.
            </p>
          ) : (
            <div className="space-y-3">
              {filteredDeliveries.map((del) => {
                const stMeta = DELIVERY_STATUS_META[del.status] || { label: del.status, tone: 'neutral' };
                return (
                  <div
                    key={del.id}
                    className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-800 bg-slate-950/60 p-4"
                  >
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-slate-100">{del.batch_title}</span>
                        <Badge tone={stMeta.tone}>{stMeta.label}</Badge>
                        {del.match_score !== null && del.match_score !== undefined && (
                          <Badge tone="info">{del.match_score}% Match</Badge>
                        )}
                      </div>
                      <p className="text-xs text-slate-400">
                        Customer: {del.customer_name} ({del.customer_email}) → Recycler:{' '}
                        <strong className="text-slate-200">{del.recycler_name}</strong>
                      </p>
                      <p className="text-xs text-slate-400">
                        {del.ewaste_category} · {del.quantity} unit(s) · {del.estimated_weight_kg} kg ·{' '}
                        {formatDateTime(del.created_at)}
                      </p>
                    </div>

                    <div className="flex flex-wrap items-center gap-2">
                      {verifiedRecyclersList.length > 0 && (
                        <select
                          aria-label="Assign recycler"
                          value={del.recycler_user_id || del.recycler_id}
                          onChange={(e) => handleAdminDeliveryUpdate(del.id, del.status, e.target.value)}
                          className="rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-200"
                        >
                          {verifiedRecyclersList.map((r) => (
                            <option key={r.id} value={r.id}>
                              {r.organization_name}
                            </option>
                          ))}
                        </select>
                      )}
                      <select
                        aria-label="Update delivery status"
                        value={del.status}
                        onChange={(e) => handleAdminDeliveryUpdate(del.id, e.target.value)}
                        className="rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs text-slate-200"
                      >
                        {ADMIN_DELIVERY_STATUSES.map((st) => (
                          <option key={st} value={st}>
                            {st}
                          </option>
                        ))}
                      </select>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </Card>
      )}

      {/* ADMIN EDIT RECYCLER MODAL */}
      {editingRecycler && editForm && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/75 p-4 backdrop-blur-xs">
          <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="text-lg font-bold text-slate-100">
                  Manage Recycler — {editingRecycler.organization_name}
                </h2>
                <p className="text-xs text-slate-400">
                  Update service area, capabilities, categories, and operational status in MongoDB.
                </p>
              </div>
              <button
                type="button"
                onClick={() => setEditingRecycler(null)}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleSaveRecycler} className="mt-4 space-y-4">
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-300">Organization Name</label>
                  <input
                    type="text"
                    required
                    value={editForm.organization_name}
                    onChange={(e) => setEditForm((p) => ({ ...p, organization_name: e.target.value }))}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-300">Contact Person</label>
                  <input
                    type="text"
                    required
                    value={editForm.contact_person}
                    onChange={(e) => setEditForm((p) => ({ ...p, contact_person: e.target.value }))}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                  />
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-300">Service Location</label>
                  <input
                    type="text"
                    value={editForm.service_location}
                    onChange={(e) => setEditForm((p) => ({ ...p, service_location: e.target.value }))}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-300">Phone Number</label>
                  <input
                    type="text"
                    value={editForm.mobile_number}
                    onChange={(e) => setEditForm((p) => ({ ...p, mobile_number: e.target.value }))}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-slate-300">Facility Address</label>
                <input
                  type="text"
                  value={editForm.address}
                  onChange={(e) => setEditForm((p) => ({ ...p, address: e.target.value }))}
                  className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                />
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-slate-300">Verification Status</label>
                  <select
                    value={editForm.verification_status}
                    onChange={(e) => setEditForm((p) => ({ ...p, verification_status: e.target.value }))}
                    className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100"
                  >
                    <option value="PENDING_VERIFICATION">PENDING_VERIFICATION</option>
                    <option value="VERIFIED">VERIFIED</option>
                    <option value="REJECTED">REJECTED</option>
                  </select>
                </div>
                <div className="flex items-end pb-2">
                  <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-semibold text-slate-200">
                    <input
                      type="checkbox"
                      checked={editForm.is_active}
                      onChange={(e) => setEditForm((p) => ({ ...p, is_active: e.target.checked }))}
                      className="h-4 w-4 rounded accent-emerald-500"
                    />
                    Facility Active in Matching &amp; Directory
                  </label>
                </div>
              </div>

              <div>
                <span className="mb-1.5 block text-xs font-semibold text-slate-300">Recycling Services</span>
                <div className="flex flex-wrap gap-1.5">
                  {RECYCLING_SERVICES.map((srv) => {
                    const active = editForm.recycling_services.includes(srv);
                    return (
                      <button
                        key={srv}
                        type="button"
                        onClick={() => toggleEditList('recycling_services', srv)}
                        className={`rounded-lg border px-2.5 py-1 text-xs ${
                          active
                            ? 'border-emerald-500 bg-emerald-500/20 text-emerald-200'
                            : 'border-slate-700 bg-slate-950 text-slate-400'
                        }`}
                      >
                        {srv}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <span className="mb-1.5 block text-xs font-semibold text-slate-300">
                  Accepted Component Categories
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {COMPONENT_CATEGORIES.map((comp) => {
                    const active = editForm.accepted_component_categories.includes(comp);
                    return (
                      <button
                        key={comp}
                        type="button"
                        onClick={() => toggleEditList('accepted_component_categories', comp)}
                        className={`rounded-lg border px-2.5 py-1 text-xs ${
                          active
                            ? 'border-emerald-500 bg-emerald-500/20 text-emerald-200'
                            : 'border-slate-700 bg-slate-950 text-slate-400'
                        }`}
                      >
                        {comp}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <span className="mb-1.5 block text-xs font-semibold text-slate-300">
                  Accepted E-Waste Categories
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {EWASTE_CATEGORIES.map((cat) => {
                    const active = editForm.accepted_categories.includes(cat);
                    return (
                      <button
                        key={cat}
                        type="button"
                        onClick={() => toggleEditList('accepted_categories', cat)}
                        className={`rounded-lg border px-2.5 py-1 text-xs ${
                          active
                            ? 'border-emerald-500 bg-emerald-500/20 text-emerald-200'
                            : 'border-slate-700 bg-slate-950 text-slate-400'
                        }`}
                      >
                        {cat}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <Button type="button" variant="secondary" size="sm" onClick={() => setEditingRecycler(null)}>
                  Cancel
                </Button>
                <Button type="submit" variant="primary" size="sm" isLoading={savingEdit}>
                  Save Facility Changes
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
