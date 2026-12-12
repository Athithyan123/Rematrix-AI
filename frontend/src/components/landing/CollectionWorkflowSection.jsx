import { Building2, Factory, Truck } from 'lucide-react';
import { SectionWrapper } from '@/components/common/SectionWrapper';
import { CircularWorkflowIllustration } from '@/components/illustrations/CircularWorkflowIllustration';

const STAKEHOLDER_TRACKS = [
  {
    icon: Building2,
    role: 'E-Waste Generators & Labs',
    summary:
      'Submit retired hardware batches, schedule pickups, and receive transparent component-level valuation reports.',
  },
  {
    icon: Truck,
    role: 'Collecting Agents',
    summary:
      'Manage pickup queues, scan batch identifiers on-site, and optimize collection routing into regional sorting hubs.',
  },
  {
    icon: Factory,
    role: 'Certified Recyclers & Refurbishers',
    summary:
      'Receive pre-graded PCB manifests matched to their processing specialty—reusable ICs or precious-metal smelting.',
  },
];

export function CollectionWorkflowSection() {
  return (
    <SectionWrapper
      id="workflow"
      eyebrow="E-Waste Collection Workflow"
      title="Connected Reverse Logistics from Pickup to Certified Recovery"
      subtitle="AI component intelligence is only as impactful as the collection network behind it. ReMatriX AI coordinates every stakeholder in the recovery chain."
      surface="white"
    >
      <CircularWorkflowIllustration />

      <div className="mt-8 grid gap-6 md:grid-cols-3">
        {STAKEHOLDER_TRACKS.map((track) => {
          const Icon = track.icon;
          return (
            <div
              key={track.role}
              className="rounded-2xl border border-slate-200/90 bg-[#F8FAFC] p-6 transition-all hover:border-[#10B981]/50 hover:bg-white hover:shadow-md"
            >
              <div className="flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-100 text-[#14532D]">
                  <Icon className="h-5 w-5" />
                </span>
                <h3 className="text-base font-bold text-[#1F2937]">{track.role}</h3>
              </div>
              <p className="mt-3 text-sm leading-relaxed text-slate-600">{track.summary}</p>
            </div>
          );
        })}
      </div>
    </SectionWrapper>
  );
}
