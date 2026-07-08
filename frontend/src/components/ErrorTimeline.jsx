import React from 'react';
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, ReferenceLine } from 'recharts';

export default function ErrorTimeline({ timeline }) {
  const data = (timeline || []).slice(0, 400);
  if (!data.length) return <div className="empty-chart">No timeline data yet.</div>;
  return (
    <div className="chart-box">
      <ResponsiveContainer width="100%" height={260}>
        <LineChart data={data} margin={{ top: 12, right: 18, left: 0, bottom: 12 }}>
          <XAxis dataKey="index" tickLine={false} axisLine={false} />
          <YAxis domain={[0, 1]} tickLine={false} axisLine={false} />
          <Tooltip formatter={(value) => Number(value).toFixed(3)} labelFormatter={(label) => `Row ${label}`} />
          <ReferenceLine y={0.58} stroke="#c2410c" strokeDasharray="4 4" />
          <Line type="monotone" dataKey="score" stroke="#2563eb" strokeWidth={2} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

