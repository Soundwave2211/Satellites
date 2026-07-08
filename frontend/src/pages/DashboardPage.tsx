import { useMemo } from 'react';
import { useHealth, useSources } from '../api/hooks';
import { readHistory } from '../utils/storage';
import { formatNumber } from '../utils/format';
import HealthGauge from './shared/HealthGauge';

export default function DashboardPage() {
  const { data: health } = useHealth();
  const { data: sources = [] } = useSources();
  const history = readHistory();
  const latest = history[0]?.result;
  const processedRows = sources.reduce((sum, source) => sum + (source.rows || 0), 0);
  const confidence = useMemo(() => {
    const values = history.map((item) => item.result.confidence).filter((value): value is number => typeof value === 'number');
    return values.length ? values.reduce((a, b) => a + b, 0) / values.length : undefined;
  }, [history]);

  return (
    <section className="page-grid">
      <div className="page-heading">
        <p className="eyebrow">Dashboard</p>
        <h1>Mission health overview</h1>
        <p>Latest telemetry status, model readiness, imported data, and recent anomaly activity.</p>
      </div>

      <div className="dashboard-overview">
        <HealthGauge score={latest?.overall_health_score ?? 100} reason={latest?.health_score_reason || 'No recent analysis. Health score will appear after upload.'} />
        <div className="status-grid">
          <Metric label="Latest uploaded satellite" value={history[0]?.satelliteType || 'No upload yet'} />
          <Metric label="Latest analysis" value={latest?.likely_error_type || 'No analysis yet'} />
          <Metric label="Current model version" value={latest?.model_version || (health?.models_saved ? 'Saved model available' : 'No saved model')} />
          <Metric label="Datasets loaded" value={sources.filter((s) => s.raw_file_count > 0).length} />
          <Metric label="Processed telemetry rows" value={formatNumber(processedRows)} />
          <Metric label="Anomalies detected" value={latest?.only_error_rows_count ?? 0} />
          <Metric label="Average confidence" value={confidence ? `${confidence.toFixed(1)}%` : '—'} />
          <Metric label="Last training time" value={latest?.model_version ? 'Model metadata available' : '—'} />
        </div>
      </div>
    </section>
  );
}

function Metric({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="mission-card metric-card">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

