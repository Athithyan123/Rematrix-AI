import { Cpu, Leaf, ShieldCheck, Sparkles } from 'lucide-react';

/**
 * Commercial SaaS hero visual combining an interactive PCB inspection canvas,
 * animated AI scanning beam, bounding-box component detections, and recovery value preview.
 */
export function HeroPcbIllustration() {
  return (
    <div className="relative mx-auto w-full max-w-xl">
      {/* Soft ambient emerald glow */}
      <div
        className="pointer-events-none absolute -inset-4 rounded-3xl bg-gradient-to-tr from-[#10B981]/20 via-emerald-200/20 to-[#14532D]/15 blur-2xl"
        aria-hidden="true"
      />

      {/* Main SaaS UI Mockup Card */}
      <div className="relative overflow-hidden rounded-3xl border border-slate-200/90 bg-white p-5 shadow-2xl shadow-[#14532D]/10 sm:p-6">
        {/* Window Header */}
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <div className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-[#14532D] text-white">
              <Cpu className="h-4 w-4" />
            </span>
            <div>
              <p className="text-xs font-bold text-[#1F2937]">Live PCB Vision Pipeline</p>
              <p className="font-mono text-[11px] text-slate-500">YOLO + PyTorch + SHAP Inference</p>
            </div>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-emerald-50 px-2.5 py-1 text-[11px] font-semibold text-[#14532D] ring-1 ring-[#10B981]/30">
            <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-[#10B981]" />
            96.2% Confidence
          </span>
        </div>

        {/* Stylized SVG Printed Circuit Board + Bounding Boxes */}
        <div className="relative mt-4 overflow-hidden rounded-2xl border border-[#14532D]/20 bg-gradient-to-br from-[#0f3d21] via-[#14532D] to-[#0a2916] p-4">
          {/* Animated AI scan sweep */}
          <div
            className="animate-scan-beam pointer-events-none absolute inset-x-0 top-0 h-12 bg-gradient-to-b from-transparent via-[#10B981]/25 to-transparent"
            aria-hidden="true"
          />

          <svg
            viewBox="0 0 460 250"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            className="h-auto w-full"
            role="img"
            aria-label="AI component detection overlay on printed circuit board"
          >
            {/* Copper PCB trace grid */}
            <g stroke="#10B981" strokeOpacity="0.22" strokeWidth="1.5">
              <path d="M24 44H110L135 69H220" />
              <path d="M24 88H84L104 108H178" />
              <path d="M265 65H355L380 90H436" />
              <path d="M265 130H325L350 155H436" />
              <path d="M90 186H210L235 161H305" />
              <path d="M165 215H395" />
              <circle cx="24" cy="44" r="3" fill="#10B981" fillOpacity="0.4" />
              <circle cx="436" cy="90" r="3" fill="#10B981" fillOpacity="0.4" />
              <circle cx="436" cy="155" r="3" fill="#10B981" fillOpacity="0.4" />
            </g>

            {/* MCU / IC Package */}
            <rect x="138" y="66" width="110" height="86" rx="8" fill="#0F172A" stroke="#34D399" strokeWidth="2" />
            <rect x="155" y="83" width="76" height="52" rx="4" fill="#1E293B" />
            <text x="193" y="106" textAnchor="middle" fill="#F8FAFC" fontSize="11" fontFamily="monospace" fontWeight="700">
              STM32F4
            </text>
            <text x="193" y="122" textAnchor="middle" fill="#34D399" fontSize="9" fontFamily="monospace">
              MCU · LQFP
            </text>
            {/* Bounding Box Label 1 */}
            <rect x="132" y="45" width="118" height="18" rx="4" fill="#10B981" />
            <text x="138" y="57" fill="#052e16" fontSize="9.5" fontFamily="monospace" fontWeight="700">
              IC 0.96 · REUSE 92%
            </text>

            {/* Electrolytic Capacitor */}
            <circle cx="332" cy="86" r="28" fill="#0F172A" stroke="#34D399" strokeWidth="2" />
            <circle cx="332" cy="86" r="18" fill="#1E293B" stroke="#94A3B8" strokeWidth="1" strokeDasharray="3 3" />
            <rect x="292" y="34" width="108" height="18" rx="4" fill="#34D399" />
            <text x="298" y="46" fill="#052e16" fontSize="9.5" fontFamily="monospace" fontWeight="700">
              CAP 0.92 · REFURB
            </text>

            {/* Power MOSFET */}
            <rect x="315" y="160" width="74" height="44" rx="6" fill="#0F172A" stroke="#F59E0B" strokeWidth="2" />
            <rect x="332" y="148" width="40" height="12" rx="2" fill="#94A3B8" />
            <rect x="308" y="210" width="112" height="18" rx="4" fill="#F59E0B" />
            <text x="314" y="222" fill="#1F2937" fontSize="9.5" fontFamily="monospace" fontWeight="700">
              MOSFET · RECYCLE
            </text>

            {/* Inductor Coil */}
            <rect x="44" y="124" width="60" height="50" rx="8" fill="#0F172A" stroke="#10B981" strokeWidth="1.8" />
            <circle cx="74" cy="149" r="14" stroke="#10B981" strokeWidth="2" strokeDasharray="4 2" />
          </svg>
        </div>

        {/* Bottom Diagnostic Summary Strip */}
        <div className="mt-4 grid grid-cols-3 gap-3">
          <div className="rounded-xl border border-slate-100 bg-[#F8FAFC] p-3">
            <p className="text-[11px] font-medium text-slate-500">Reusability Grade</p>
            <p className="mt-1 text-lg font-bold text-[#14532D]">88 / 100</p>
            <p className="text-[11px] font-medium text-[#10B981]">Direct Reuse</p>
          </div>
          <div className="rounded-xl border border-slate-100 bg-[#F8FAFC] p-3">
            <p className="text-[11px] font-medium text-slate-500">Recovery Value</p>
            <p className="mt-1 text-lg font-bold text-[#1F2937]">$18.40</p>
            <p className="text-[11px] font-medium text-slate-500">Per Board Est.</p>
          </div>
          <div className="rounded-xl border border-slate-100 bg-[#F8FAFC] p-3">
            <p className="text-[11px] font-medium text-slate-500">XAI Driver</p>
            <p className="mt-1 text-sm font-bold text-[#1F2937]">Pin Integrity</p>
            <p className="text-[11px] font-medium text-[#10B981]">SHAP +0.28</p>
          </div>
        </div>
      </div>

      {/* Floating Circular Impact Pill */}
      <div className="animate-float-slow absolute -bottom-4 -left-3 hidden items-center gap-2.5 rounded-2xl border border-emerald-200 bg-white px-4 py-2.5 shadow-xl sm:flex">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-50 text-[#10B981]">
          <Leaf className="h-4 w-4" />
        </span>
        <div>
          <p className="text-xs font-bold text-[#1F2937]">Circular Match Ready</p>
          <p className="text-[11px] text-slate-500">3 Verified Recyclers Nearby</p>
        </div>
      </div>

      {/* Floating XAI Pill */}
      <div className="animate-float-slow absolute -top-4 -right-2 hidden items-center gap-2 rounded-2xl border border-[#14532D]/15 bg-[#14532D] px-3.5 py-2 text-white shadow-xl sm:flex">
        <Sparkles className="h-4 w-4 text-[#10B981]" />
        <span className="text-xs font-semibold">Explainable AI Verified</span>
        <ShieldCheck className="h-4 w-4 text-emerald-300" />
      </div>
    </div>
  );
}
