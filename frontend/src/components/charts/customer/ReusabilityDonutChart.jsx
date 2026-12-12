import {
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts';
import { ChartEmptyState } from './ChartEmptyState';

const COLORS = {
  DIRECT_REUSE: '#10B981',
  REFURBISH: '#F59E0B',
  MATERIAL_RECYCLE: '#EF4444',
};

export function ReusabilityDonutChart({ data = [] }) {
  if (!data || data.length === 0) {
    return <ChartEmptyState message="No reusability grades computed yet." />;
  }

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <PieChart>
          <Pie
            data={data}
            dataKey="count"
            nameKey="status"
            cx="50%"
            cy="46%"
            innerRadius={52}
            outerRadius={80}
            paddingAngle={3}
          >
            {data.map((entry, idx) => (
              <Cell key={idx} fill={COLORS[entry.key] || '#14532D'} />
            ))}
          </Pie>
          <Tooltip
            contentStyle={{
              backgroundColor: '#ffffff',
              borderColor: '#cbd5e1',
              borderRadius: '0.75rem',
              color: '#1F2937',
            }}
          />
          <Legend verticalAlign="bottom" height={32} iconType="circle" />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}
