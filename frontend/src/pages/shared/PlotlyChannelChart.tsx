import Plot from 'react-plotly.js';

export default function PlotlyChannelChart({ x, y, name }: { x: number[]; y: number[]; name: string }) {
  return (
    <Plot
      data={[{
        x,
        y,
        type: 'scatter',
        mode: 'lines',
        line: { color: '#2563eb' },
        name
      }]}
      layout={{ autosize: true, height: 280, margin: { l: 40, r: 20, t: 20, b: 40 }, paper_bgcolor: 'transparent', plot_bgcolor: 'transparent' }}
      config={{ responsive: true, displaylogo: false }}
      style={{ width: '100%' }}
    />
  );
}
