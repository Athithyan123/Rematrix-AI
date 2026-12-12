import { BarChart3 } from 'lucide-react';

export function ChartEmptyState({ message = 'No analysis data recorded yet.' }) {
  return (
    <div className="flex h-64 flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 bg-[#F8FAFC] px-4 text-center">
      <BarChart3 className="h-8 w-8 text-slate-400" />
      <p className="mt-2.5 text-sm font-medium text-slate-600">{message}</p>
      <p className="mt-1 text-xs text-slate-400">
        Upload and analyze a PCB image to populate real-time insights.
      </p>
    </div>
  );
}
