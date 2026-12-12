import { BrainCircuit, Compass, LineChart, ScanSearch } from 'lucide-react';
import { SectionWrapper } from '@/components/common/SectionWrapper';

const OBJECTIVES = [
  {
    number: '01',
    icon: ScanSearch,
    title: 'Precision Component Identification',
    description:
      'Automate detection and classification of ICs, capacitors, MOSFETs, inductors, and connectors from high-glare PCB imagery.',
  },
  {
    number: '02',
    icon: LineChart,
    title: 'Data-Driven Reusability Scoring',
    description:
      'Quantify remaining operational viability (0–100) by combining surface defect probability, pin integrity, and thermal stress indicators.',
  },
  {
    number: '03',
    icon: BrainCircuit,
    title: 'Explainable AI Accountability',
    description:
      'Generate transparent SHAP and LIME feature attributions so technicians understand why each part is graded for reuse, refurbishment, or recycling.',
  },
  {
    number: '04',
    icon: Compass,
    title: 'Optimized Recovery & Logistics',
    description:
      'Sequence desoldering operations for maximum economic yield per minute while coordinating collecting agents with verified recyclers.',
  },
];

export function ObjectivesSection() {
  return (
    <SectionWrapper
      id="objectives"
      eyebrow="Project Objectives"
      title="Engineered Around Measurable Sustainability & AI Rigor"
      subtitle="Every module in ReMatriX AI addresses a concrete technical and operational bottleneck in modern electronics recovery."
      surface="default"
    >
      <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-4">
        {OBJECTIVES.map((obj) => {
          const Icon = obj.icon;
          return (
            <div
              key={obj.number}
              className="group rounded-2xl border border-slate-200/90 bg-white p-6 shadow-sm transition-all duration-300 hover:-translate-y-1 hover:border-[#10B981]/60 hover:shadow-lg"
            >
              <div className="flex items-center justify-between">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-50 text-[#14532D] ring-1 ring-[#10B981]/25 transition-colors group-hover:bg-[#14532D] group-hover:text-white">
                  <Icon className="h-5 w-5" />
                </div>
                <span className="font-mono text-sm font-bold text-[#10B981]">{obj.number}</span>
              </div>
              <h3 className="mt-5 text-base font-bold text-[#1F2937]">{obj.title}</h3>
              <p className="mt-2.5 text-sm leading-relaxed text-slate-600">{obj.description}</p>
            </div>
          );
        })}
      </div>
    </SectionWrapper>
  );
}
