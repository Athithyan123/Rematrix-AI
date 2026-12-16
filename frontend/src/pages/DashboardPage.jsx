import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Bell,
  CheckCircle2,
  ClipboardList,
  Clock,
  Cpu,
  IndianRupee,
  ExternalLink,
  Layers,
  Recycle,
  Truck,
  UploadCloud,
  User,
} from 'lucide-react';
import { customerService } from '@/services/customerService';
import { MetricCard } from '@/components/common/MetricCard';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { DataTable } from '@/components/common/DataTable';
import { AlertBanner } from '@/components/common/AlertBanner';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { MonthlyAnalysisChart } from '@/components/charts/customer/MonthlyAnalysisChart';
import { ComponentCategoryChart } from '@/components/charts/customer/ComponentCategoryChart';
import { ReusabilityDonutChart } from '@/components/charts/customer/ReusabilityDonutChart';
import { RecommendationDistChart } from '@/components/charts/customer/RecommendationDistChart';
import { ROUTES } from '@/utils/constants';
import { formatCurrency, formatDateTime } from '@/utils/formatters';

export function DashboardPage() {
  const [dashboard, setDashboard] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const fetchDashboard = useCallback(async () => {
    try {
      const data = await customerService.getDashboard();
      setDashboard(data);
      setError('');
    } catch (err) {
      setError(err.message || 'Failed to load customer dashboard from FastAPI.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboard();
  }, [fetchDashboard]);

  const handleMarkNotificationRead = async (id) => {
    try {
      await customerService.markNotificationRead(id);
      await fetchDashboard();
    } catch {
      // ignore transient error
    }
  };

  if (loading) {
    return <LoadingSpinner label="Loading your ReMatriX AI customer dashboard..." />;
  }

  const summary = dashboard?.summary || {
    total_analyses: 0,
    total_components_identified: 0,
    reusable_components: 0,
    pending_pickup_requests: 0,
    completed_collections: 0,
    estimated_recovery_value_usd: 0,
  };

  const charts = dashboard?.charts || {
    monthly_analysis_activity: [],
    component_category_distribution: [],
    reusability_distribution: [],
    recovery_recommendation_distribution: [],
  };

  const recentAnalyses = dashboard?.recent_analyses || [];
  const recentCollections = dashboard?.recent_collection_requests || [];
  const notifications = dashboard?.recent_notifications || [];
  const profile = dashboard?.profile;

  const activityColumns = [
    {
      key: 'short_id',
      label: 'Analysis ID',
      render: (row) => <span className="font-mono text-xs font-semibold text-[#14532D]">#{row.short_id}</span>,
    },
    { key: 'device_name', label: 'Device Name' },
    {
      key: 'component_count',
      label: 'Component Count',
      render: (row) => <span className="font-semibold">{row.component_count}</span>,
    },
    {
      key: 'reusability_status',
      label: 'Reusability Status',
      render: (row) => (
        <Badge variant="light" tone={row.reusability_status.includes('Reusable') ? 'success' : 'info'}>
          {row.reusability_status}
        </Badge>
      ),
    },
    {
      key: 'date',
      label: 'Date',
      render: (row) => <span className="text-xs text-slate-500">{formatDateTime(row.date)}</span>,
    },
    {
      key: 'status',
      label: 'Status',
      render: (row) => (
        <Badge variant="light" tone={row.status === 'ANALYZED' ? 'success' : 'warning'}>
          {row.status}
        </Badge>
      ),
    },
    {
      key: 'actions',
      label: 'View Details',
      render: (row) => (
        <Link
          to={`${ROUTES.CUSTOMER_ANALYSIS}?scanId=${row.analysis_id}`}
          className="inline-flex items-center gap-1 text-xs font-semibold text-[#14532D] hover:text-[#10B981]"
        >
          <span>View Details</span>
          <ExternalLink className="h-3.5 w-3.5" />
        </Link>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      {/* Header & Quick Actions */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-[#1F2937]">
            Welcome back{profile?.full_name ? `, ${profile.full_name}` : ''}
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Track your PCB analyses, identified components, estimated recovery value, and pickup requests.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <Link to={ROUTES.CUSTOMER_UPLOAD}>
            <Button variant="brandOutline" icon={UploadCloud}>
              Upload E-Waste Image
            </Button>
          </Link>
          <Link to={ROUTES.CUSTOMER_PICKUP}>
            <Button variant="brand" icon={Truck}>
              Request E-Waste Pickup
            </Button>
          </Link>
        </div>
      </div>

      {error && <AlertBanner variant="light" tone="error" title="Unable to fetch dashboard" message={error} />}

      {summary.total_analyses > 0 && (
        <AlertBanner
          variant="light"
          tone="info"
          title="Visual detection only"
          message="Component detections and heuristic reusability or recovery estimates do not verify electrical function or prove reusability. Bench testing is required."
        />
      )}

      {/* 6 Summary KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <MetricCard
          variant="light"
          title="Total Analyses"
          value={summary.total_analyses}
          subtitle="Uploaded PCB inspections"
          icon={Layers}
          accent="sky"
        />
        <MetricCard
          variant="light"
          title="Total Components Identified"
          value={summary.total_components_identified}
          subtitle="YOLO + OpenCV detections"
          icon={Cpu}
          accent="emerald"
        />
        <MetricCard
          variant="light"
          title="Reusable Components"
          value={summary.reusable_components}
          subtitle="Trained-model classifications only"
          icon={Recycle}
          accent="emerald"
        />
        <MetricCard
          variant="light"
          title="Pending Pickup Requests"
          value={summary.pending_pickup_requests}
          subtitle="Awaiting collection or in transit"
          icon={Clock}
          accent="amber"
        />
        <MetricCard
          variant="light"
          title="Completed Collections"
          value={summary.completed_collections}
          subtitle="Delivered to verified recyclers"
          icon={CheckCircle2}
          accent="violet"
        />
        <MetricCard
          variant="light"
          title="Estimated Recovery Value"
          value={formatCurrency(summary.estimated_recovery_value_usd)}
          subtitle="Projected salvage valuation"
          icon={IndianRupee}
          accent="amber"
        />
      </div>

      {/* 4 Recharts Analytics Visualizations */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card
          variant="light"
          title="Monthly Analysis Activity"
          subtitle="Your PCB inspection frequency over time"
        >
          <MonthlyAnalysisChart data={charts.monthly_analysis_activity} />
        </Card>

        <Card
          variant="light"
          title="Component Category Distribution"
          subtitle="Breakdown of detected electronic component types"
        >
          <ComponentCategoryChart data={charts.component_category_distribution} />
        </Card>

        <Card
          variant="light"
          title="Reusability Distribution"
          subtitle="Trained-model classifications only; heuristic estimates are excluded"
        >
          <ReusabilityDonutChart data={charts.reusability_distribution} />
        </Card>

        <Card
          variant="light"
          title="Recovery Recommendation Distribution"
          subtitle="Recorded trained-model classifications only"
        >
          <RecommendationDistChart data={charts.recovery_recommendation_distribution} />
        </Card>
      </div>

      {/* Recent Activity Table */}
      <Card
        variant="light"
        title="Recent Analysis Activity"
        subtitle="Latest PCB scans processed under your customer account"
        headerAction={
          <Link to={ROUTES.CUSTOMER_HISTORY}>
            <Button variant="brandOutline" size="sm">
              Full History
            </Button>
          </Link>
        }
      >
        <DataTable
          variant="light"
          columns={activityColumns}
          data={recentAnalyses}
          emptyMessage="No PCB analyses yet. Click 'Upload E-Waste Image' above to run your first AI inspection."
        />
      </Card>

      {/* Bottom Row: Recent Collection Requests, Recent Notifications, Profile Info */}
      <div className="grid gap-6 lg:grid-cols-3">
        <Card
          variant="light"
          title="Recent Collection Requests"
          subtitle="Latest e-waste pickup bookings"
          headerAction={
            <Link to={ROUTES.CUSTOMER_COLLECTIONS} className="text-xs font-semibold text-[#14532D] hover:underline">
              View All
            </Link>
          }
        >
          {recentCollections.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-200 bg-[#F8FAFC] p-6 text-center text-xs text-slate-500">
              <ClipboardList className="mx-auto mb-2 h-6 w-6 text-slate-400" />
              No pickup requests yet. Submit one to schedule collection.
            </div>
          ) : (
            <ul className="space-y-3">
              {recentCollections.map((req) => (
                <li
                  key={req.id}
                  className="flex items-start justify-between gap-3 rounded-xl border border-slate-100 bg-[#F8FAFC] p-3 text-xs"
                >
                  <div>
                    <p className="font-semibold text-[#1F2937]">{req.device_name}</p>
                    <p className="mt-0.5 text-slate-500">
                      {req.ewaste_category} · Qty {req.quantity}
                    </p>
                  </div>
                  <Badge
                    variant="light"
                    tone={
                      req.status === 'COMPLETED'
                        ? 'success'
                        : req.status === 'CANCELLED'
                          ? 'danger'
                          : 'warning'
                    }
                  >
                    {req.status}
                  </Badge>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card
          variant="light"
          title="Recent Notifications"
          subtitle="Live updates from AI analysis & pickups"
        >
          {notifications.length === 0 ? (
            <div className="rounded-xl border border-dashed border-slate-200 bg-[#F8FAFC] p-6 text-center text-xs text-slate-500">
              <Bell className="mx-auto mb-2 h-6 w-6 text-slate-400" />
              You have no notifications yet.
            </div>
          ) : (
            <ul className="space-y-3">
              {notifications.slice(0, 5).map((note) => (
                <li
                  key={note.id}
                  className={`rounded-xl border p-3 text-xs ${
                    note.is_read
                      ? 'border-slate-100 bg-[#F8FAFC] text-slate-600'
                      : 'border-[#10B981]/40 bg-emerald-50/60 text-[#1F2937]'
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <p className="font-semibold">{note.title}</p>
                    {!note.is_read && (
                      <button
                        type="button"
                        onClick={() => handleMarkNotificationRead(note.id)}
                        className="shrink-0 font-semibold text-[#14532D] hover:underline"
                      >
                        Mark read
                      </button>
                    )}
                  </div>
                  <p className="mt-1 text-slate-500">{note.message}</p>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card
          variant="light"
          title="Profile Information"
          subtitle="Your verified customer account"
          headerAction={
            <Link to={ROUTES.PROFILE} className="text-xs font-semibold text-[#14532D] hover:underline">
              Edit Profile
            </Link>
          }
        >
          {profile ? (
            <div className="space-y-3 text-xs">
              <div className="flex items-center gap-3 rounded-xl border border-slate-100 bg-[#F8FAFC] p-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#14532D] text-white">
                  <User className="h-5 w-5" />
                </div>
                <div className="min-w-0">
                  <p className="truncate text-sm font-bold text-[#1F2937]">{profile.full_name}</p>
                  <p className="truncate text-slate-500">{profile.email}</p>
                </div>
              </div>

              <div className="grid grid-cols-2 gap-2 rounded-xl border border-slate-100 bg-[#F8FAFC] p-3">
                <div>
                  <p className="text-slate-400">Mobile</p>
                  <p className="mt-0.5 font-medium text-[#1F2937]">{profile.mobile_number}</p>
                </div>
                <div>
                  <p className="text-slate-400">Status</p>
                  <Badge variant="light" tone="success" className="mt-0.5">
                    {profile.verification_status}
                  </Badge>
                </div>
              </div>

              <p className="text-[11px] text-slate-400">
                Member since {formatDateTime(profile.created_at)}
              </p>
            </div>
          ) : (
            <p className="text-xs text-slate-500">Profile unavailable.</p>
          )}
        </Card>
      </div>
    </div>
  );
}
