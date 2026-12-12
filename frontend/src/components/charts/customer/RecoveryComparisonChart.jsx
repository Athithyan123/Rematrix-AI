import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ChartEmptyState } from './ChartEmptyState';

export function RecoveryComparisonChart({ estimates = [] }) {
  if (!estimates || estimates.length === 0) {
    return (
      <ChartEmptyState message="Submit components above to compare Reuse, Repair, and Material Recovery values." />
    );
  }

  const chartData = estimates.map((item) => ({
    name:
      item.component_name.length > 18
        ? `${item.component_name.slice(0, 16)}...`
        : item.component_name,
    reuse: item.reuse_value_usd,
    repair: item.repair_value_usd,
    material: item.material_recovery_value_usd,
  }));

  return (
    <div className="h-72 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={chartData} margin={{ top: 10, right: 16, left: -8, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis dataKey="name" stroke="#64748b" fontSize={11} tickLine={false} />
          <YAxis stroke="#64748b" fontSize={12} tickLine={false} unit="$" />
          <Tooltip
            formatter={(value) => [`$${Number(value).toFixed(2)}`, undefined]}
            contentStyle={{
              backgroundColor: '#ffffff',
              borderColor: '#cbd5e1',
              borderRadius: '0.75rem',
              color: '#1F2937',
            }}
          />
          <Legend wrapperStyle={{ fontSize: '12px' }} />
          <Bar dataKey="reuse" name="Reuse Value ($)" fill="#14532D" radius={[5, 5, 0, 0]} />
          <Bar dataKey="repair" name="Repair / Refurb ($)" fill="#10B981" radius={[5, 5, 0, 0]} />
          <Bar dataKey="material" name="Material Recovery ($)" fill="#64748B" radius={[5, 5, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
