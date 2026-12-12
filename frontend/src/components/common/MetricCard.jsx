import { ArrowDownRight, ArrowUpRight } from 'lucide-react';

export function MetricCard({
  title,
  value,
  subtitle,
  icon: Icon,
  trend,
  accent = 'emerald',
  variant = 'dark',
}) {
  const isLight = variant === 'light';

  const darkAccents = {
    emerald: 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20',
    sky: 'bg-sky-500/10 text-sky-400 border-sky-500/20',
    amber: 'bg-amber-500/10 text-amber-400 border-amber-500/20',
    violet: 'bg-violet-500/10 text-violet-400 border-violet-500/20',
  };

  const lightAccents = {
    emerald: 'bg-emerald-50 text-[#14532D] border-[#10B981]/30',
    sky: 'bg-sky-50 text-sky-700 border-sky-200',
    amber: 'bg-amber-50 text-amber-700 border-amber-200',
    violet: 'bg-violet-50 text-violet-700 border-violet-200',
  };

  const isPositiveTrend = typeof trend === 'number' && trend >= 0;
  const accentMap = isLight ? lightAccents : darkAccents;

  return (
    <div
      className={`rounded-2xl border p-5 ${
        isLight
          ? 'border-slate-200/90 bg-white shadow-sm shadow-slate-200/60'
          : 'border-slate-800 bg-slate-900/80 shadow-md shadow-slate-950/30'
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <p
            className={`text-xs font-semibold uppercase tracking-wider ${
              isLight ? 'text-slate-500' : 'text-slate-400'
            }`}
          >
            {title}
          </p>
          <p
            className={`mt-2 text-2xl font-extrabold tracking-tight ${
              isLight ? 'text-[#1F2937]' : 'text-slate-100'
            }`}
          >
            {value}
          </p>
        </div>
        {Icon && (
          <div className={`rounded-xl border p-2.5 ${accentMap[accent] || accentMap.emerald}`}>
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>

      {(subtitle || typeof trend === 'number') && (
        <div className="mt-3 flex items-center gap-2 text-xs">
          {typeof trend === 'number' && (
            <span
              className={`inline-flex items-center gap-0.5 font-medium ${
                isPositiveTrend ? 'text-[#10B981]' : 'text-rose-500'
              }`}
            >
              {isPositiveTrend ? (
                <ArrowUpRight className="h-3.5 w-3.5" />
              ) : (
                <ArrowDownRight className="h-3.5 w-3.5" />
              )}
              {Math.abs(trend)}%
            </span>
          )}
          {subtitle && <span className={isLight ? 'text-slate-500' : 'text-slate-400'}>{subtitle}</span>}
        </div>
      )}
    </div>
  );
}
