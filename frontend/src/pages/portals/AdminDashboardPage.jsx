import { useCallback, useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  BrainCircuit,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  ClipboardList,
  Cpu,
  Download,
  FileText,
  LayoutDashboard,
  LogOut,
  PackageCheck,
  Recycle,
  Search,
  Settings,
  ShieldCheck,
  Tags,
  Truck,
  Users,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { AnalysisHistoryPage } from '@/pages/customer/AnalysisHistoryPage';
import { AlertBanner } from '@/components/common/AlertBanner';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { Card } from '@/components/common/Card';
import { DataTable } from '@/components/common/DataTable';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { MetricCard } from '@/components/common/MetricCard';
import { useAuth } from '@/hooks/useAuth';
import { portalService } from '@/services/portalService';
import { formatCurrency, formatDateTime } from '@/utils/formatters';
import { ROUTES } from '@/utils/constants';

const ADMIN_SECTIONS = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'users', label: 'User Management', icon: Users },
  { id: 'agents', label: 'Collecting Agent Management', icon: Truck },
  { id: 'recyclers', label: 'Recycler Management', icon: Recycle },
  { id: 'pickups', label: 'Pickup Requests', icon: ClipboardList },
  { id: 'collections', label: 'Collection Management', icon: PackageCheck },
  { id: 'categories', label: 'E-Waste Categories', icon: Tags },
  { id: 'analyses', label: 'Analysis Records', icon: FileText },
  { id: 'ai', label: 'AI Model Statistics', icon: BrainCircuit },
  { id: 'analytics', label: 'Recovery Analytics', icon: BarChart3 },
  { id: 'reports', label: 'Reports', icon: Download },
  { id: 'settings', label: 'System Settings', icon: Settings },
];

const CHART_COLORS = ['#10B981', '#38BDF8', '#A78BFA', '#F59E0B', '#F87171', '#2DD4BF'];
const COLLECTION_STATUSES = ['PENDING', 'ASSIGNED', 'IN_TRANSIT', 'COMPLETED', 'CANCELLED', 'REJECTED'];

function EmptyState({ children = 'No records available.' }) {
  return (
    <div className="flex min-h-44 flex-col items-center justify-center rounded-xl border border-dashed border-slate-700 px-5 py-8 text-center text-sm text-slate-400">
      <Activity className="mb-2 h-6 w-6 text-slate-500" />
      {children}
    </div>
  );
}

function ChartPanel({ title, children, empty }) {
  return (
    <Card title={title}>
      {empty ? <EmptyState>No records have been recorded for this chart yet.</EmptyState> : children}
    </Card>
  );
}

function AnalyticsCharts({ analytics = {} }) {
  const monthly = analytics.monthly_analysis_trends || [];
  const components = analytics.component_category_distribution || [];
  const reusability = analytics.reusability_distribution || [];
  const collections = analytics.collection_activity || [];
  const deliveries = analytics.recycler_delivery_statistics || [];
  const recommendations = analytics.recovery_recommendation_distribution || [];

  return (
    <div className="grid gap-5 xl:grid-cols-2">
      <ChartPanel title="Monthly analysis trends" empty={!monthly.length}>
        <ResponsiveContainer width="100%" height={250}>
          <AreaChart data={monthly}>
            <defs>
              <linearGradient id="analysisTrend" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#10B981" stopOpacity={0.45} />
                <stop offset="100%" stopColor="#10B981" stopOpacity={0.02} />
              </linearGradient>
            </defs>
            <CartesianGrid stroke="#1E293B" strokeDasharray="3 3" />
            <XAxis dataKey="month" stroke="#94A3B8" fontSize={11} />
            <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
            <Tooltip />
            <Area type="monotone" dataKey="count" name="Analyses" stroke="#10B981" fill="url(#analysisTrend)" />
          </AreaChart>
        </ResponsiveContainer>
      </ChartPanel>

      <ChartPanel title="Component category distribution" empty={!components.length}>
        <ResponsiveContainer width="100%" height={250}>
          <BarChart data={components} margin={{ bottom: 35 }}>
            <CartesianGrid stroke="#1E293B" strokeDasharray="3 3" />
            <XAxis dataKey="category" stroke="#94A3B8" fontSize={10} angle={-20} textAnchor="end" interval={0} />
            <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
            <Tooltip />
            <Bar dataKey="count" name="Components" fill="#38BDF8" radius={[5, 5, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </ChartPanel>

      <ChartPanel title="Reusability distribution" empty={!reusability.length}>
        <ResponsiveContainer width="100%" height={250}>
          <PieChart>
            <Pie data={reusability} dataKey="count" nameKey="disposition" innerRadius={55} outerRadius={90} paddingAngle={3}>
              {reusability.map((entry, index) => (
                <Cell key={entry.disposition} fill={CHART_COLORS[index % CHART_COLORS.length]} />
              ))}
            </Pie>
            <Tooltip />
            <Legend />
          </PieChart>
        </ResponsiveContainer>
      </ChartPanel>

      <ChartPanel title="Collection activity" empty={!collections.length}>
        <ResponsiveContainer width="100%" height={250}>
          <AreaChart data={collections}>
            <CartesianGrid stroke="#1E293B" strokeDasharray="3 3" />
            <XAxis dataKey="month" stroke="#94A3B8" fontSize={11} />
            <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
            <Tooltip />
            <Legend />
            <Area type="monotone" dataKey="requests" name="Requests" stroke="#38BDF8" fill="#38BDF833" />
            <Area type="monotone" dataKey="completed" name="Completed" stroke="#10B981" fill="#10B98133" />
          </AreaChart>
        </ResponsiveContainer>
      </ChartPanel>

      <ChartPanel title="Recycler delivery statistics" empty={!deliveries.length}>
        <ResponsiveContainer width="100%" height={250}>
          <BarChart data={deliveries}>
            <CartesianGrid stroke="#1E293B" strokeDasharray="3 3" />
            <XAxis dataKey="status" stroke="#94A3B8" fontSize={10} />
            <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
            <Tooltip />
            <Bar dataKey="count" name="Deliveries" fill="#A78BFA" radius={[5, 5, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </ChartPanel>

      <ChartPanel title="Recovery recommendation distribution" empty={!recommendations.length}>
        <ResponsiveContainer width="100%" height={250}>
          <BarChart data={recommendations}>
            <CartesianGrid stroke="#1E293B" strokeDasharray="3 3" />
            <XAxis dataKey="pathway" stroke="#94A3B8" fontSize={10} />
            <YAxis stroke="#94A3B8" fontSize={11} allowDecimals={false} />
            <Tooltip />
            <Bar dataKey="count" name="Recommendations" fill="#F59E0B" radius={[5, 5, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </ChartPanel>
    </div>
  );
}

function OverviewSection({ overview }) {
  const cards = [
    { title: 'Total Users', value: overview.total_users, icon: Users, accent: 'sky' },
    { title: 'Collecting Agents', value: overview.total_collecting_agents, icon: Truck, accent: 'violet' },
    { title: 'Recyclers', value: overview.total_recyclers, icon: Recycle, accent: 'emerald' },
    { title: 'Pickup Requests', value: overview.total_pickup_requests, icon: ClipboardList, accent: 'amber' },
    { title: 'Total Analyses', value: overview.total_analyses, icon: FileText, accent: 'sky' },
    { title: 'Components Identified', value: overview.total_components_identified, icon: BrainCircuit, accent: 'violet' },
    { title: 'Completed Collections', value: overview.completed_collections, icon: CheckCircle2, accent: 'emerald' },
    {
      title: 'Estimated Recovery Value',
      value: formatCurrency(overview.estimated_recovery_value_usd),
      icon: BarChart3,
      accent: 'amber',
    },
  ];

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map((card) => <MetricCard key={card.title} {...card} />)}
      </div>
      <AnalyticsCharts analytics={overview.analytics} />
    </div>
  );
}

function StatusBadge({ value }) {
  const tone = value === 'VERIFIED' || value === 'COMPLETED' || value === 'ANALYZED'
    ? 'success'
    : value === 'REJECTED' || value === 'CANCELLED'
      ? 'danger'
      : value === 'IN_TRANSIT'
        ? 'info'
        : 'warning';
  return <Badge tone={tone}>{value || 'UNKNOWN'}</Badge>;
}

function UserManagement({ data, onToggle, onVerify, currentUserId, page, setPage }) {
  const columns = [
    {
      key: 'name',
      label: 'Account',
      render: (row) => (
        <div>
          <p className="font-semibold">{row.full_name}</p>
          <p className="text-xs text-slate-400">{row.email}</p>
        </div>
      ),
    },
    { key: 'role', label: 'Role', render: (row) => <Badge tone="info">{row.role.replaceAll('_', ' ')}</Badge> },
    { key: 'verification_status', label: 'Verification', render: (row) => <StatusBadge value={row.verification_status} /> },
    {
      key: 'active',
      label: 'Account',
      render: (row) => <StatusBadge value={row.is_active ? 'ACTIVE' : 'INACTIVE'} />,
    },
    { key: 'created_at', label: 'Joined', render: (row) => formatDateTime(row.created_at) },
    {
      key: 'actions',
      label: 'Actions',
      render: (row) => (
        <div className="flex flex-wrap gap-2">
          {['collecting_agent', 'recycler'].includes(row.role) && row.verification_status === 'PENDING_VERIFICATION' && (
            <button type="button" className="text-xs font-semibold text-emerald-300" onClick={() => onVerify(row.id, 'VERIFIED')}>
              Verify
            </button>
          )}
          {row.role !== 'administrator' && (
            <button
              type="button"
              className="text-xs font-semibold text-amber-300 disabled:opacity-40"
              disabled={row.id === currentUserId}
              onClick={() => onToggle(row)}
            >
              {row.is_active ? 'Deactivate' : 'Activate'}
            </button>
          )}
        </div>
      ),
    },
  ];

  return (
    <>
      <DataTable columns={columns} data={data.items || []} emptyMessage="No users match the selected search." />
      <Pagination page={page} pages={data.total_pages || 1} total={data.total || 0} onPage={setPage} />
    </>
  );
}

function Pagination({ page, pages, total, onPage }) {
  return (
    <div className="mt-4 flex items-center justify-between text-xs text-slate-400">
      <span>{total} records · Page {page} of {pages}</span>
      <div className="flex gap-2">
        <button type="button" aria-label="Previous page" disabled={page <= 1} onClick={() => onPage(page - 1)} className="rounded border border-slate-700 p-1.5 disabled:opacity-40">
          <ChevronLeft className="h-4 w-4" />
        </button>
        <button type="button" aria-label="Next page" disabled={page >= pages} onClick={() => onPage(page + 1)} className="rounded border border-slate-700 p-1.5 disabled:opacity-40">
          <ChevronRight className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}

function AgentManagement({ agents, activities, onToggle, onVerify, currentUserId }) {
  const activityById = useMemo(() => new Map(activities.map((item) => [item.id, item])), [activities]);
  const columns = [
    {
      key: 'agent',
      label: 'Collecting Agent',
      render: (row) => <div><p className="font-semibold">{row.full_name}</p><p className="text-xs text-slate-400">{row.email}</p></div>,
    },
    { key: 'verification_status', label: 'Verification', render: (row) => <StatusBadge value={row.verification_status} /> },
    { key: 'active', label: 'Account', render: (row) => <StatusBadge value={row.is_active ? 'ACTIVE' : 'INACTIVE'} /> },
    { key: 'assigned', label: 'Assigned', render: (row) => activityById.get(row.id)?.assigned_count || 0 },
    { key: 'active_count', label: 'Active Pickups', render: (row) => activityById.get(row.id)?.active_count || 0 },
    { key: 'completed_count', label: 'Completed', render: (row) => activityById.get(row.id)?.completed_count || 0 },
    {
      key: 'last_activity_at',
      label: 'Last Activity',
      render: (row) => formatDateTime(activityById.get(row.id)?.last_activity_at),
    },
    {
      key: 'actions',
      label: 'Actions',
      render: (row) => (
        <div className="flex flex-wrap gap-2">
          {row.verification_status === 'PENDING_VERIFICATION' && (
            <>
              <button type="button" className="text-xs font-semibold text-emerald-300" onClick={() => onVerify(row.id, 'VERIFIED')}>Verify</button>
              <button type="button" className="text-xs font-semibold text-rose-300" onClick={() => onVerify(row.id, 'REJECTED')}>Reject</button>
            </>
          )}
          <button type="button" disabled={row.id === currentUserId} className="text-xs font-semibold text-amber-300 disabled:opacity-40" onClick={() => onToggle(row)}>
            {row.is_active ? 'Deactivate' : 'Activate'}
          </button>
        </div>
      ),
    },
  ];

  return (
    <>
      <DataTable columns={columns} data={agents.items || []} emptyMessage="No collecting agent accounts have been recorded." />
    </>
  );
}

function RecyclerManagement({ recyclers, onUpdate, onVerify }) {
  const columns = [
    {
      key: 'organization',
      label: 'Recycler',
      render: (row) => <div><p className="font-semibold">{row.organization_name}</p><p className="text-xs text-slate-400">{row.email}</p></div>,
    },
    { key: 'service_location', label: 'Service Area', render: (row) => row.service_location || row.address },
    { key: 'verification_status', label: 'Verification', render: (row) => <StatusBadge value={row.verification_status} /> },
    { key: 'active', label: 'Facility', render: (row) => <StatusBadge value={row.is_active ? 'ACTIVE' : 'INACTIVE'} /> },
    { key: 'categories', label: 'Accepted Streams', render: (row) => (row.accepted_categories || []).join(', ') || '—' },
    {
      key: 'actions',
      label: 'Actions',
      render: (row) => (
        <div className="flex flex-wrap gap-2">
          {row.verification_status === 'PENDING_VERIFICATION' && (
            <>
              <button type="button" className="text-xs font-semibold text-emerald-300" onClick={() => onVerify(row.user_id || row.id, 'VERIFIED')}>Verify</button>
              <button type="button" className="text-xs font-semibold text-rose-300" onClick={() => onVerify(row.user_id || row.id, 'REJECTED')}>Reject</button>
            </>
          )}
          <button type="button" className="text-xs font-semibold text-amber-300" onClick={() => onUpdate(row)}>
            {row.is_active ? 'Deactivate facility' : 'Activate facility'}
          </button>
        </div>
      ),
    },
  ];

  return <DataTable columns={columns} data={recyclers} emptyMessage="No recycler organizations have been recorded." />;
}

function RecyclerDeliveries({ deliveries, onStatus }) {
  const columns = [
    { key: 'batch_title', label: 'Delivery Batch' },
    {
      key: 'recycler_name',
      label: 'Recycler',
      render: (row) => <div><p className="font-semibold">{row.recycler_name}</p><p className="text-xs text-slate-400">{row.recycler_service_location}</p></div>,
    },
    { key: 'ewaste_category', label: 'E-Waste' },
    { key: 'quantity', label: 'Quantity' },
    { key: 'status', label: 'Status', render: (row) => <StatusBadge value={row.status} /> },
    { key: 'created_at', label: 'Created', render: (row) => formatDateTime(row.created_at) },
    {
      key: 'update',
      label: 'Update Delivery',
      render: (row) => (
        <select
          aria-label={`Update recycler delivery ${row.batch_title}`}
          value={row.status}
          onChange={(event) => onStatus(row, event.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 text-xs text-slate-100"
        >
          {['PENDING', 'MATCHED', 'ACCEPTED', 'IN_TRANSIT', 'RECEIVED', 'PROCESSING', 'COMPLETED', 'REJECTED', 'CANCELLED'].map((status) => (
            <option key={status} value={status}>{status}</option>
          ))}
        </select>
      ),
    },
  ];

  return <DataTable columns={columns} data={deliveries} emptyMessage="No recycler deliveries have been recorded." />;
}

function CollectionTable({ requests, agents, onAssign, onStatus }) {
  const availableAgents = agents.filter((agent) => agent.is_active && agent.verification_status === 'VERIFIED');
  const columns = [
    {
      key: 'request',
      label: 'Pickup Request',
      render: (row) => <div><p className="font-semibold">{row.device_name}</p><p className="text-xs text-slate-400">{row.customer_name} · {row.customer_email}</p></div>,
    },
    { key: 'category', label: 'E-Waste', render: (row) => `${row.ewaste_category} · ${row.quantity} unit(s)` },
    { key: 'pickup_address', label: 'Pickup Address' },
    { key: 'status', label: 'Status', render: (row) => <StatusBadge value={row.status} /> },
    { key: 'agent', label: 'Assigned Agent', render: (row) => row.assigned_agent_name || 'Unassigned' },
    {
      key: 'assign',
      label: 'Assign',
      render: (row) => (
        <select
          aria-label={`Assign agent for ${row.device_name}`}
          value={row.assigned_agent_id || ''}
          onChange={(event) => onAssign(row, event.target.value)}
          className="max-w-44 rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 text-xs text-slate-100"
        >
          <option value="">Unassigned</option>
          {availableAgents.map((agent) => <option key={agent.id} value={agent.id}>{agent.full_name}</option>)}
        </select>
      ),
    },
    {
      key: 'collection_status',
      label: 'Update Status',
      render: (row) => (
        <select
          aria-label={`Update status for ${row.device_name}`}
          value={row.status}
          onChange={(event) => onStatus(row, event.target.value)}
          className="rounded-lg border border-slate-700 bg-slate-900 px-2 py-1.5 text-xs text-slate-100"
        >
          {COLLECTION_STATUSES.map((status) => <option key={status} value={status}>{status}</option>)}
        </select>
      ),
    },
    { key: 'created_at', label: 'Requested', render: (row) => formatDateTime(row.created_at) },
  ];

  return <DataTable columns={columns} data={requests} emptyMessage="No pickup requests match this status." />;
}

function CategoryManagement({ categories, onCreate, onToggle }) {
  const [categoryType, setCategoryType] = useState('ewaste');
  const [name, setName] = useState('');
  const [saving, setSaving] = useState(false);
  const filtered = categories.filter((category) => category.category_type === categoryType);

  const submit = async (event) => {
    event.preventDefault();
    if (!name.trim()) return;
    setSaving(true);
    try {
      await onCreate({ category_type: categoryType, name: name.trim() });
      setName('');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-5">
      <Card title="Add a category" subtitle="Active categories are used by recycler registration and matching options.">
        <form onSubmit={submit} className="flex flex-wrap gap-3">
          <select value={categoryType} onChange={(event) => setCategoryType(event.target.value)} className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100">
            <option value="ewaste">E-waste category</option>
            <option value="component">Component category</option>
          </select>
          <input value={name} onChange={(event) => setName(event.target.value)} minLength={2} maxLength={120} required placeholder="Category name" className="min-w-60 flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100" />
          <Button type="submit" variant="primary" isLoading={saving}>Add Category</Button>
        </form>
      </Card>
      <Card title={categoryType === 'ewaste' ? 'E-Waste Categories' : 'Component Categories'}>
        {filtered.length ? (
          <div className="divide-y divide-slate-800">
            {filtered.map((category) => (
              <div key={category.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div className="flex items-center gap-2">
                  <Tags className="h-4 w-4 text-emerald-400" />
                  <span className="text-sm text-slate-100">{category.name}</span>
                  <StatusBadge value={category.is_active ? 'ACTIVE' : 'INACTIVE'} />
                </div>
                <button type="button" onClick={() => onToggle(category)} className="text-xs font-semibold text-amber-300">
                  {category.is_active ? 'Deactivate' : 'Activate'}
                </button>
              </div>
            ))}
          </div>
        ) : <EmptyState>No categories of this type have been recorded.</EmptyState>}
      </Card>
    </div>
  );
}

function AiStatistics({ statistics }) {
  const runtime = statistics.runtime || {};
  const statusData = statistics.analysis_status_distribution || [];
  const modeData = statistics.model_mode_distribution || [];
  const classes = runtime.model_class_names?.length
    ? runtime.model_class_names
    : (runtime.target_classes || []);
  const evaluation = statistics.evaluation_results || {};
  const metricRows = [
    ['Precision', 'precision'],
    ['Recall', 'recall'],
    ['mAP@0.50', 'map50'],
    ['mAP@0.50:0.95', 'map50_95'],
  ];
  const renderEvaluation = (label, metrics) => (
    <Card title={`${label} evaluation`} subtitle="Measured on the supplied dataset split.">
      {metrics ? (
        <div className="grid gap-3 sm:grid-cols-2">
          {metricRows.map(([name, key]) => (
            <div key={key} className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
              <p className="text-xs text-slate-400">{name}</p>
              <p className="mt-1 font-mono text-lg font-bold text-slate-100">
                {typeof metrics[key] === 'number' ? `${(metrics[key] * 100).toFixed(2)}%` : '—'}
              </p>
            </div>
          ))}
        </div>
      ) : <EmptyState>No measured evaluation results are available.</EmptyState>}
    </Card>
  );

  return (
    <div className="space-y-5">
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard title="AI Pipeline" value={runtime.ai_available ? 'Available' : 'Unavailable'} icon={BrainCircuit} accent={runtime.ai_available ? 'emerald' : 'amber'} />
        <MetricCard title="Model Name" value={runtime.model_name || 'Not reported'} icon={Cpu} accent="sky" />
        <MetricCard title="Model Mode" value={runtime.mode || 'Not reported'} icon={Activity} accent="sky" />
        <MetricCard title="Observed Mean Confidence" value={statistics.observed_mean_detection_confidence == null ? '—' : `${(statistics.observed_mean_detection_confidence * 100).toFixed(1)}%`} icon={BarChart3} accent="violet" />
      </div>
      {runtime.unavailable_reason && <AlertBanner tone="warning" message={runtime.unavailable_reason} />}
      <Card title={`Supported Model Classes (${classes.length})`} subtitle="Class IDs follow this order; the application taxonomy remains unchanged.">
        {classes.length ? (
          <div className="flex flex-wrap gap-2">
            {classes.map((name, index) => (
              <Badge key={`${index}-${name}`} variant="light" tone="info">{index}: {name}</Badge>
            ))}
          </div>
        ) : <EmptyState>Model class names are not available.</EmptyState>}
      </Card>
      <div className="grid gap-5 xl:grid-cols-2">
        {renderEvaluation('Validation', evaluation.validation)}
        {renderEvaluation('Held-out test', evaluation.held_out_test)}
      </div>
      <div className="grid gap-5 xl:grid-cols-2">
        <Card title="Persisted analysis outcomes">
          {statusData.length ? statusData.map((item) => (
            <div key={item.status} className="flex justify-between border-b border-slate-800 py-3 text-sm">
              <span>{item.status}</span><span className="font-mono text-slate-300">{item.count}</span>
            </div>
          )) : <EmptyState>No analysis outcomes have been recorded.</EmptyState>}
        </Card>
        <Card title="Persisted model modes">
          {modeData.length ? modeData.map((item) => (
            <div key={item.mode} className="flex justify-between border-b border-slate-800 py-3 text-sm">
              <span>{item.mode}</span><span className="font-mono text-slate-300">{item.count}</span>
            </div>
          )) : <EmptyState>No model mode records have been recorded.</EmptyState>}
        </Card>
      </div>
      <AlertBanner
        tone="info"
        message={`${statistics.evaluation_note || ''} Persisted confidence observations: ${statistics.confidence_sample_count || 0} analyses. Confidence is not accuracy.`}
      />
    </div>
  );
}

function ReportsSection({ overview, onDownload, downloading }) {
  return (
    <Card
      title="Platform Summary Report"
      subtitle="Generate a PDF from current MongoDB user, collection, analysis, and recovery analytics."
      headerAction={<Button variant="primary" icon={Download} isLoading={downloading} onClick={onDownload}>Download PDF</Button>}
    >
      {overview ? (
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[
            ['Users', overview.total_users],
            ['Agents', overview.total_collecting_agents],
            ['Recyclers', overview.total_recyclers],
            ['Pickup requests', overview.total_pickup_requests],
            ['Analyses', overview.total_analyses],
            ['Components', overview.total_components_identified],
            ['Completed collections', overview.completed_collections],
            ['Estimated recovery value', formatCurrency(overview.estimated_recovery_value_usd)],
          ].map(([label, value]) => (
            <div key={label} className="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
              <p className="text-xs text-slate-400">{label}</p>
              <p className="mt-1 text-lg font-bold text-slate-100">{value ?? 0}</p>
            </div>
          ))}
        </div>
      ) : <EmptyState>Platform report metrics are not available.</EmptyState>}
    </Card>
  );
}

function SettingsSection({ settings }) {
  if (!settings) return <EmptyState>System settings are not available.</EmptyState>;
  const rows = [
    ['Application', settings.application_name],
    ['Version', settings.application_version],
    ['Environment', settings.environment],
    ['Debug mode', settings.debug ? 'Enabled' : 'Disabled'],
    ['Database engine', settings.database?.engine],
    ['Database status', settings.database?.connected ? 'Connected' : 'Unavailable'],
    ['Database name', settings.database?.database_name],
    ['AI model mode', settings.ai_model_mode],
    ['Maximum upload size', `${settings.max_upload_size_mb} MB`],
  ];

  return (
    <Card title="System Settings" subtitle="Operational configuration is read-only here; secrets are never returned by the API.">
      <div className="divide-y divide-slate-800">
        {rows.map(([label, value]) => (
          <div key={label} className="flex flex-wrap justify-between gap-3 py-3 text-sm">
            <span className="text-slate-400">{label}</span>
            <span className="font-medium text-slate-100">{value ?? 'Not configured'}</span>
          </div>
        ))}
      </div>
      {settings.database?.detail && <p className="mt-4 break-all text-xs text-slate-500">{settings.database.detail}</p>}
    </Card>
  );
}

export function AdminDashboardPage() {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const [activeSection, setActiveSection] = useState('overview');
  const [overview, setOverview] = useState(null);
  const [userPage, setUserPage] = useState(1);
  const [userSearch, setUserSearch] = useState('');
  const [userResponse, setUserResponse] = useState({ items: [], total: 0, total_pages: 1 });
  const [agents, setAgents] = useState({ items: [], total: 0, total_pages: 1 });
  const [agentDirectory, setAgentDirectory] = useState([]);
  const [agentActivity, setAgentActivity] = useState([]);
  const [recyclers, setRecyclers] = useState([]);
  const [deliveries, setDeliveries] = useState([]);
  const [collections, setCollections] = useState([]);
  const [categories, setCategories] = useState([]);
  const [aiStatistics, setAiStatistics] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [systemSettings, setSystemSettings] = useState(null);
  const [pickupStatus, setPickupStatus] = useState('PENDING');
  const [collectionStatus, setCollectionStatus] = useState('');
  const [sectionLoading, setSectionLoading] = useState(true);
  const [downloading, setDownloading] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const refreshSection = useCallback(async () => {
    setSectionLoading(true);
    setError('');
    try {
      if (['overview', 'reports'].includes(activeSection)) {
        setOverview(await portalService.getAdminOverview());
      } else if (activeSection === 'users') {
        setUserResponse(await portalService.getAdminUsers({
          search: userSearch.trim() || undefined,
          page: userPage,
          page_size: 20,
        }));
      } else if (activeSection === 'agents') {
        const activity = await portalService.getAdminAgentActivity();
        setAgents({ items: activity, total: activity.length, total_pages: 1 });
        setAgentDirectory(activity);
        setAgentActivity(activity);
      } else if (activeSection === 'recyclers') {
        const [recyclerList, deliveryList] = await Promise.all([
          portalService.getAdminRecyclers(),
          portalService.getAdminDeliveries(),
        ]);
        setRecyclers(recyclerList);
        setDeliveries(deliveryList);
      } else if (activeSection === 'pickups') {
        const [requestList, activity] = await Promise.all([
          portalService.getAdminCollections({ status_filter: pickupStatus }),
          portalService.getAdminAgentActivity(),
        ]);
        setCollections(requestList);
        setAgentDirectory(activity);
      } else if (activeSection === 'collections') {
        const [requestList, activity] = await Promise.all([
          portalService.getAdminCollections({ status_filter: collectionStatus || undefined }),
          portalService.getAdminAgentActivity(),
        ]);
        setCollections(requestList);
        setAgentDirectory(activity);
      } else if (activeSection === 'categories') {
        setCategories(await portalService.getAdminCategories());
      } else if (activeSection === 'ai') {
        setAiStatistics(await portalService.getAdminAiStatistics());
      } else if (activeSection === 'analytics') {
        setAnalytics(await portalService.getAdminAnalytics());
      } else if (activeSection === 'settings') {
        setSystemSettings(await portalService.getAdminSystemSettings());
      }
    } catch (requestError) {
      setError(requestError.message || 'Unable to load administrator records.');
    } finally {
      setSectionLoading(false);
    }
  }, [activeSection, collectionStatus, pickupStatus, userPage, userSearch]);

  useEffect(() => {
    refreshSection();
  }, [refreshSection]);

  const runAdminAction = async (action, successMessage) => {
    setError('');
    setNotice('');
    try {
      await action();
      setNotice(successMessage);
      await refreshSection();
    } catch (requestError) {
      setError(requestError.message || 'The administrator action could not be completed.');
    }
  };

  const toggleUserActive = (target) => runAdminAction(
    () => portalService.updateAdminUserStatus(target.id, !target.is_active),
    `${target.full_name}'s account is now ${target.is_active ? 'inactive' : 'active'}.`
  );
  const reviewAccount = (userId, verificationStatus) => runAdminAction(
    () => portalService.reviewUserVerification(userId, {
      status: verificationStatus,
      notes: `${verificationStatus === 'VERIFIED' ? 'Verified' : 'Rejected'} by administrator.`,
    }),
    `Account verification changed to ${verificationStatus}.`
  );
  const assignPickup = (request, agentId) => runAdminAction(
    () => portalService.updateAdminCollection(request.id, { assigned_agent_id: agentId || null }),
    agentId ? `Pickup assigned to a collecting agent.` : 'Pickup assignment cleared.'
  );
  const updateCollectionStatus = (request, status) => runAdminAction(
    () => portalService.updateAdminCollection(request.id, { status }),
    `Collection status updated to ${status}.`
  );
  const toggleCategory = (category) => runAdminAction(
    () => portalService.updateAdminCategory(category.id, { is_active: !category.is_active }),
    `${category.name} ${category.is_active ? 'deactivated' : 'activated'}.`
  );
  const toggleRecycler = (recycler) => runAdminAction(
    () => portalService.updateAdminRecycler(recycler.id, { is_active: !recycler.is_active }),
    `${recycler.organization_name} facility updated.`
  );
  const updateDeliveryStatus = (delivery, status) => runAdminAction(
    () => portalService.updateAdminDelivery(delivery.id, { status }),
    `Recycler delivery status updated to ${status}.`
  );

  const createCategory = (payload) => runAdminAction(
    () => portalService.createAdminCategory(payload),
    `${payload.name} category added.`
  );

  const downloadReport = async () => {
    setDownloading(true);
    setError('');
    try {
      const blob = await portalService.downloadAdminReport();
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = 'rematrix-admin-overview.pdf';
      document.body.appendChild(anchor);
      anchor.click();
      anchor.remove();
      URL.revokeObjectURL(url);
    } catch (requestError) {
      setError(requestError.message || 'Unable to generate the administrator report.');
    } finally {
      setDownloading(false);
    }
  };

  const handleLogout = async () => {
    await logout();
    navigate(ROUTES.LOGIN_ADMIN, { replace: true });
  };

  const activeSectionLabel = ADMIN_SECTIONS.find((section) => section.id === activeSection)?.label || 'Overview';
  const sectionContent = () => {
    if (sectionLoading) return <LoadingSpinner label={`Loading ${activeSectionLabel.toLowerCase()}...`} />;
    switch (activeSection) {
      case 'overview':
        return overview ? <OverviewSection overview={overview} /> : <EmptyState>Dashboard metrics are unavailable.</EmptyState>;
      case 'users':
        return (
          <Card
            title="User Accounts"
            subtitle="Account status and operational verification are enforced by administrator APIs."
            headerAction={
              <div className="relative">
                <Search className="absolute left-2.5 top-2 h-4 w-4 text-slate-400" />
                <input value={userSearch} onChange={(event) => { setUserPage(1); setUserSearch(event.target.value); }} placeholder="Search name or email" className="w-56 rounded-lg border border-slate-700 bg-slate-950 py-1.5 pl-8 pr-3 text-xs text-slate-100" />
              </div>
            }
          >
            <UserManagement
              data={userResponse}
              onToggle={toggleUserActive}
              onVerify={reviewAccount}
              currentUserId={user?.id}
              page={userPage}
              setPage={setUserPage}
            />
          </Card>
        );
      case 'agents':
        return (
          <div className="space-y-5">
            <div className="grid gap-4 sm:grid-cols-3">
              <MetricCard title="Total Agents" value={agents.total} icon={Truck} accent="sky" />
              <MetricCard title="Assigned Pickups" value={agentActivity.reduce((sum, item) => sum + item.active_count, 0)} icon={ClipboardList} accent="amber" />
              <MetricCard title="Completed Pickups" value={agentActivity.reduce((sum, item) => sum + item.completed_count, 0)} icon={CheckCircle2} accent="emerald" />
            </div>
            <Card title="Agent Verification and Activity" subtitle="Pickup activity is calculated from assigned collection records.">
              <AgentManagement agents={agents} activities={agentActivity} onToggle={toggleUserActive} onVerify={reviewAccount} currentUserId={user?.id} />
            </Card>
          </div>
        );
      case 'recyclers':
        return <div className="space-y-5">
          <Card title="Recycler Facilities" subtitle="Manage facility availability and review recycler accounts.">
            <RecyclerManagement recyclers={recyclers} onUpdate={toggleRecycler} onVerify={reviewAccount} />
          </Card>
          <Card title="Recycler Deliveries" subtitle="Review delivery records and track recycler processing status.">
            <RecyclerDeliveries deliveries={deliveries} onStatus={updateDeliveryStatus} />
          </Card>
        </div>;
      case 'pickups':
      case 'collections':
        return (
          <Card
            title={activeSection === 'pickups' ? 'Pickup Request Queue' : 'Collection Records'}
            subtitle={activeSection === 'pickups'
              ? 'Assign pending requests to active, verified collecting agents.'
              : 'Monitor collection progress and update verified-agent assignments.'}
            headerAction={
              <select
                value={activeSection === 'pickups' ? pickupStatus : collectionStatus}
                onChange={(event) => activeSection === 'pickups'
                  ? setPickupStatus(event.target.value)
                  : setCollectionStatus(event.target.value)}
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100"
              >
                {activeSection === 'pickups' && <option value="">All pickup requests</option>}
                <option value="PENDING">Pending</option>
                <option value="ASSIGNED">Assigned</option>
                <option value="IN_TRANSIT">In transit</option>
                <option value="COMPLETED">Completed</option>
                <option value="CANCELLED">Cancelled</option>
                <option value="REJECTED">Rejected</option>
              </select>
            }
          >
            <CollectionTable
              requests={collections}
              agents={agentDirectory}
              onAssign={assignPickup}
              onStatus={updateCollectionStatus}
            />
          </Card>
        );
      case 'categories':
        return <CategoryManagement categories={categories} onCreate={createCategory} onToggle={toggleCategory} />;
      case 'analyses':
        return <AnalysisHistoryPage />;
      case 'ai':
        return aiStatistics ? <AiStatistics statistics={aiStatistics} /> : <EmptyState>AI statistics are not available.</EmptyState>;
      case 'analytics':
        return analytics ? <AnalyticsCharts analytics={analytics} /> : <EmptyState>Recovery analytics are not available.</EmptyState>;
      case 'reports':
        return <ReportsSection overview={overview} onDownload={downloadReport} downloading={downloading} />;
      case 'settings':
        return <SettingsSection settings={systemSettings} />;
      default:
        return <EmptyState>This dashboard section is not available.</EmptyState>;
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 lg:flex">
      <aside className="hidden w-72 shrink-0 flex-col border-r border-slate-800 bg-slate-950 lg:fixed lg:inset-y-0 lg:flex">
        <div className="border-b border-slate-800 px-6 py-5">
          <p className="text-lg font-extrabold tracking-tight text-white">ReMatriX <span className="text-emerald-400">AI</span></p>
          <p className="mt-1 text-[10px] font-semibold uppercase tracking-[0.2em] text-slate-500">Administrator Console</p>
        </div>
        <nav className="flex-1 space-y-1 overflow-y-auto p-3" aria-label="Administrator navigation">
          {ADMIN_SECTIONS.map((section) => {
            const Icon = section.icon;
            const selected = activeSection === section.id;
            return (
              <button
                key={section.id}
                type="button"
                onClick={() => setActiveSection(section.id)}
                className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left text-sm font-medium transition ${
                  selected ? 'bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/20' : 'text-slate-400 hover:bg-slate-900 hover:text-slate-100'
                }`}
              >
                <Icon className="h-4 w-4 shrink-0" />
                <span>{section.label}</span>
              </button>
            );
          })}
        </nav>
        <div className="border-t border-slate-800 p-3">
          <p className="truncate px-3 pb-2 text-xs text-slate-500">{user?.email}</p>
          <button type="button" onClick={handleLogout} className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold text-rose-300 hover:bg-rose-500/10">
            <LogOut className="h-4 w-4" /> Logout
          </button>
        </div>
      </aside>

      <div className="min-w-0 flex-1 lg:pl-72">
        <div className="border-b border-slate-800 bg-slate-950 p-3 lg:hidden">
          <div className="mb-3 flex items-center justify-between">
            <p className="font-bold text-white">ReMatriX AI Admin</p>
            <button type="button" onClick={handleLogout} aria-label="Logout" className="rounded-lg p-2 text-rose-300"><LogOut className="h-4 w-4" /></button>
          </div>
          <nav className="flex gap-2 overflow-x-auto pb-1" aria-label="Administrator navigation">
            {ADMIN_SECTIONS.map((section) => {
              const Icon = section.icon;
              return (
                <button key={section.id} type="button" onClick={() => setActiveSection(section.id)} className={`flex shrink-0 items-center gap-2 rounded-lg px-3 py-2 text-xs ${activeSection === section.id ? 'bg-emerald-500 text-slate-950' : 'bg-slate-900 text-slate-300'}`}>
                  <Icon className="h-3.5 w-3.5" />{section.label}
                </button>
              );
            })}
          </nav>
        </div>

        <main className="mx-auto max-w-[1600px] space-y-6 p-4 sm:p-6 xl:p-8">
          <header className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-emerald-400">Administrator Workspace</p>
              <h1 className="mt-1 text-2xl font-bold text-white">{activeSectionLabel}</h1>
              <p className="mt-1 text-sm text-slate-400">Authenticated governance tools backed by current MongoDB records.</p>
            </div>
            <div className="hidden items-center gap-2 rounded-full border border-slate-800 bg-slate-900 px-3 py-1.5 text-xs text-slate-300 sm:flex">
              <ShieldCheck className="h-4 w-4 text-emerald-400" /> Administrator access
            </div>
          </header>

          {error && <AlertBanner tone="error" message={error} />}
          {notice && <AlertBanner tone="success" message={notice} />}
          {sectionContent()}
        </main>
      </div>
    </div>
  );
}
