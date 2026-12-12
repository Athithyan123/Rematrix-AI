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
import { ChartEmptyState } from '@/components/charts/customer/ChartEmptyState';

const CATEGORY_COLORS = {
  'Potentially Reusable': '#10B981',
  'Requires Inspection': '#0EA5E9',
  'Potentially Repairable': '#F59E0B',
  'Suitable for Material Recovery': '#EF4444',
};

export function AssessmentDistributionChart({ data = [] }) {
  if (!data || data.length === 0) {
    return <ChartEmptyState message="No condition assessments recorded yet." />;
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 8, right: 20, left: 20, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
          <XAxis type="number" stroke="#64748b" fontSize={12} allowDecimals={false} />
          <YAxis type="category" dataKey="category" stroke="#334155" fontSize={11} width={175} />
          <Tooltip
            contentStyle={{
              backgroundColor: '#ffffff',
              borderColor: '#cbd5e1',
              borderRadius: '0.75rem',
              color: '#1F2937',
            }}
          />
          <Bar dataKey="count" name="Assessments" radius={[0, 6, 6, 0]}>
            {data.map((entry, idx) => (
              <Cell key={idx} fill={CATEGORY_COLORS[entry.category] || '#14532D'} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
