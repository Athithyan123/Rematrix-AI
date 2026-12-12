/**
 * Reusable SaaS feature card with hover elevation, category pill, and Lucide icon.
 */
export function FeatureCard({ icon: Icon, title, description, tag, highlight }) {
  return (
    <article className="group relative flex flex-col justify-between rounded-2xl border border-slate-200/90 bg-white p-6 shadow-sm transition-all duration-300 hover:-translate-y-1.5 hover:border-[#10B981]/60 hover:shadow-xl hover:shadow-emerald-950/5">
      <div>
        <div className="flex items-start justify-between gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-emerald-50 text-[#14532D] ring-1 ring-[#10B981]/25 transition-colors duration-300 group-hover:bg-[#14532D] group-hover:text-white">
            {Icon && <Icon className="h-6 w-6" />}
          </div>
          {tag && (
            <span className="rounded-full bg-[#F8FAFC] px-2.5 py-1 text-[11px] font-semibold text-slate-600 ring-1 ring-slate-200">
              {tag}
            </span>
          )}
        </div>

        <h3 className="mt-5 text-lg font-bold tracking-tight text-[#1F2937] transition-colors group-hover:text-[#14532D]">
          {title}
        </h3>
        <p className="mt-2.5 text-sm leading-relaxed text-slate-600">{description}</p>
      </div>

      {highlight && (
        <div className="mt-5 flex items-center gap-2 border-t border-slate-100 pt-4 text-xs font-medium text-[#14532D]">
          <span className="h-1.5 w-1.5 rounded-full bg-[#10B981]" />
          <span>{highlight}</span>
        </div>
      )}
    </article>
  );
}
