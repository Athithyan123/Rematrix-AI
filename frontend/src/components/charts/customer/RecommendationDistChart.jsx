import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ChartEmptyState } from './ChartEmptyState';

const COLORS = {
  DIRECT_REUSE: '#14532D',
  REFURBISH: '#10B981',
  MATERIAL_RECYCLE: '#64748B',
};

export function RecommendationDistChart({ data = [] }) {
  if (!data || data.length === 0) {
    return <ChartEmptyState message="No recovery recommendations generated yet." />;
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 8, right: 18, left: 20, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
          <XAxis type="number" stroke="#64748b" fontSize={12} allowDecimals={false} />
          <YAxis type="category" dataKey="recommendation" stroke="#334155" fontSize={11} width={150} />
          <Tooltip
            contentStyle={{
              backgroundColor: '#ffffff',
              borderColor: '#cbd5e1',
              borderRadius: '0.75rem',
              color: '#1F2937',
            }}
          />
          <Bar dataKey="count" name="Components" radius={[0, 6, 6, 0]}>
            {data.map((entry, idx) => (
              <Cell key={idx} fill={COLORS[entry.key] || '#10B981'} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
