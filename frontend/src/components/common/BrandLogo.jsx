/**
 * Custom ReMatriX AI logo combining PCB trace nodes and a circular-economy leaf.
 */
export function BrandLogo({ variant = 'light', showTagline = false, size = 'md' }) {
  const isDarkSurface = variant === 'dark';
  const iconBoxSize = size === 'sm' ? 'h-8 w-8' : 'h-10 w-10';
  const textSize = size === 'sm' ? 'text-base' : 'text-lg';

  return (
    <div className="inline-flex items-center gap-2.5 select-none">
      <div
        className={`relative flex ${iconBoxSize} shrink-0 items-center justify-center rounded-xl shadow-sm ${
          isDarkSurface
            ? 'bg-[#10B981]/15 ring-1 ring-[#10B981]/40'
            : 'bg-gradient-to-br from-[#14532D] to-[#166534] ring-1 ring-[#14532D]/15'
        }`}
      >
        <svg
          viewBox="0 0 36 36"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
          className="h-6 w-6"
          aria-hidden="true"
        >
          {/* Outer PCB trace ring */}
          <path
            d="M8 18C8 12.477 12.477 8 18 8H24.5"
            stroke="#10B981"
            strokeWidth="2.2"
            strokeLinecap="round"
          />
          <path
            d="M28 18C28 23.523 23.523 28 18 28H11.5"
            stroke={isDarkSurface ? '#6EE7B7' : '#FFFFFF'}
            strokeWidth="2.2"
            strokeLinecap="round"
            strokeOpacity={isDarkSurface ? '0.9' : '0.85'}
          />
          {/* Solder pad nodes */}
          <circle cx="25.5" cy="8" r="2.2" fill="#10B981" />
          <circle cx="10.5" cy="28" r="2.2" fill={isDarkSurface ? '#6EE7B7' : '#FFFFFF'} />
          {/* Sprouting leaf / silicon core */}
          <path
            d="M14 21.5C14 16.8 17.4 13.5 22.5 13.5C22.5 18.6 19.2 22 14.5 22H14V21.5Z"
            fill="#10B981"
            fillOpacity="0.92"
          />
          <path
            d="M14.2 21.8L19.5 16.5"
            stroke={isDarkSurface ? '#14532D' : '#FFFFFF'}
            strokeWidth="1.6"
            strokeLinecap="round"
          />
        </svg>
      </div>

      <div className="leading-tight">
        <div className="flex items-center gap-1.5">
          <span
            className={`font-extrabold tracking-tight ${textSize} ${
              isDarkSurface ? 'text-white' : 'text-[#1F2937]'
            }`}
          >
            ReMatriX
          </span>
          <span
            className={`rounded-md px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider ${
              isDarkSurface
                ? 'bg-[#10B981] text-[#14532D]'
                : 'bg-[#10B981]/15 text-[#14532D] ring-1 ring-[#10B981]/30'
            }`}
          >
            AI
          </span>
        </div>
        {showTagline && (
          <p className={`text-[11px] font-medium ${isDarkSurface ? 'text-emerald-200/80' : 'text-slate-500'}`}>
            E-Waste Recovery Intelligence
          </p>
        )}
      </div>
    </div>
  );
}
