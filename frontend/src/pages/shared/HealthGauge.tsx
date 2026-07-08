import { RadialBar, RadialBarChart, ResponsiveContainer } from 'recharts';

export default function HealthGauge({ score, reason }: { score: number; reason?: string }) {
  const color = score >= 80 ? '#16a34a' : score >= 60 ? '#ca8a04' : score >= 40 ? '#ea580c' : '#dc2626';
  return (
    <div className="mission-card health-gauge-card">
      <div className="gauge-wrap">
        <ResponsiveContainer width="100%" height={210}>
          <RadialBarChart innerRadius="72%" outerRadius="100%" data={[{ value: Math.max(0, Math.min(100, score)), fill: color }]} startAngle={90} endAngle={-270}>
            <RadialBar dataKey="value" cornerRadius={8} background />
          </RadialBarChart>
        </ResponsiveContainer>
        <div className="gauge-number">
          <strong>{Math.round(score)}</strong>
          <span>/100</span>
        </div>
      </div>
      <h2>Overall Health Score</h2>
      <p>{reason}</p>
    </div>
  );
}
