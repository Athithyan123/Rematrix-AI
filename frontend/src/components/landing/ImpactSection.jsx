import { Leaf, Recycle, ShieldAlert, TrendingUp } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { SectionWrapper } from '@/components/common/SectionWrapper';

const IMPACT_METRICS = [
  {
    icon: Recycle,
    value: 'Up to 68%',
    label: 'Component Reuse Potential',
    detail: 'Functional ICs, inductors & connectors diverted before bulk shredding',
  },
  {
    icon: ShieldAlert,
    value: 'Zero-Leak',
    label: 'Toxic Heavy-Metal Routing',
    detail: 'Lead solder, brominated resins & capacitors routed to certified handlers',
  },
  {
    icon: Leaf,
    value: '3.4x',
    label: 'Embodied Carbon Preservation',
    detail: 'Reusing intact silicon avoids energy-intensive wafer fabrication',
  },
  {
    icon: TrendingUp,
    value: '+42%',
    label: 'Recovery Margin Lift',
    detail: 'Prioritized desoldering sequences target highest-value board areas first',
  },
];

const CIRCULAR_OUTCOMES = [
  { stream: 'Direct Reuse', share: 44 },
  { stream: 'Refurbish', share: 28 },
  { stream: 'Precious Metal', share: 22 },
  { stream: 'Safe Disposal', share: 6 },
];

export function ImpactSection() {
  return (
    <SectionWrapper
      id="impact"
      eyebrow="Sustainability Impact"
      title="Measurable Environmental & Circular Economy Outcomes"
      subtitle="Extending semiconductor lifespans drastically reduces mining demand, toxic landfill leachate, and scope-3 electronics manufacturing emissions."
      surface="forest"
    >
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="grid gap-5 sm:grid-cols-2 lg:col-span-7">
          {IMPACT_METRICS.map((metric) => {
            const Icon = metric.icon;
            return (
              <div
                key={metric.label}
                className="rounded-2xl border border-white/15 bg-white/10 p-6 backdrop-blur-sm transition-transform duration-300 hover:-translate-y-1"
              >
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#10B981]/20 text-[#10B981]">
                  <Icon className="h-5 w-5" />
                </div>
                <p className="mt-4 text-3xl font-extrabold tracking-tight text-white">{metric.value}</p>
                <p className="mt-1 text-sm font-semibold text-emerald-200">{metric.label}</p>
                <p className="mt-2 text-xs leading-relaxed text-emerald-100/80">{metric.detail}</p>
              </div>
            );
          })}
        </div>

        <div className="flex flex-col justify-between rounded-3xl border border-white/15 bg-[#0f3d21] p-6 shadow-xl lg:col-span-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-[#10B981]">
              Target Circular Disposition Mix
            </p>
            <h3 className="mt-1 text-lg font-bold text-white">Component Recovery Allocation (%)</h3>
            <p className="mt-1 text-xs text-emerald-100/75">
              Illustrative recovery target across evaluated mixed-PCB e-waste batches
            </p>
          </div>

          <div className="mt-6 h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={CIRCULAR_OUTCOMES} margin={{ top: 8, right: 12, left: -18, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.12)" />
                <XAxis dataKey="stream" stroke="#A7F3D0" fontSize={11} tickLine={false} />
                <YAxis stroke="#A7F3D0" fontSize={11} tickLine={false} unit="%" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#14532D',
                    borderColor: '#10B981',
                    borderRadius: '0.75rem',
                    color: '#FFFFFF',
                  }}
                />
                <Bar dataKey="share" name="Batch Share (%)" fill="#10B981" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-4 rounded-xl border border-[#10B981]/30 bg-[#10B981]/10 px-4 py-3 text-xs text-emerald-100">
            Aligned with UN SDG 12 (Responsible Consumption &amp; Production) and closed-loop electronics stewardship.
          </div>
        </div>
      </div>
    </SectionWrapper>
  );
}
