const DARK_TONE_CLASSES = {
  success: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300',
  warning: 'border-amber-500/30 bg-amber-500/10 text-amber-300',
  danger: 'border-rose-500/30 bg-rose-500/10 text-rose-300',
  info: 'border-sky-500/30 bg-sky-500/10 text-sky-300',
  neutral: 'border-slate-700 bg-slate-800 text-slate-300',
};

const LIGHT_TONE_CLASSES = {
  success: 'border-emerald-200 bg-emerald-50 text-[#14532D]',
  warning: 'border-amber-200 bg-amber-50 text-amber-800',
  danger: 'border-rose-200 bg-rose-50 text-rose-700',
  info: 'border-sky-200 bg-sky-50 text-sky-700',
  neutral: 'border-slate-200 bg-slate-100 text-slate-700',
};

export function Badge({ children, tone = 'neutral', variant = 'dark', className = '' }) {
  const palette = variant === 'light' ? LIGHT_TONE_CLASSES : DARK_TONE_CLASSES;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${
        palette[tone] || palette.neutral
      } ${className}`}
    >
      {children}
    </span>
  );
}
