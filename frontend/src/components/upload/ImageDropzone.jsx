import { useRef, useState } from 'react';
import { FolderOpen, ImagePlus, Trash2, UploadCloud } from 'lucide-react';
import { Button } from '@/components/common/Button';
import { MAX_IMAGE_UPLOAD_MB } from '@/utils/constants';
import { formatFileSize } from '@/utils/formatters';

export function ImageDropzone({ stagedFiles, onFilesAdded, onRemoveFile, onClearAll, disabled = false }) {
  const inputRef = useRef(null);
  const [isDragOver, setIsDragOver] = useState(false);

  const handleDrop = (event) => {
    event.preventDefault();
    event.stopPropagation();
    setIsDragOver(false);
    if (disabled) return;
    const dropped = Array.from(event.dataTransfer?.files || []);
    if (dropped.length > 0) onFilesAdded(dropped);
  };

  const handleDragOver = (event) => {
    event.preventDefault();
    event.stopPropagation();
    if (!disabled) setIsDragOver(true);
  };

  const handleDragLeave = (event) => {
    event.preventDefault();
    event.stopPropagation();
    setIsDragOver(false);
  };

  const handleFileInput = (event) => {
    const selected = Array.from(event.target.files || []);
    if (selected.length > 0) onFilesAdded(selected);
    event.target.value = '';
  };

  return (
    <div className="space-y-4">
      <div
        onDrop={handleDrop}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        className={`flex flex-col items-center justify-center rounded-2xl border-2 border-dashed p-8 text-center transition-all ${
          isDragOver
            ? 'border-[#10B981] bg-emerald-50/80 shadow-inner'
            : 'border-slate-300 bg-[#F8FAFC] hover:border-[#10B981]/70 hover:bg-emerald-50/30'
        } ${disabled ? 'cursor-not-allowed opacity-60' : ''}`}
      >
        <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-emerald-100 text-[#14532D]">
          <UploadCloud className="h-6 w-6" />
        </div>
        <p className="mt-3 text-sm font-bold text-[#1F2937]">
          Drag and drop e-waste images here
        </p>
        <p className="mt-1 text-xs text-slate-500">
          Supported formats: <span className="font-semibold">JPG, JPEG, PNG, WEBP</span> · Max{' '}
          {MAX_IMAGE_UPLOAD_MB} MB per file · Multiple files supported
        </p>

        <div className="mt-4 flex flex-wrap items-center justify-center gap-2.5">
          <Button
            type="button"
            variant="brandOutline"
            size="sm"
            icon={FolderOpen}
            disabled={disabled}
            onClick={() => inputRef.current?.click()}
          >
            Browse Files
          </Button>
          {stagedFiles.length > 0 && (
            <Button
              type="button"
              variant="outline"
              size="sm"
              className="border-slate-300 text-slate-600 hover:bg-slate-100"
              icon={Trash2}
              disabled={disabled}
              onClick={onClearAll}
            >
              Clear Queue ({stagedFiles.length})
            </Button>
          )}
        </div>

        <input
          ref={inputRef}
          type="file"
          multiple
          accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
          onChange={handleFileInput}
          className="hidden"
          aria-label="Browse e-waste image files"
        />
      </div>

      {stagedFiles.length > 0 && (
        <div className="grid gap-3 sm:grid-cols-2">
          {stagedFiles.map((item) => (
            <div
              key={item.localId}
              className="group relative flex items-center gap-3 rounded-2xl border border-slate-200 bg-white p-3 shadow-xs"
            >
              <img
                src={item.previewUrl}
                alt={item.file.name}
                className="h-16 w-16 shrink-0 rounded-xl border border-slate-200 object-cover"
              />
              <div className="min-w-0 flex-1">
                <p className="truncate text-xs font-bold text-[#1F2937]">{item.file.name}</p>
                <p className="mt-0.5 text-[11px] text-slate-500">
                  {formatFileSize(item.file.size)} · Ready to upload
                </p>
                <span className="mt-1 inline-flex items-center gap-1 text-[11px] font-medium text-[#10B981]">
                  <ImagePlus className="h-3 w-3" /> Staged Preview
                </span>
              </div>
              <button
                type="button"
                aria-label={`Remove ${item.file.name}`}
                disabled={disabled}
                onClick={() => onRemoveFile(item.localId)}
                className="rounded-lg p-1.5 text-slate-400 transition-colors hover:bg-rose-50 hover:text-rose-600"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
