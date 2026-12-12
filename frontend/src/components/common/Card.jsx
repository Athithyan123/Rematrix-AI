export function Card({
  title,
  subtitle,
  headerAction,
  children,
  variant = 'dark',
  className = '',
}) {
  const isLight = variant === 'light';
  const containerStyles = isLight
    ? 'border-slate-200/90 bg-white shadow-sm shadow-slate-200/60'
    : 'border-slate-800 bg-slate-900/80 shadow-lg shadow-slate-950/30 backdrop-blur-sm';

  const headerBorder = isLight ? 'border-slate-100' : 'border-slate-800/80';
  const titleColor = isLight ? 'text-[#1F2937]' : 'text-slate-100';
  const subtitleColor = isLight ? 'text-slate-500' : 'text-slate-400';

  return (
    <section className={`rounded-2xl border ${containerStyles} ${className}`}>
      {(title || subtitle || headerAction) && (
        <header className={`flex flex-wrap items-center justify-between gap-3 border-b ${headerBorder} px-5 py-4`}>
          <div>
            {title && <h3 className={`text-sm font-semibold tracking-tight ${titleColor}`}>{title}</h3>}
            {subtitle && <p className={`mt-0.5 text-xs ${subtitleColor}`}>{subtitle}</p>}
          </div>
          {headerAction && <div>{headerAction}</div>}
        </header>
      )}
      <div className="p-5">{children}</div>
    </section>
  );
}
