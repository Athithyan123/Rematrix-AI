export function FormField({
  id,
  label,
  type = 'text',
  value,
  onChange,
  placeholder,
  icon: Icon,
  error,
  required = true,
  multiline = false,
  rows = 3,
  autoComplete,
}) {
  const baseClass = `w-full rounded-xl border bg-[#F8FAFC] py-2.5 pr-3.5 text-sm text-[#1F2937] placeholder:text-slate-400 focus:bg-white focus:outline-none ${
    Icon ? 'pl-10' : 'pl-3.5'
  } ${error ? 'border-rose-400 focus:border-rose-500' : 'border-slate-200 focus:border-[#10B981]'}`;

  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
        {label}
      </label>
      <div className="relative">
        {Icon && (
          <Icon className="pointer-events-none absolute top-3 left-3.5 h-4 w-4 text-slate-400" />
        )}
        {multiline ? (
          <textarea
            id={id}
            rows={rows}
            required={required}
            value={value}
            onChange={onChange}
            placeholder={placeholder}
            aria-invalid={Boolean(error)}
            className={baseClass}
          />
        ) : (
          <input
            id={id}
            type={type}
            required={required}
            value={value}
            onChange={onChange}
            placeholder={placeholder}
            autoComplete={autoComplete}
            aria-invalid={Boolean(error)}
            className={baseClass}
          />
        )}
      </div>
      {error && <p className="mt-1 text-xs font-medium text-rose-600">{error}</p>}
    </div>
  );
}
