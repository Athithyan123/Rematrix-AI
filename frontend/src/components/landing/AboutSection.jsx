import { Check, Cpu, Globe2, Layers, X } from 'lucide-react';
import { SectionWrapper } from '@/components/common/SectionWrapper';

const COMPARISON_ROWS = [
  {
    aspect: 'Component Inspection',
    traditional: 'Manual visual sorting or destructive bulk shredding',
    rematrix: 'Automated YOLO + PyTorch component-level diagnosis',
  },
  {
    aspect: 'Reusability Decisions',
    traditional: 'Opaque heuristics without defect traceability',
    rematrix: 'Scikit-learn scoring backed by SHAP & LIME explanations',
  },
  {
    aspect: 'Economic Yield',
    traditional: 'Recovered only as low-margin scrap copper & alloys',
    rematrix: 'High-value ICs & MOSFETs prioritized for direct reuse',
  },
  {
    aspect: 'Collection Routing',
    traditional: 'Fragmented pickups with poor recycler matching',
    rematrix: 'Coordinated agents matched to certified recyclers',
  },
];

export function AboutSection() {
  return (
    <SectionWrapper
      id="about"
      eyebrow="About ReMatriX AI"
      title="Turning Retired Circuit Boards into Verified Circular Value"
      subtitle="Global electronic waste exceeds tens of millions of tonnes annually, yet functional microcontrollers, power electronics, and passive components are routinely crushed before their remaining useful life is evaluated."
      surface="white"
      align="left"
    >
      <div className="grid items-start gap-10 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-5">
          <div className="rounded-2xl border border-slate-200 bg-[#F8FAFC] p-6">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#14532D] text-white">
                <Cpu className="h-5 w-5" />
              </div>
              <h3 className="text-lg font-bold text-[#1F2937]">Component-First Intelligence</h3>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slate-600">
              ReMatriX AI evaluates printed circuit boards at the individual component level—combining computer
              vision localization, thermal defect detection, and economic valuation before any board enters a shredder.
            </p>
          </div>

          <div className="rounded-2xl border border-slate-200 bg-[#F8FAFC] p-6">
            <div className="flex items-center gap-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#10B981]/15 text-[#14532D]">
                <Globe2 className="h-5 w-5" />
              </div>
              <h3 className="text-lg font-bold text-[#1F2937]">Bridging Labs, Agents &amp; Recyclers</h3>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-slate-600">
              Beyond AI diagnostics, the platform links e-waste generators, field collecting agents, refurbishers, and
              certified material recyclers inside one traceable sustainability ecosystem.
            </p>
          </div>
        </div>

        <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-md shadow-slate-200/50 sm:p-8 lg:col-span-7">
          <div className="mb-5 flex items-center justify-between border-b border-slate-100 pb-4">
            <div className="flex items-center gap-2.5">
              <Layers className="h-5 w-5 text-[#14532D]" />
              <h3 className="text-base font-bold text-[#1F2937]">Why Component-Level AI Matters</h3>
            </div>
            <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-[#14532D]">
              Traditional vs. ReMatriX AI
            </span>
          </div>

          <div className="space-y-4">
            {COMPARISON_ROWS.map((row) => (
              <div
                key={row.aspect}
                className="grid gap-3 rounded-2xl border border-slate-100 bg-[#F8FAFC] p-4 sm:grid-cols-12 sm:items-center"
              >
                <div className="text-xs font-bold uppercase tracking-wider text-slate-500 sm:col-span-3">
                  {row.aspect}
                </div>
                <div className="flex items-start gap-2 text-xs text-slate-500 sm:col-span-4">
                  <X className="mt-0.5 h-4 w-4 shrink-0 text-rose-500" />
                  <span>{row.traditional}</span>
                </div>
                <div className="flex items-start gap-2 text-xs font-semibold text-[#14532D] sm:col-span-5">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-[#10B981]" />
                  <span>{row.rematrix}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </SectionWrapper>
  );
}
