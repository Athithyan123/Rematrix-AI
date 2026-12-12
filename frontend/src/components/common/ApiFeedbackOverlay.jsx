import { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, Loader2, X } from 'lucide-react';

export function ApiFeedbackOverlay() {
  const [isLoading, setIsLoading] = useState(false);
  const [toast, setToast] = useState(null);

  useEffect(() => {
    let timerId = null;

    const handleLoading = (event) => {
      setIsLoading(Boolean(event.detail?.isLoading));
    };

    const handleNotification = (event) => {
      const next = event.detail;
      if (!next?.message) return;
      setToast(next);
      if (timerId) clearTimeout(timerId);
      timerId = setTimeout(() => setToast(null), 4000);
    };

    window.addEventListener('rematrix:loading', handleLoading);
    window.addEventListener('rematrix:notification', handleNotification);
    return () => {
      if (timerId) clearTimeout(timerId);
      window.removeEventListener('rematrix:loading', handleLoading);
      window.removeEventListener('rematrix:notification', handleNotification);
    };
  }, []);

  return (
    <>
      {isLoading && (
        <div className="fixed top-0 left-0 right-0 z-50 h-0.5 bg-emerald-100">
          <div className="h-full w-full animate-pulse bg-[#10B981]" />
        </div>
      )}

      {toast && (
        <div className="fixed right-4 bottom-4 z-50 flex max-w-sm items-start gap-2.5 rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-[#1F2937] shadow-lg">
          {toast.type === 'error' ? (
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
          ) : (
            <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#10B981]" />
          )}
          <p className="flex-1 text-xs font-medium leading-relaxed">{toast.message}</p>
          <button
            type="button"
            onClick={() => setToast(null)}
            className="text-slate-400 hover:text-slate-600"
            aria-label="Close notification"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {isLoading && (
        <div className="pointer-events-none fixed right-4 top-4 z-40 hidden items-center gap-1.5 rounded-full border border-emerald-200 bg-white/95 px-3 py-1 text-[11px] font-medium text-[#14532D] shadow-sm sm:inline-flex">
          <Loader2 className="h-3 w-3 animate-spin text-[#10B981]" />
          Syncing
        </div>
      )}
    </>
  );
}
