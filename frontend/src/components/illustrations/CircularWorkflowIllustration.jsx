import { ArrowRight, CheckCircle2, Cpu, Factory, Recycle, Truck } from 'lucide-react';

const WORKFLOW_NODES = [
  {
    step: 'Stage 01',
    title: 'E-Waste Intake & Pickup',
    detail: 'Generators log retired boards; collecting agents capture batch metadata and route pickups.',
    icon: Truck,
    badge: 'Agent Dispatch',
  },
  {
    step: 'Stage 02',
    title: 'AI Vision & Grading',
    detail: 'YOLO + PyTorch inspect every IC, capacitor, and MOSFET for thermal wear and reuse potential.',
    icon: Cpu,
    badge: 'SHAP / LIME XAI',
  },
  {
    step: 'Stage 03',
    title: 'Value & Sequence Plan',
    detail: 'Optimization engine ranks desoldering steps by net salvage value per extraction minute.',
    icon: CheckCircle2,
    badge: 'ROI Optimizer',
  },
  {
    step: 'Stage 04',
    title: 'Recycler & Reuse Matching',
    detail: 'Reusable chips route to refurbishers while non-viable boards match certified material recyclers.',
    icon: Factory,
    badge: 'Zero Landfill',
  },
];

/**
 * Clean visual logistics + AI decision workflow diagram for the Collection Workflow section.
 */
export function CircularWorkflowIllustration() {
  return (
    <div className="rounded-3xl border border-slate-200 bg-white p-6 shadow-lg shadow-slate-200/50 sm:p-8">
      <div className="mb-6 flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-50 text-[#14532D]">
            <Recycle className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-bold text-[#1F2937]">Closed-Loop Recovery Pipeline</p>
            <p className="text-xs text-slate-500">End-to-end tracking from collection agent to certified recycler</p>
          </div>
        </div>
        <span className="rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-[#14532D] ring-1 ring-[#10B981]/30">
          Chain-of-Custody Verified
        </span>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {WORKFLOW_NODES.map((node, idx) => {
          const Icon = node.icon;
          return (
            <div key={node.step} className="relative flex flex-col justify-between rounded-2xl border border-slate-200/80 bg-[#F8FAFC] p-5 transition-all hover:border-[#10B981]/60 hover:bg-white hover:shadow-md">
              <div>
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-semibold text-[#14532D]">{node.step}</span>
                  <span className="rounded-full bg-white px-2.5 py-0.5 text-[11px] font-medium text-slate-600 ring-1 ring-slate-200">
                    {node.badge}
                  </span>
                </div>

                <div className="mt-4 flex h-11 w-11 items-center justify-center rounded-xl bg-[#14532D] text-white">
                  <Icon className="h-5 w-5" />
                </div>

                <h3 className="mt-4 text-base font-bold text-[#1F2937]">{node.title}</h3>
                <p className="mt-2 text-xs leading-relaxed text-slate-600">{node.detail}</p>
              </div>

              {idx < WORKFLOW_NODES.length - 1 && (
                <div className="mt-4 hidden items-center justify-end text-[#10B981] lg:flex">
                  <ArrowRight className="h-4 w-4" />
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
