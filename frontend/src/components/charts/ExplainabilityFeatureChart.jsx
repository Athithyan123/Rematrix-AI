import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ChartEmptyState } from './customer/ChartEmptyState';

export function ExplainabilityFeatureChart({ data = [], variant = 'dark' }) {
  if (!data || data.length === 0) {
    return <ChartEmptyState message="No explainability attributions available for this selection." />;
  }

  const isLight = variant === 'light';

  return (
    <div className="h-64 w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 8, right: 20, left: 40, bottom: 8 }}>
          <CartesianGrid strokeDasharray="3 3" stroke={isLight ? '#e2e8f0' : '#1e293b'} horizontal={false} />
          <XAxis type="number" stroke={isLight ? '#64748b' : '#94a3b8'} fontSize={12} />
          <YAxis type="category" dataKey="feature" stroke={isLight ? '#334155' : '#cbd5e1'} fontSize={11} width={140} />
          <ReferenceLine x={0} stroke={isLight ? '#94a3b8' : '#475569'} />
          <Tooltip
            contentStyle={{
              backgroundColor: isLight ? '#ffffff' : '#0f172a',
              borderColor: isLight ? '#cbd5e1' : '#334155',
              borderRadius: '0.5rem',
              color: isLight ? '#1F2937' : '#f8fafc',
            }}
          />
          <Bar dataKey="impact" name="SHAP / LIME Impact" radius={[4, 4, 4, 4]}>
            {data.map((entry, idx) => (
              <Cell key={idx} fill={entry.impact >= 0 ? '#10b981' : '#f43f5e'} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
