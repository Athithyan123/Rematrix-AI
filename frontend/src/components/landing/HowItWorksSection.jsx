import { Camera, Cpu, Recycle, Sparkles } from 'lucide-react';
import { SectionWrapper } from '@/components/common/SectionWrapper';

const STEPS = [
  {
    step: '01',
    icon: Camera,
    title: 'Capture & Upload PCB Scan',
    description:
      'Collection agents or lab technicians upload top-down circuit board photos or batch manifests through the web workspace.',
  },
  {
    step: '02',
    icon: Cpu,
    title: 'Detect & Inspect Components',
    description:
      'OpenCV normalizes lighting while YOLO detects every component ROI and PyTorch evaluates surface burns, corrosion, and pin wear.',
  },
  {
    step: '03',
    icon: Sparkles,
    title: 'Score Reusability with XAI',
    description:
      'Scikit-learn computes a 0–100 reusability score paired with SHAP & LIME explanations and estimated secondary-market value.',
  },
  {
    step: '04',
    icon: Recycle,
    title: 'Optimize & Match Recyclers',
    description:
      'The recovery optimizer orders desoldering steps and routes reusable parts or residual scrap to matched downstream partners.',
  },
];

export function HowItWorksSection() {
  return (
    <SectionWrapper
      id="how-it-works"
      eyebrow="How It Works"
      title="From Discarded Board to Actionable Recovery Plan in Four Steps"
      subtitle="Designed for effortless adoption across electronics labs, refurbishment workshops, and municipal e-waste facilities."
      surface="white"
    >
      <div className="relative grid gap-8 md:grid-cols-2 lg:grid-cols-4">
        {/* Desktop horizontal connector line */}
        <div
          className="pointer-events-none absolute top-11 right-16 left-16 hidden h-0.5 bg-gradient-to-r from-[#10B981]/20 via-[#10B981] to-[#14532D]/30 lg:block"
          aria-hidden="true"
        />

        {STEPS.map((item) => {
          const Icon = item.icon;
          return (
            <div key={item.step} className="relative flex flex-col items-start rounded-2xl border border-slate-200/80 bg-[#F8FAFC] p-6 transition-all duration-300 hover:border-[#10B981]/50 hover:bg-white hover:shadow-md">
              <div className="relative z-10 flex items-center gap-3">
                <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#14532D] text-white shadow-md shadow-[#14532D]/20">
                  <Icon className="h-5 w-5" />
                </div>
                <span className="rounded-full bg-emerald-50 px-3 py-1 font-mono text-xs font-bold text-[#14532D] ring-1 ring-[#10B981]/30">
                  Step {item.step}
                </span>
              </div>

              <h3 className="mt-5 text-lg font-bold text-[#1F2937]">{item.title}</h3>
              <p className="mt-2.5 text-sm leading-relaxed text-slate-600">{item.description}</p>
            </div>
          );
        })}
      </div>
    </SectionWrapper>
  );
}
