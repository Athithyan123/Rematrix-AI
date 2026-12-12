import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Calendar, MapPin, Package, Scale, Truck } from 'lucide-react';
import { customerService } from '@/services/customerService';
import { Card } from '@/components/common/Card';
import { Button } from '@/components/common/Button';
import { AlertBanner } from '@/components/common/AlertBanner';
import { EWASTE_CATEGORIES, ROUTES } from '@/utils/constants';

export function PickupRequestPage() {
  const navigate = useNavigate();
  const [analyses, setAnalyses] = useState([]);
  const [form, setForm] = useState({
    device_name: '',
    ewaste_category: EWASTE_CATEGORIES[0],
    quantity: 1,
    estimated_weight_kg: 1.5,
    pickup_address: '',
    preferred_pickup_date: '',
    scan_id: '',
    notes: '',
  });
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    customerService
      .listAnalyses()
      .then(setAnalyses)
      .catch(() => {});
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      await customerService.createCollection({
        device_name: form.device_name.trim(),
        ewaste_category: form.ewaste_category,
        quantity: Number(form.quantity),
        estimated_weight_kg: Number(form.estimated_weight_kg),
        pickup_address: form.pickup_address.trim(),
        preferred_pickup_date: form.preferred_pickup_date || null,
        scan_id: form.scan_id || null,
        notes: form.notes.trim() || null,
      });
      navigate(ROUTES.CUSTOMER_COLLECTIONS);
    } catch (err) {
      setError(err.message || 'Unable to submit pickup request.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#1F2937]">Request E-Waste Pickup</h1>
        <p className="mt-1 text-sm text-slate-500">
          Schedule a collection pickup for your retired circuit boards and electronic hardware.
        </p>
      </div>

      {error && <AlertBanner variant="light" tone="error" message={error} />}

      <Card
        variant="light"
        title="Pickup Dispatch Form"
        subtitle="Persists directly to MongoDB for collecting agent assignment"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="pickup-device" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                Device / Hardware Name
              </label>
              <div className="relative">
                <Package className="pointer-events-none absolute top-3 left-3.5 h-4 w-4 text-slate-400" />
                <input
                  id="pickup-device"
                  type="text"
                  required
                  value={form.device_name}
                  onChange={(e) => setForm({ ...form, device_name: e.target.value })}
                  placeholder="e.g., Dell Precision Workstation Motherboards"
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] py-2.5 pr-3.5 pl-10 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label htmlFor="pickup-category" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                E-Waste Category
              </label>
              <select
                id="pickup-category"
                value={form.ewaste_category}
                onChange={(e) => setForm({ ...form, ewaste_category: e.target.value })}
                className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
              >
                {EWASTE_CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div>
              <label htmlFor="pickup-qty" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                Quantity (Units)
              </label>
              <input
                id="pickup-qty"
                type="number"
                min={1}
                required
                value={form.quantity}
                onChange={(e) => setForm({ ...form, quantity: e.target.value })}
                className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
              />
            </div>

            <div>
              <label htmlFor="pickup-weight" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                Estimated Weight (kg)
              </label>
              <div className="relative">
                <Scale className="pointer-events-none absolute top-3 left-3.5 h-4 w-4 text-slate-400" />
                <input
                  id="pickup-weight"
                  type="number"
                  step="0.1"
                  min={0.1}
                  required
                  value={form.estimated_weight_kg}
                  onChange={(e) => setForm({ ...form, estimated_weight_kg: e.target.value })}
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] py-2.5 pr-3.5 pl-10 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label htmlFor="pickup-date" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                Preferred Pickup Date
              </label>
              <div className="relative">
                <Calendar className="pointer-events-none absolute top-3 left-3.5 h-4 w-4 text-slate-400" />
                <input
                  id="pickup-date"
                  type="date"
                  value={form.preferred_pickup_date}
                  onChange={(e) => setForm({ ...form, preferred_pickup_date: e.target.value })}
                  className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] py-2.5 pr-3.5 pl-10 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
                />
              </div>
            </div>
          </div>

          {analyses.length > 0 && (
            <div>
              <label htmlFor="pickup-scan" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
                Link Existing PCB Analysis (Optional)
              </label>
              <select
                id="pickup-scan"
                value={form.scan_id}
                onChange={(e) => setForm({ ...form, scan_id: e.target.value })}
                className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
              >
                <option value="">None (general pickup)</option>
                {analyses.map((a) => (
                  <option key={a.analysis_id} value={a.analysis_id}>
                    #{a.short_id} — {a.device_name} ({a.component_count} components)
                  </option>
                ))}
              </select>
            </div>
          )}

          <div>
            <label htmlFor="pickup-address" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
              Pickup Address
            </label>
            <div className="relative">
              <MapPin className="pointer-events-none absolute top-3 left-3.5 h-4 w-4 text-slate-400" />
              <textarea
                id="pickup-address"
                rows={2}
                required
                value={form.pickup_address}
                onChange={(e) => setForm({ ...form, pickup_address: e.target.value })}
                placeholder="Street address, building/floor, and landmark"
                className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] py-2.5 pr-3.5 pl-10 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label htmlFor="pickup-notes" className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
              Handling Notes (Optional)
            </label>
            <textarea
              id="pickup-notes"
              rows={2}
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              placeholder="Any fragile boards, gate pass requirements, or pickup time preferences"
              className="w-full rounded-xl border border-slate-200 bg-[#F8FAFC] px-3.5 py-2.5 text-sm text-[#1F2937] focus:border-[#10B981] focus:bg-white focus:outline-none"
            />
          </div>

          <Button type="submit" variant="brand" size="lg" icon={Truck} isLoading={submitting}>
            Submit Pickup Request
          </Button>
        </form>
      </Card>
    </div>
  );
}
