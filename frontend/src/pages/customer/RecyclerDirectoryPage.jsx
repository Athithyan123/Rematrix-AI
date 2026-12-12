import { useCallback, useEffect, useState } from 'react';
import {
  Building2,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Compass,
  Cpu,
  Info,
  Mail,
  MapPin,
  Navigation,
  PackageCheck,
  Phone,
  Send,
  ShieldCheck,
  Sparkles,
  Wrench,
  X,
} from 'lucide-react';
import { customerService } from '@/services/customerService';
import { recyclerService } from '@/services/recyclerService';
import { Card } from '@/components/common/Card';
import { Badge } from '@/components/common/Badge';
import { Button } from '@/components/common/Button';
import { AlertBanner } from '@/components/common/AlertBanner';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import {
  COMPONENT_CATEGORIES,
  DELIVERY_STATUS_META,
  EWASTE_CATEGORIES,
  RECOVERY_REQUIREMENTS,
  RECYCLING_SERVICES,
} from '@/utils/constants';
import { formatDateTime } from '@/utils/formatters';

export function RecyclerDirectoryPage() {
  const [activeTab, setActiveTab] = useState('directory'); // 'directory' | 'matching' | 'deliveries'

  // Directory filters & state
  const [recyclers, setRecyclers] = useState([]);
  const [search, setSearch] = useState('');
  const [locationFilter, setLocationFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [componentFilter, setComponentFilter] = useState('');
  const [serviceFilter, setServiceFilter] = useState('');
  const [page, setPage] = useState(1);
  const [meta, setMeta] = useState({ total: 0, total_pages: 1 });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Customer data for matching
  const [analyses, setAnalyses] = useState([]);
  const [collections, setCollections] = useState([]);
  const [deliveries, setDeliveries] = useState([]);
  const [loadingDeliveries, setLoadingDeliveries] = useState(false);

  // Matching form & results
  const [matchForm, setMatchForm] = useState({
    analysis_id: '',
    collection_request_id: '',
    component_categories: ['CPU', 'Circuit board'],
    ewaste_categories: ['Printed Circuit Boards (PCBs)'],
    service_location: '',
    recovery_requirement: 'Direct Component Reuse',
    required_services: [],
  });
  const [matchResult, setMatchResult] = useState(null);
  const [matchingLoading, setMatchingLoading] = useState(false);

  // Detail modal & Delivery dispatch modal
  const [selectedRecycler, setSelectedRecycler] = useState(null);
  const [dispatchTarget, setDispatchTarget] = useState(null);
  const [dispatchSuccess, setDispatchSuccess] = useState('');
  const [dispatchForm, setDispatchForm] = useState({
    batch_title: '',
    ewaste_category: EWASTE_CATEGORIES[0],
    component_categories: [],
    recovery_requirement: RECOVERY_REQUIREMENTS[0],
    quantity: 1,
    estimated_weight_kg: 1.5,
    pickup_address: '',
    service_location: '',
    notes: '',
    analysis_id: '',
    collection_request_id: '',
  });
  const [dispatchSubmitting, setDispatchSubmitting] = useState(false);

  const fetchRecyclers = useCallback(async () => {
    setLoading(true);
    try {
      const data = await recyclerService.listRecyclers({
        search: search.trim() || undefined,
        location: locationFilter.trim() || undefined,
        category: categoryFilter || undefined,
        component_category: componentFilter || undefined,
        service_type: serviceFilter || undefined,
        verified_only: true,
        page,
        page_size: 9,
      });
      setRecyclers(data?.items || []);
      setMeta({ total: data?.total || 0, total_pages: data?.total_pages || 1 });
      setError('');
    } catch (err) {
      setError(err.message || 'Failed to load verified recyclers from MongoDB.');
    } finally {
      setLoading(false);
    }
  }, [search, locationFilter, categoryFilter, componentFilter, serviceFilter, page]);

  const fetchCustomerContext = useCallback(async () => {
    try {
      const [analysesData, collectionsData, deliveriesData] = await Promise.all([
        customerService.listAnalyses().catch(() => []),
        customerService.listCollections().catch(() => []),
        recyclerService.listDeliveries().catch(() => []),
      ]);
      setAnalyses(Array.isArray(analysesData) ? analysesData : []);
      setCollections(Array.isArray(collectionsData) ? collectionsData : []);
      setDeliveries(Array.isArray(deliveriesData) ? deliveriesData : []);
    } catch {
      // Optional context lookups degrade safely
    }
  }, []);

  useEffect(() => {
    fetchRecyclers();
  }, [fetchRecyclers]);

  useEffect(() => {
    fetchCustomerContext();
  }, [fetchCustomerContext]);

  const reloadDeliveries = async () => {
    setLoadingDeliveries(true);
    try {
      const data = await recyclerService.listDeliveries();
      setDeliveries(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message || 'Unable to fetch recycling deliveries.');
    } finally {
      setLoadingDeliveries(false);
    }
  };

  const toggleMatchArray = (field, value) => {
    setMatchForm((prev) => {
      const exists = prev[field].includes(value);
      return {
        ...prev,
        [field]: exists ? prev[field].filter((v) => v !== value) : [...prev[field], value],
      };
    });
  };

  const handleRunMatching = async (e) => {
    e?.preventDefault();
    setMatchingLoading(true);
    setError('');
    try {
      const payload = {
        analysis_id: matchForm.analysis_id || undefined,
        collection_request_id: matchForm.collection_request_id || undefined,
        component_categories: matchForm.component_categories,
        ewaste_categories: matchForm.ewaste_categories,
        service_location: matchForm.service_location.trim() || undefined,
        recovery_requirement: matchForm.recovery_requirement || undefined,
        required_services: matchForm.required_services,
        limit: 12,
      };
      const res = await recyclerService.matchRecyclers(payload);
      setMatchResult(res);
    } catch (err) {
      setError(err.message || 'Recycler matching calculation failed.');
    } finally {
      setMatchingLoading(false);
    }
  };

  const openDispatchModal = (recycler, prefillContext = null) => {
    const matchedAnalysis = analyses.find((a) => a.analysis_id === (prefillContext?.analysis_id || matchForm.analysis_id));
    const matchedCollection = collections.find(
      (c) => c.id === (prefillContext?.collection_request_id || matchForm.collection_request_id)
    );
    setDispatchTarget(recycler);
    setDispatchSuccess('');
    setDispatchForm({
      batch_title:
        matchedAnalysis?.device_name ||
        matchedCollection?.device_name ||
        `E-Waste Recovery Batch for ${recycler.organization_name}`,
      ewaste_category:
        matchedCollection?.ewaste_category ||
        prefillContext?.matched_ewaste_categories?.[0] ||
        matchForm.ewaste_categories[0] ||
        recycler.accepted_categories?.[0] ||
        EWASTE_CATEGORIES[0],
      component_categories:
        prefillContext?.matched_component_categories?.length
          ? prefillContext.matched_component_categories
          : matchForm.component_categories,
      recovery_requirement: matchForm.recovery_requirement || RECOVERY_REQUIREMENTS[0],
      quantity: matchedCollection?.quantity || Math.max(1, matchedAnalysis?.component_count || 1),
      estimated_weight_kg: matchedCollection?.estimated_weight_kg || 1.5,
      pickup_address: matchedCollection?.pickup_address || '',
      service_location: matchForm.service_location || '',
      notes: '',
      analysis_id: matchedAnalysis?.analysis_id || '',
      collection_request_id: matchedCollection?.id || '',
    });
  };

  const handleDispatchSubmit = async (e) => {
    e.preventDefault();
    if (!dispatchTarget) return;
    setDispatchSubmitting(true);
    setError('');
    try {
      const created = await recyclerService.createDeliveryRequest({
        recycler_id: dispatchTarget.id,
        analysis_id: dispatchForm.analysis_id || undefined,
        collection_request_id: dispatchForm.collection_request_id || undefined,
        batch_title: dispatchForm.batch_title.trim(),
        ewaste_category: dispatchForm.ewaste_category,
        component_categories: dispatchForm.component_categories,
        recovery_requirement: dispatchForm.recovery_requirement,
        quantity: Number(dispatchForm.quantity) || 1,
        estimated_weight_kg: Number(dispatchForm.estimated_weight_kg) || 1.0,
        pickup_address: dispatchForm.pickup_address.trim(),
        service_location: dispatchForm.service_location.trim() || dispatchForm.pickup_address.trim(),
        notes: dispatchForm.notes.trim() || undefined,
      });
      setDispatchSuccess(
        `Delivery request routed to ${created.recycler_name} (${created.match_score ?? 0}% match score).`
      );
      setDispatchTarget(null);
      await reloadDeliveries();
      setActiveTab('deliveries');
    } catch (err) {
      setError(err.message || 'Failed to submit recycling delivery request.');
    } finally {
      setDispatchSubmitting(false);
    }
  };

  const handleCancelDelivery = async (deliveryId) => {
    try {
      await recyclerService.updateDeliveryStatus(deliveryId, {
        status: 'CANCELLED',
        status_notes: 'Cancelled by customer',
      });
      await reloadDeliveries();
    } catch (err) {
      setError(err.message || 'Unable to cancel delivery request.');
    }
  };

  return (
    <div className="space-y-6">
      {/* Header & Workspace Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-[#1F2937]">Recycler Directory &amp; Matching</h1>
          <p className="mt-1 text-sm text-slate-500">
            Connect recovered e-waste and identified components with verified recycling partners ({meta.total} active verified).
          </p>
        </div>

        <div className="inline-flex rounded-xl border border-slate-200 bg-white p-1 shadow-xs">
          {[
            { id: 'directory', label: 'Verified Directory', icon: Building2 },
            { id: 'matching', label: 'Smart Matching', icon: Compass },
            { id: 'deliveries', label: `My Deliveries (${deliveries.length})`, icon: PackageCheck },
          ].map((tab) => {
            const Icon = tab.icon;
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setActiveTab(tab.id)}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
                  active ? 'bg-[#14532D] text-white shadow-xs' : 'text-slate-600 hover:bg-slate-50'
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span>{tab.label}</span>
              </button>
            );
          })}
        </div>
      </div>

      <AlertBanner
        variant="light"
        tone="info"
        title="Verified Production Recyclers & Sample Disclosure"
        message="Production entries represent administrator-verified recycling organizations. Any development sample entries are explicitly tagged [Sample Demo] with placeholder addresses."
      />

      {error && <AlertBanner variant="light" tone="error" message={error} />}
      {dispatchSuccess && <AlertBanner variant="light" tone="success" message={dispatchSuccess} />}

      {/* TAB 1: SEARCH & FILTERABLE RECYCLER DIRECTORY */}
      {activeTab === 'directory' && (
        <div className="space-y-5">
          <Card variant="light">
            <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-5">
              <input
                type="search"
                value={search}
                onChange={(e) => {
                  setPage(1);
                  setSearch(e.target.value);
                }}
                placeholder="Search recycler name or contact..."
                className="rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
              />

              <input
                type="search"
                value={locationFilter}
                onChange={(e) => {
                  setPage(1);
                  setLocationFilter(e.target.value);
                }}
                placeholder="Filter by city / location..."
                className="rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
              />

              <select
                value={componentFilter}
                onChange={(e) => {
                  setPage(1);
                  setComponentFilter(e.target.value);
                }}
                className="rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
              >
                <option value="">All Component Categories</option>
                {COMPONENT_CATEGORIES.map((comp) => (
                  <option key={comp} value={comp}>
                    {comp}
                  </option>
                ))}
              </select>

              <select
                value={categoryFilter}
                onChange={(e) => {
                  setPage(1);
                  setCategoryFilter(e.target.value);
                }}
                className="rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
              >
                <option value="">All E-Waste Types</option>
                {EWASTE_CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>

              <select
                value={serviceFilter}
                onChange={(e) => {
                  setPage(1);
                  setServiceFilter(e.target.value);
                }}
                className="rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
              >
                <option value="">All Recycling Services</option>
                {RECYCLING_SERVICES.map((srv) => (
                  <option key={srv} value={srv}>
                    {srv}
                  </option>
                ))}
              </select>
            </div>
          </Card>

          {loading ? (
            <LoadingSpinner label="Querying verified recycler directory..." />
          ) : recyclers.length === 0 ? (
            <Card variant="light">
              <div className="py-12 text-center">
                <Building2 className="mx-auto h-10 w-10 text-slate-400" />
                <p className="mt-3 text-sm font-semibold text-[#1F2937]">No Verified Recyclers Found</p>
                <p className="mt-1 text-xs text-slate-500">
                  Adjust filters or wait for administrator approval of registered recycling facilities.
                </p>
              </div>
            </Card>
          ) : (
            <>
              <div className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
                {recyclers.map((rec) => (
                  <Card variant="light" key={rec.id} className="flex flex-col justify-between">
                    <div className="space-y-3">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <h3 className="text-base font-bold text-[#1F2937]">{rec.organization_name}</h3>
                          <p className="text-xs text-slate-500">Contact: {rec.contact_person}</p>
                        </div>
                        <div className="flex flex-col items-end gap-1">
                          <Badge variant="light" tone="success">
                            <ShieldCheck className="h-3 w-3" />
                            Verified
                          </Badge>
                          {rec.is_demonstration_data && (
                            <Badge variant="light" tone="warning">
                              Sample Demo
                            </Badge>
                          )}
                        </div>
                      </div>

                      {rec.capabilities_summary && (
                        <p className="text-xs leading-relaxed text-slate-600">{rec.capabilities_summary}</p>
                      )}

                      <div className="space-y-1.5 text-xs text-slate-600">
                        <p className="flex items-start gap-2">
                          <Navigation className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#10B981]" />
                          <span>
                            <strong>Service Area:</strong> {rec.service_location || rec.address}
                          </span>
                        </p>
                        <p className="flex items-start gap-2">
                          <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#10B981]" />
                          <span>{rec.address}</span>
                        </p>
                        <p className="flex items-center gap-2">
                          <Mail className="h-3.5 w-3.5 shrink-0 text-[#10B981]" />
                          <span>{rec.email}</span>
                        </p>
                        <p className="flex items-center gap-2">
                          <Phone className="h-3.5 w-3.5 shrink-0 text-[#10B981]" />
                          <span>{rec.mobile_number}</span>
                        </p>
                      </div>

                      <div>
                        <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                          Accepted E-Waste Types
                        </p>
                        <div className="flex flex-wrap gap-1.5">
                          {(rec.accepted_categories || []).map((cat) => (
                            <Badge key={cat} variant="light" tone="info">
                              {cat}
                            </Badge>
                          ))}
                        </div>
                      </div>

                      {(rec.accepted_component_categories || []).length > 0 && (
                        <div>
                          <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                            Component Capabilities
                          </p>
                          <div className="flex flex-wrap gap-1">
                            {rec.accepted_component_categories.map((comp) => (
                              <Badge key={comp} variant="light" tone="neutral">
                                {comp}
                              </Badge>
                            ))}
                          </div>
                        </div>
                      )}

                      {(rec.recycling_services || []).length > 0 && (
                        <div>
                          <p className="mb-1 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                            Available Services
                          </p>
                          <div className="flex flex-wrap gap-1">
                            {rec.recycling_services.map((srv) => (
                              <Badge key={srv} variant="light" tone="success">
                                {srv}
                              </Badge>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>

                    <div className="mt-4 flex flex-wrap gap-2 border-t border-slate-100 pt-3">
                      <Button
                        variant="brandOutline"
                        size="sm"
                        icon={Info}
                        onClick={() => setSelectedRecycler(rec)}
                      >
                        Details
                      </Button>
                      <Button
                        variant="brand"
                        size="sm"
                        icon={Send}
                        onClick={() => openDispatchModal(rec)}
                      >
                        Request Delivery
                      </Button>
                    </div>
                  </Card>
                ))}
              </div>

              {meta.total_pages > 1 && (
                <div className="flex items-center justify-end gap-2">
                  <Button
                    variant="brandOutline"
                    size="sm"
                    icon={ChevronLeft}
                    disabled={page <= 1}
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                  >
                    Prev
                  </Button>
                  <span className="text-xs font-medium text-slate-600">
                    Page {page} of {meta.total_pages}
                  </span>
                  <Button
                    variant="brandOutline"
                    size="sm"
                    iconRight={ChevronRight}
                    disabled={page >= meta.total_pages}
                    onClick={() => setPage((p) => p + 1)}
                  >
                    Next
                  </Button>
                </div>
              )}
            </>
          )}
        </div>
      )}

      {/* TAB 2: INTELLIGENT RECYCLER MATCHING SYSTEM */}
      {activeTab === 'matching' && (
        <div className="grid gap-6 lg:grid-cols-12">
          <Card
            variant="light"
            title="E-Waste Matching Criteria"
            subtitle="Score verified recyclers by component category, capabilities, service area & recovery goal"
            className="lg:col-span-5"
          >
            <form onSubmit={handleRunMatching} className="space-y-4">
              {analyses.length > 0 && (
                <div>
                  <label className="mb-1 block text-xs font-semibold text-[#1F2937]">
                    Link Analyzed Scan (Auto-loads detected components)
                  </label>
                  <select
                    value={matchForm.analysis_id}
                    onChange={(e) => setMatchForm((prev) => ({ ...prev, analysis_id: e.target.value }))}
                    className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
                  >
                    <option value="">Manual criteria only</option>
                    {analyses.map((a) => (
                      <option key={a.analysis_id} value={a.analysis_id}>
                        #{a.short_id} · {a.device_name} ({a.component_count} components)
                      </option>
                    ))}
                  </select>
                </div>
              )}

              {collections.length > 0 && (
                <div>
                  <label className="mb-1 block text-xs font-semibold text-[#1F2937]">
                    Link Pickup / Collection Request (Optional)
                  </label>
                  <select
                    value={matchForm.collection_request_id}
                    onChange={(e) =>
                      setMatchForm((prev) => ({ ...prev, collection_request_id: e.target.value }))
                    }
                    className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
                  >
                    <option value="">None</option>
                    {collections.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.device_name} · {c.ewaste_category}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <div>
                <label className="mb-1 block text-xs font-semibold text-[#1F2937]">
                  Target Service Location / City
                </label>
                <input
                  type="text"
                  value={matchForm.service_location}
                  onChange={(e) => setMatchForm((prev) => ({ ...prev, service_location: e.target.value }))}
                  placeholder="e.g., Bengaluru, Chennai, Regional..."
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-[#1F2937]">
                  Material Recovery Requirement
                </label>
                <select
                  value={matchForm.recovery_requirement}
                  onChange={(e) =>
                    setMatchForm((prev) => ({ ...prev, recovery_requirement: e.target.value }))
                  }
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
                >
                  {RECOVERY_REQUIREMENTS.map((req) => (
                    <option key={req} value={req}>
                      {req}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <span className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                  Component Categories ({matchForm.component_categories.length} selected)
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {COMPONENT_CATEGORIES.map((comp) => {
                    const active = matchForm.component_categories.includes(comp);
                    return (
                      <button
                        key={comp}
                        type="button"
                        onClick={() => toggleMatchArray('component_categories', comp)}
                        className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors ${
                          active
                            ? 'border-[#10B981] bg-emerald-50 text-[#14532D]'
                            : 'border-slate-200 bg-[#F8FAFC] text-slate-600'
                        }`}
                      >
                        {comp}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <span className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                  Accepted E-Waste Streams
                </span>
                <div className="flex flex-wrap gap-1.5">
                  {EWASTE_CATEGORIES.map((cat) => {
                    const active = matchForm.ewaste_categories.includes(cat);
                    return (
                      <button
                        key={cat}
                        type="button"
                        onClick={() => toggleMatchArray('ewaste_categories', cat)}
                        className={`rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors ${
                          active
                            ? 'border-[#10B981] bg-emerald-50 text-[#14532D]'
                            : 'border-slate-200 bg-[#F8FAFC] text-slate-600'
                        }`}
                      >
                        {cat}
                      </button>
                    );
                  })}
                </div>
              </div>

              <Button type="submit" variant="brand" icon={Sparkles} isLoading={matchingLoading} className="w-full">
                Find Matched Recyclers
              </Button>
            </form>
          </Card>

          <div className="space-y-4 lg:col-span-7">
            {!matchResult ? (
              <Card variant="light">
                <div className="py-16 text-center">
                  <Compass className="mx-auto h-10 w-10 text-slate-400" />
                  <p className="mt-3 text-sm font-semibold text-[#1F2937]">
                    Run Compatibility Matching
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    Select detected PCB components, service area, and recovery requirements on the left to rank verified recyclers.
                  </p>
                </div>
              </Card>
            ) : matchResult.matches.length === 0 ? (
              <Card variant="light">
                <div className="py-12 text-center">
                  <Building2 className="mx-auto h-10 w-10 text-slate-400" />
                  <p className="mt-3 text-sm font-semibold text-[#1F2937]">
                    No Verified Recyclers Evaluated
                  </p>
                  <p className="mt-1 text-xs text-slate-500">
                    No active verified recycling facilities exist in MongoDB yet. Administrators can approve applicants or seed sample demonstration data.
                  </p>
                </div>
              </Card>
            ) : (
              matchResult.matches.map((m, idx) => {
                const rec = m.recycler;
                const tierTone =
                  m.match_tier === 'Strong Match'
                    ? 'success'
                    : m.match_tier === 'Good Match'
                      ? 'info'
                      : 'warning';
                return (
                  <Card variant="light" key={rec.id}>
                    <div className="flex flex-wrap items-start justify-between gap-3">
                      <div>
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="inline-flex h-6 w-6 items-center justify-center rounded-full bg-[#14532D] text-xs font-bold text-white">
                            #{idx + 1}
                          </span>
                          <h3 className="text-base font-bold text-[#1F2937]">{rec.organization_name}</h3>
                          <Badge variant="light" tone={tierTone}>
                            {m.match_tier} · {m.match_score}%
                          </Badge>
                          {rec.is_demonstration_data && (
                            <Badge variant="light" tone="warning">Sample Demo</Badge>
                          )}
                        </div>
                        <p className="mt-1 text-xs text-slate-500">
                          Service Area: {rec.service_location || rec.address} · Contact: {rec.contact_person}
                        </p>
                      </div>

                      <Button
                        variant="brand"
                        size="sm"
                        icon={Send}
                        onClick={() => openDispatchModal(rec, m)}
                      >
                        Dispatch Delivery
                      </Button>
                    </div>

                    <div className="mt-4 grid gap-3 rounded-xl border border-slate-100 bg-[#F8FAFC] p-3 sm:grid-cols-3">
                      <div>
                        <p className="text-[11px] font-medium text-slate-500">Component &amp; Stream Fit</p>
                        <p className="text-sm font-bold text-[#1F2937]">
                          {m.score_breakdown.capability_score} / 45
                        </p>
                      </div>
                      <div>
                        <p className="text-[11px] font-medium text-slate-500">Services &amp; Recovery</p>
                        <p className="text-sm font-bold text-[#1F2937]">
                          {m.score_breakdown.service_score} / 30
                        </p>
                      </div>
                      <div>
                        <p className="text-[11px] font-medium text-slate-500">Location Proximity</p>
                        <p className="text-sm font-bold text-[#1F2937]">
                          {m.score_breakdown.location_score} / 25
                        </p>
                      </div>
                    </div>

                    <ul className="mt-3 space-y-1 text-xs text-slate-600">
                      {m.match_reasons.map((reason, rIdx) => (
                        <li key={rIdx} className="flex items-start gap-2">
                          <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#10B981]" />
                          <span>{reason}</span>
                        </li>
                      ))}
                    </ul>
                  </Card>
                );
              })
            )}
          </div>
        </div>
      )}

      {/* TAB 3: CUSTOMER DELIVERY REQUESTS & STATUS MONITOR */}
      {activeTab === 'deliveries' && (
        <Card
          variant="light"
          title="Recycling Delivery Requests"
          subtitle="Track e-waste deliveries dispatched to verified recycling partners"
        >
          {loadingDeliveries ? (
            <LoadingSpinner label="Refreshing deliveries..." />
          ) : deliveries.length === 0 ? (
            <div className="py-12 text-center">
              <PackageCheck className="mx-auto h-10 w-10 text-slate-400" />
              <p className="mt-3 text-sm font-semibold text-[#1F2937]">No Delivery Requests Yet</p>
              <p className="mt-1 text-xs text-slate-500">
                Use the Directory or Smart Matching tab to dispatch e-waste batches to a verified recycler.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {deliveries.map((del) => {
                const stMeta = DELIVERY_STATUS_META[del.status] || { label: del.status, tone: 'neutral' };
                const canCancel = del.status === 'PENDING' || del.status === 'MATCHED';
                return (
                  <div
                    key={del.id}
                    className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-[#F8FAFC] p-4"
                  >
                    <div className="space-y-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-bold text-[#1F2937]">{del.batch_title}</span>
                        <Badge variant="light" tone={stMeta.tone}>{stMeta.label}</Badge>
                        {del.match_score !== null && del.match_score !== undefined && (
                          <Badge variant="light" tone="info">{del.match_score}% Match</Badge>
                        )}
                      </div>
                      <p className="text-xs text-slate-600">
                        Recycler: <strong>{del.recycler_name}</strong> ({del.recycler_service_location || 'Verified Partner'}) ·{' '}
                        {del.quantity} unit(s) · {del.estimated_weight_kg} kg
                      </p>
                      <p className="text-xs text-slate-500">
                        Goal: {del.recovery_requirement} · Pickup: {del.pickup_address} · Created {formatDateTime(del.created_at)}
                      </p>
                      {del.status_notes && (
                        <p className="text-xs text-[#14532D]">{del.status_notes}</p>
                      )}
                    </div>

                    {canCancel && (
                      <Button
                        variant="brandOutline"
                        size="sm"
                        onClick={() => handleCancelDelivery(del.id)}
                      >
                        Cancel Request
                      </Button>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </Card>
      )}

      {/* RECYCLER DETAIL MODAL */}
      {selectedRecycler && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-xs">
          <div className="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-2xl border border-slate-200 bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="text-xl font-bold text-[#1F2937]">{selectedRecycler.organization_name}</h2>
                <p className="text-xs text-slate-500">Contact Person: {selectedRecycler.contact_person}</p>
              </div>
              <button
                type="button"
                onClick={() => setSelectedRecycler(null)}
                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="mt-4 space-y-3 text-sm text-slate-700">
              <div className="flex flex-wrap gap-2">
                <Badge variant="light" tone="success">Verification: {selectedRecycler.verification_status}</Badge>
                {selectedRecycler.is_demonstration_data && (
                  <Badge variant="light" tone="warning">Sample Demo Record</Badge>
                )}
                <Badge variant="light" tone="info">
                  Docs on file: {selectedRecycler.business_document_count || 0}
                </Badge>
              </div>

              {selectedRecycler.capabilities_summary && (
                <p className="rounded-xl bg-[#F8FAFC] p-3 text-xs text-slate-600">
                  {selectedRecycler.capabilities_summary}
                </p>
              )}

              <p className="text-xs"><strong>Service Location:</strong> {selectedRecycler.service_location}</p>
              <p className="text-xs"><strong>Facility Address:</strong> {selectedRecycler.address}</p>
              <p className="text-xs"><strong>Email:</strong> {selectedRecycler.email}</p>
              <p className="text-xs"><strong>Phone:</strong> {selectedRecycler.mobile_number}</p>

              <div>
                <p className="mb-1 text-xs font-semibold text-[#1F2937]">Accepted Component Categories</p>
                <div className="flex flex-wrap gap-1.5">
                  {(selectedRecycler.accepted_component_categories || []).map((c) => (
                    <Badge key={c} variant="light" tone="neutral">{c}</Badge>
                  ))}
                </div>
              </div>

              <div>
                <p className="mb-1 text-xs font-semibold text-[#1F2937]">Recycling Services</p>
                <div className="flex flex-wrap gap-1.5">
                  {(selectedRecycler.recycling_services || []).map((s) => (
                    <Badge key={s} variant="light" tone="success">{s}</Badge>
                  ))}
                </div>
              </div>
            </div>

            <div className="mt-6 flex justify-end gap-2">
              <Button variant="brandOutline" size="sm" onClick={() => setSelectedRecycler(null)}>
                Close
              </Button>
              <Button
                variant="brand"
                size="sm"
                icon={Send}
                onClick={() => {
                  const target = selectedRecycler;
                  setSelectedRecycler(null);
                  openDispatchModal(target);
                }}
              >
                Request Delivery
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* DISPATCH DELIVERY REQUEST MODAL */}
      {dispatchTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-xs">
          <div className="max-h-[90vh] w-full max-w-xl overflow-y-auto rounded-2xl border border-slate-200 bg-white p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="text-lg font-bold text-[#1F2937]">Dispatch Delivery Request</h2>
                <p className="text-xs text-slate-500">
                  Target Recycler: <strong>{dispatchTarget.organization_name}</strong> ({dispatchTarget.service_location})
                </p>
              </div>
              <button
                type="button"
                onClick={() => setDispatchTarget(null)}
                className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleDispatchSubmit} className="mt-4 space-y-3">
              <div>
                <label className="mb-1 block text-xs font-semibold text-[#1F2937]">Batch / Device Title</label>
                <input
                  type="text"
                  required
                  value={dispatchForm.batch_title}
                  onChange={(e) => setDispatchForm((p) => ({ ...p, batch_title: e.target.value }))}
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 text-sm text-[#1F2937] focus:border-[#10B981] focus:outline-none"
                />
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-[#1F2937]">E-Waste Category</label>
                  <select
                    value={dispatchForm.ewaste_category}
                    onChange={(e) => setDispatchForm((p) => ({ ...p, ewaste_category: e.target.value }))}
                    className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 text-sm text-[#1F2937]"
                  >
                    {EWASTE_CATEGORIES.map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="mb-1 block text-xs font-semibold text-[#1F2937]">Recovery Requirement</label>
                  <select
                    value={dispatchForm.recovery_requirement}
                    onChange={(e) => setDispatchForm((p) => ({ ...p, recovery_requirement: e.target.value }))}
                    className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 text-sm text-[#1F2937]"
                  >
                    {RECOVERY_REQUIREMENTS.map((r) => (
                      <option key={r} value={r}>{r}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label className="mb-1 block text-xs font-semibold text-[#1F2937]">Quantity (Units)</label>
                  <input
                    type="number"
                    min={1}
                    required
                    value={dispatchForm.quantity}
                    onChange={(e) => setDispatchForm((p) => ({ ...p, quantity: e.target.value }))}
                    className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 text-sm text-[#1F2937]"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-semibold text-[#1F2937]">Weight (kg)</label>
                  <input
                    type="number"
                    step="0.1"
                    min={0.1}
                    required
                    value={dispatchForm.estimated_weight_kg}
                    onChange={(e) => setDispatchForm((p) => ({ ...p, estimated_weight_kg: e.target.value }))}
                    className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 text-sm text-[#1F2937]"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-[#1F2937]">Pickup / Origin Address</label>
                <input
                  type="text"
                  required
                  minLength={4}
                  value={dispatchForm.pickup_address}
                  onChange={(e) => setDispatchForm((p) => ({ ...p, pickup_address: e.target.value }))}
                  placeholder="Street, city, facility pickup point..."
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 text-sm text-[#1F2937]"
                />
              </div>

              <div>
                <label className="mb-1 block text-xs font-semibold text-[#1F2937]">Handling / Sorting Notes</label>
                <textarea
                  rows={2}
                  value={dispatchForm.notes}
                  onChange={(e) => setDispatchForm((p) => ({ ...p, notes: e.target.value }))}
                  placeholder="ESD trays, hazardous capacitors present, target reuse components..."
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3 py-2 text-sm text-[#1F2937]"
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <Button type="button" variant="brandOutline" size="sm" onClick={() => setDispatchTarget(null)}>
                  Cancel
                </Button>
                <Button type="submit" variant="brand" size="sm" icon={Send} isLoading={dispatchSubmitting}>
                  Submit Delivery Request
                </Button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
