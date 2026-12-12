import { AlertCircle, CheckCircle2, Info, TriangleAlert } from 'lucide-react';

const DARK_BANNER_STYLES = {
  info: {
    wrapper: 'border-sky-500/30 bg-sky-500/10 text-sky-200',
    icon: Info,
  },
  success: {
    wrapper: 'border-emerald-500/30 bg-emerald-500/10 text-emerald-200',
    icon: CheckCircle2,
  },
  warning: {
    wrapper: 'border-amber-500/30 bg-amber-500/10 text-amber-200',
    icon: TriangleAlert,
  },
  error: {
    wrapper: 'border-rose-500/30 bg-rose-500/10 text-rose-200',
    icon: AlertCircle,
  },
};

const LIGHT_BANNER_STYLES = {
  info: {
    wrapper: 'border-sky-300 bg-sky-50 text-sky-900',
    icon: Info,
  },
  success: {
    wrapper: 'border-emerald-300 bg-emerald-50 text-[#14532D]',
    icon: CheckCircle2,
  },
  warning: {
    wrapper: 'border-amber-300 bg-amber-50 text-amber-950',
    icon: TriangleAlert,
  },
  error: {
    wrapper: 'border-rose-300 bg-rose-50 text-rose-900',
    icon: AlertCircle,
  },
};

export function AlertBanner({ tone = 'info', variant = 'dark', title, message, className = '' }) {
  const palette = variant === 'light' ? LIGHT_BANNER_STYLES : DARK_BANNER_STYLES;
  const config = palette[tone] || palette.info;
  const Icon = config.icon;

  return (
    <div className={`flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${config.wrapper} ${className}`}>
      <Icon className="mt-0.5 h-4 w-4 shrink-0" />
      <div>
        {title && <p className="font-semibold">{title}</p>}
        {message && <p className="text-xs opacity-90">{message}</p>}
      </div>
    </div>
  );
}
