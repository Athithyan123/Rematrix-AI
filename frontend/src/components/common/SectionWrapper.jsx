/**
 * Reusable section wrapper enforcing consistent SaaS spacing, max-width,
 * eyebrow badge, heading hierarchy, and subtle surface variants.
 */
export function SectionWrapper({
  id,
  eyebrow,
  title,
  subtitle,
  align = 'center',
  surface = 'default',
  children,
  className = '',
}) {
  const surfaceStyles = {
    default: 'bg-[#F8FAFC] text-[#1F2937]',
    white: 'bg-white text-[#1F2937]',
    forest: 'bg-[#14532D] text-white',
    softGreen: 'bg-gradient-to-b from-emerald-50/70 via-[#F8FAFC] to-[#F8FAFC] text-[#1F2937]',
  };

  const isDark = surface === 'forest';
  const isCentered = align === 'center';

  return (
    <section
      id={id}
      className={`relative scroll-mt-20 py-20 sm:py-24 ${surfaceStyles[surface] || surfaceStyles.default} ${className}`}
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        {(eyebrow || title || subtitle) && (
          <div className={`mb-12 sm:mb-14 ${isCentered ? 'mx-auto max-w-3xl text-center' : 'max-w-2xl'}`}>
            {eyebrow && (
              <span
                className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold uppercase tracking-wider ${
                  isDark
                    ? 'border-[#10B981]/40 bg-[#10B981]/15 text-emerald-200'
                    : 'border-[#10B981]/30 bg-emerald-50 text-[#14532D]'
                }`}
              >
                <span className="h-1.5 w-1.5 rounded-full bg-[#10B981]" />
                {eyebrow}
              </span>
            )}
            {title && (
              <h2
                className={`mt-4 text-3xl font-bold tracking-tight sm:text-4xl ${
                  isDark ? 'text-white' : 'text-[#1F2937]'
                }`}
              >
                {title}
              </h2>
            )}
            {subtitle && (
              <p
                className={`mt-3.5 text-base leading-relaxed sm:text-lg ${
                  isDark ? 'text-emerald-100/85' : 'text-slate-600'
                }`}
              >
                {subtitle}
              </p>
            )}
          </div>
        )}
        {children}
      </div>
    </section>
  );
}
