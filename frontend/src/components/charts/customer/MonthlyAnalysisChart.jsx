import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ChartEmptyState } from './ChartEmptyState';

export function MonthlyAnalysisChart({ data = [] }) {
  if (!data || data.length === 0) {
    return <ChartEmptyState message="No monthly analysis activity yet." />;
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 10, right: 16, left: -16, bottom: 0 }}>
          <defs>
            <linearGradient id="monthlyAnalysesFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#10B981" stopOpacity={0.35} />
              <stop offset="95%" stopColor="#10B981" stopOpacity={0.0} />
            </linearGradient>
          </defs>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey="month" stroke="#64748b" fontSize={12} tickLine={false} />
          <YAxis stroke="#64748b" fontSize={12} tickLine={false} allowDecimals={false} />
          <Tooltip
            contentStyle={{
              backgroundColor: '#ffffff',
              borderColor: '#cbd5e1',
              borderRadius: '0.75rem',
              color: '#1F2937',
            }}
          />
          <Area
            type="monotone"
            dataKey="analyses"
            name="PCB Analyses"
            stroke="#14532D"
            strokeWidth={2.5}
            fill="url(#monthlyAnalysesFill)"
          />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
