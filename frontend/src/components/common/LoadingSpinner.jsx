import { Loader2 } from 'lucide-react';

export function LoadingSpinner({ label = 'Loading...', fullScreen = false }) {
  const containerClass = fullScreen
    ? 'flex min-h-screen flex-col items-center justify-center bg-slate-950 text-slate-300'
    : 'flex flex-col items-center justify-center py-12 text-slate-300';

  return (
    <div className={containerClass} role="status" aria-live="polite">
      <Loader2 className="h-7 w-7 animate-spin text-emerald-400" />
      <p className="mt-3 text-sm text-slate-400">{label}</p>
    </div>
  );
}
