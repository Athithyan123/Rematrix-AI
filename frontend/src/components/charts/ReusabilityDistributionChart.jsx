import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ChartEmptyState } from './customer/ChartEmptyState';

export function ReusabilityDistributionChart({ data = [] }) {
  if (!data || data.length === 0) {
    return <ChartEmptyState message="No component reusability predictions recorded yet." />;
  }

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
          <XAxis dataKey="category" stroke="#94a3b8" fontSize={12} tickLine={false} />
          <YAxis stroke="#94a3b8" fontSize={12} tickLine={false} />
          <Tooltip
            contentStyle={{
              backgroundColor: '#0f172a',
              borderColor: '#334155',
              borderRadius: '0.5rem',
              color: '#f8fafc',
            }}
          />
          <Bar dataKey="reusable" name="Direct Reuse" stackId="a" fill="#10b981" radius={[0, 0, 0, 0]} />
          <Bar dataKey="refurbish" name="Refurbish" stackId="a" fill="#f59e0b" />
          <Bar dataKey="recycle" name="Material Recycle" stackId="a" fill="#ef4444" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
