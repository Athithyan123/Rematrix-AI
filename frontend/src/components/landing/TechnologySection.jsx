import { useState } from 'react';
import { BrainCircuit, CheckCircle2, Cpu, Database, Eye } from 'lucide-react';
import { SectionWrapper } from '@/components/common/SectionWrapper';

const TECH_TABS = [
  {
    id: 'vision',
    label: 'Computer Vision',
    icon: Eye,
    headline: 'OpenCV Preprocessing + YOLO Localization + PyTorch Defect CNN',
    description:
      'High-reflectivity solder masks and surface glare are normalized using CLAHE in LAB color space before Ultralytics YOLO localizes components and a PyTorch classifier evaluates burns, solder stress, and lead oxidation.',
    stack: ['OpenCV', 'Ultralytics YOLO', 'PyTorch', 'LAB / CLAHE Normalization'],
    codePreview: `{
  "component": "STM32F407VGT6",
  "yolo_confidence": 0.96,
  "surface_condition": "INTACT",
  "defect_probability": 0.08
}`,
  },
  {
    id: 'reusability',
    label: 'Reusability ML',
    icon: Cpu,
    headline: 'Scikit-learn Multi-Feature Viability & Economic Yield Engine',
    description:
      'Extracted visual features, pin integrity scores, and component category value priors feed a Scikit-learn ensemble predicting reusability probability (0–100) and sorting items into Direct Reuse, Refurbish, or Material Recycle.',
    stack: ['Scikit-learn', 'Feature Engineering', 'Value-per-Minute Optimizer', 'ROI Scoring'],
    codePreview: `{
  "reusability_score": 91.4,
  "disposition": "DIRECT_REUSE",
  "estimated_value_usd": 8.50,
  "extraction_priority": 1
}`,
  },
  {
    id: 'xai',
    label: 'Explainable AI',
    icon: BrainCircuit,
    headline: 'Transparent SHAP & LIME Decision Attributions',
    description:
      'Every component grade includes SHAP feature impacts and LIME local decision rules, giving electronics engineers and quality auditors clear visibility into why a part was approved for reuse or routed to recycling.',
    stack: ['SHAP TreeExplainer', 'LIME Tabular', 'Auditable Rationale', 'Technician Trust'],
    codePreview: `{
  "shap_top_drivers": [
    { "feature": "Pin Integrity Index", "impact": "+0.28" },
    { "feature": "Thermal Burn Score", "impact": "-0.06" }
  ]
}`,
  },
  {
    id: 'platform',
    label: 'Cloud & Data Stack',
    icon: Database,
    headline: 'FastAPI Microservice Architecture + MongoDB + React',
    description:
      'A decoupled async REST backend powered by FastAPI, PyMongo Async, Pydantic validation, and JWT authentication persists telemetry in MongoDB collections while streaming analytics to a responsive React + Recharts frontend.',
    stack: ['FastAPI', 'MongoDB', 'PyMongo Async', 'React + Tailwind CSS'],
    codePreview: `POST /api/analysis/{image_id} -> 200 OK
Persisted: analyses,
           detected_components,
           reusability_predictions,
           ai_recommendations`,
  },
];

export function TechnologySection() {
  const [activeId, setActiveId] = useState('vision');
  const activeTab = TECH_TABS.find((tab) => tab.id === activeId) || TECH_TABS[0];

  return (
    <SectionWrapper
      id="technology"
      eyebrow="AI Technology Stack"
      title="Modular Machine Learning Built for Explainability & Scale"
      subtitle="Inspect how our decoupled computer vision, tabular ML, and XAI layers collaborate inside every ReMatriX scan."
      surface="default"
    >
      {/* Interactive Tab Switcher */}
      <div className="mb-8 flex flex-wrap justify-center gap-2.5">
        {TECH_TABS.map((tab) => {
          const Icon = tab.icon;
          const isActive = tab.id === activeId;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveId(tab.id)}
              className={`inline-flex items-center gap-2 rounded-xl border px-4 py-2.5 text-sm font-semibold transition-all ${
                isActive
                  ? 'border-[#14532D] bg-[#14532D] text-white shadow-md shadow-[#14532D]/15'
                  : 'border-slate-200 bg-white text-[#1F2937] hover:border-[#10B981]/60 hover:bg-emerald-50/50'
              }`}
            >
              <Icon className={`h-4 w-4 ${isActive ? 'text-[#10B981]' : 'text-[#14532D]'}`} />
              <span>{tab.label}</span>
            </button>
          );
        })}
      </div>

      {/* Active Technology Detail Card */}
      <div className="grid items-center gap-8 rounded-3xl border border-slate-200 bg-white p-6 shadow-lg shadow-slate-200/50 sm:p-10 lg:grid-cols-12">
        <div className="space-y-5 lg:col-span-7">
          <span className="inline-flex items-center gap-2 rounded-full bg-emerald-50 px-3 py-1 text-xs font-semibold text-[#14532D]">
            <span className="h-1.5 w-1.5 rounded-full bg-[#10B981]" />
            {activeTab.label} Module
          </span>

          <h3 className="text-2xl font-bold tracking-tight text-[#1F2937]">{activeTab.headline}</h3>
          <p className="text-sm leading-relaxed text-slate-600 sm:text-base">{activeTab.description}</p>

          <div className="grid gap-2.5 pt-2 sm:grid-cols-2">
            {activeTab.stack.map((tech) => (
              <div
                key={tech}
                className="flex items-center gap-2 rounded-xl border border-slate-100 bg-[#F8FAFC] px-3.5 py-2.5 text-xs font-semibold text-[#1F2937]"
              >
                <CheckCircle2 className="h-4 w-4 shrink-0 text-[#10B981]" />
                <span>{tech}</span>
              </div>
            ))}
          </div>
        </div>

        <div className="lg:col-span-5">
          <div className="overflow-hidden rounded-2xl border border-[#14532D]/20 bg-[#0d2f1a] shadow-inner">
            <div className="flex items-center justify-between border-b border-white/10 px-4 py-2.5">
              <div className="flex items-center gap-1.5">
                <span className="h-2.5 w-2.5 rounded-full bg-rose-400/80" />
                <span className="h-2.5 w-2.5 rounded-full bg-amber-400/80" />
                <span className="h-2.5 w-2.5 rounded-full bg-[#10B981]" />
              </div>
              <span className="font-mono text-[11px] text-emerald-200/80">ai_engine · output</span>
            </div>
            <pre className="overflow-x-auto p-5 font-mono text-xs leading-relaxed text-emerald-200">
              {activeTab.codePreview}
            </pre>
          </div>
        </div>
      </div>
    </SectionWrapper>
  );
}
