import { Loader2 } from 'lucide-react';

const VARIANT_CLASSES = {
  primary: 'bg-[#10B981] text-slate-950 hover:bg-emerald-400 focus:ring-[#10B981]/50 font-semibold',
  brand:
    'bg-[#14532D] text-white hover:bg-[#166534] shadow-sm shadow-[#14532D]/20 focus:ring-[#10B981]/50 font-semibold',
  brandOutline:
    'bg-white text-[#14532D] border border-[#14532D]/25 hover:border-[#10B981] hover:bg-emerald-50/70 focus:ring-[#10B981]/40 font-semibold',
  white:
    'bg-white text-[#14532D] hover:bg-emerald-50 shadow-sm focus:ring-white/60 font-semibold',
  secondary: 'bg-slate-800 text-slate-100 hover:bg-slate-700 border border-slate-700 focus:ring-slate-500/40',
  outline: 'bg-transparent text-slate-200 border border-slate-700 hover:bg-slate-800/70 focus:ring-slate-500/40',
  danger: 'bg-rose-600 text-white hover:bg-rose-500 focus:ring-rose-500/50',
};

const SIZE_CLASSES = {
  sm: 'px-3.5 py-1.5 text-xs gap-1.5',
  md: 'px-4 py-2 text-sm gap-2',
  lg: 'px-6 py-3 text-sm sm:text-base gap-2',
};

export function Button({
  children,
  variant = 'primary',
  size = 'md',
  isLoading = false,
  disabled = false,
  icon: Icon,
  iconRight: IconRight,
  className = '',
  type = 'button',
  ...props
}) {
  return (
    <button
      type={type}
      disabled={disabled || isLoading}
      className={`inline-flex items-center justify-center rounded-xl transition-all duration-200 focus:outline-none focus:ring-2 active:scale-[0.99] disabled:cursor-not-allowed disabled:opacity-50 ${
        VARIANT_CLASSES[variant] || VARIANT_CLASSES.primary
      } ${SIZE_CLASSES[size] || SIZE_CLASSES.md} ${className}`}
      {...props}
    >
      {isLoading ? (
        <Loader2 className="h-4 w-4 animate-spin" />
      ) : Icon ? (
        <Icon className="h-4 w-4 shrink-0" />
      ) : null}
      <span>{children}</span>
      {!isLoading && IconRight ? <IconRight className="h-4 w-4 shrink-0" /> : null}
    </button>
  );
}
