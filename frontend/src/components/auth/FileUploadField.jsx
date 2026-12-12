import { FileText, UploadCloud, X } from 'lucide-react';
import { formatFileSize } from '@/utils/formatters';

export function FileUploadField({
  id,
  label,
  helperText,
  files = [],
  multiple = false,
  accept = '.pdf,.png,.jpg,.jpeg,.webp',
  onChange,
  error,
}) {
  const handleSelect = (event) => {
    const chosen = Array.from(event.target.files || []);
    onChange(multiple ? chosen : chosen.slice(0, 1));
  };

  const removeAt = (index) => {
    onChange(files.filter((_, i) => i !== index));
  };

  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-xs font-semibold text-[#1F2937]">
        {label}
      </label>

      <label
        htmlFor={id}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed bg-[#F8FAFC] p-4 text-center transition-colors hover:border-[#10B981] hover:bg-emerald-50/40 ${
          error ? 'border-rose-400' : 'border-slate-300'
        }`}
      >
        <UploadCloud className="h-6 w-6 text-[#10B981]" />
        <span className="mt-1.5 text-xs font-semibold text-[#14532D]">
          {multiple ? 'Click to upload verification documents' : 'Click to upload identification document'}
        </span>
        <span className="mt-0.5 text-[11px] text-slate-500">{helperText}</span>
        <input
          id={id}
          type="file"
          multiple={multiple}
          accept={accept}
          onChange={handleSelect}
          className="hidden"
        />
      </label>

      {files.length > 0 && (
        <ul className="mt-2.5 space-y-1.5">
          {files.map((file, idx) => (
            <li
              key={`${file.name}-${idx}`}
              className="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs"
            >
              <div className="flex min-w-0 items-center gap-2">
                <FileText className="h-4 w-4 shrink-0 text-[#10B981]" />
                <span className="truncate font-medium text-[#1F2937]">{file.name}</span>
                <span className="shrink-0 text-slate-400">({formatFileSize(file.size)})</span>
              </div>
              <button
                type="button"
                onClick={() => removeAt(idx)}
                aria-label={`Remove ${file.name}`}
                className="ml-2 rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </li>
          ))}
        </ul>
      )}

      {error && <p className="mt-1 text-xs font-medium text-rose-600">{error}</p>}
    </div>
  );
}
