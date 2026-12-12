import { Link } from 'react-router-dom';
import { ArrowRight, CheckCircle2, Sparkles } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { HeroPcbIllustration } from '@/components/illustrations/HeroPcbIllustration';
import { ROUTES } from '@/utils/constants';

const TRUST_HIGHLIGHTS = [
  'YOLO + OpenCV PCB Vision',
  'SHAP & LIME Explainability',
  'Automated Recycler Matching',
];

export function HeroSection() {
  return (
    <section className="relative overflow-hidden bg-gradient-to-b from-emerald-50/75 via-[#F8FAFC] to-[#F8FAFC] pt-14 pb-20 sm:pt-20 sm:pb-28">
      {/* Subtle geometric background grid */}
      <div
        className="pointer-events-none absolute inset-0 opacity-40"
        style={{
          backgroundImage:
            'radial-gradient(circle at 1px 1px, rgba(20, 83, 45, 0.12) 1px, transparent 0)',
          backgroundSize: '28px 28px',
        }}
        aria-hidden="true"
      />

      <div className="relative mx-auto grid max-w-7xl items-center gap-14 px-4 sm:px-6 lg:grid-cols-12 lg:gap-10 lg:px-8">
        <div className="animate-fade-up lg:col-span-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-[#10B981]/35 bg-white px-3.5 py-1.5 text-xs font-semibold text-[#14532D] shadow-sm">
            <Sparkles className="h-3.5 w-3.5 text-[#10B981]" />
            <span>AI-Powered Circular Electronics Platform</span>
          </div>

          <h1 className="mt-6 text-4xl font-extrabold tracking-tight text-[#1F2937] sm:text-5xl lg:text-[3.25rem] lg:leading-[1.12]">
            Give Electronic Waste a <span className="text-[#14532D]">Second Life</span> with{' '}
            <span className="bg-gradient-to-r from-[#14532D] to-[#10B981] bg-clip-text text-transparent">AI.</span>
          </h1>

          <p className="mt-5 max-w-2xl text-base leading-relaxed text-slate-600 sm:text-lg">
            An intelligent platform that identifies electronic components, assesses reusability, estimates recovery value
            and connects e-waste collection with recycling opportunities.
          </p>

          <div className="mt-8 flex flex-wrap items-center gap-4">
            <Link to={ROUTES.DASHBOARD}>
              <Button variant="brand" size="lg" iconRight={ArrowRight}>
                Get Started
              </Button>
            </Link>
            <a href="#features">
              <Button variant="brandOutline" size="lg">
                Explore Features
              </Button>
            </a>
          </div>

          <ul className="mt-9 flex flex-wrap gap-x-6 gap-y-2.5 text-xs font-medium text-slate-600 sm:text-sm">
            {TRUST_HIGHLIGHTS.map((item) => (
              <li key={item} className="inline-flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 shrink-0 text-[#10B981]" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="lg:col-span-6">
          <HeroPcbIllustration />
        </div>
      </div>
    </section>
  );
}
