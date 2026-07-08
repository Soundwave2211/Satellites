import { useEffect, useState } from 'react';
import { CpuChipIcon } from '@heroicons/react/24/outline';
import { Loader2 } from 'lucide-react';
import { useTrainModels } from '../api/hooks';
import { apiErrorMessage } from '../api/client';
import { api } from '../api/client';

export default function TrainModelsPage() {
  const train = useTrainModels();
  const [report, setReport] = useState<Record<string, any> | null>(null);
  const [readiness, setReadiness] = useState<Record<string, any> | null>(null);

  useEffect(() => {
    api.get('/api/training/readiness').then((response) => setReadiness(response.data)).catch(() => setReadiness(null));
  }, []);

  async function trainAll() {
    try {
      const result = await train.mutateAsync();
      setReport(result);
    } catch (error) {
      setReport({ error: apiErrorMessage(error) });
    }
  }

  return (
    <section className="page-grid">
      <div className="page-heading">
        <p className="eyebrow">Train Models</p>
        <h1>Train your local AI engine</h1>
        <p>User training uses your uploaded datalogs and saves a private model copy without changing the shared baseline.</p>
      </div>
      <div className="mission-card train-panel">
        <CpuChipIcon />
        <div>
          <h2>Local model training</h2>
          <p>Transformer, LSTM, Isolation Forest, Random Forest, XGBoost, sequence classifier, and RUL model where labels support it.</p>
        </div>
        <button className="primary-button" onClick={trainAll} disabled={train.isPending}>
          {train.isPending ? <Loader2 className="spin" size={18} /> : null}
          Train Local Model
        </button>
        <button className="secondary-button" disabled>Train Selected Uploads</button>
        <button className="secondary-button" disabled>Validate Models</button>
        <button className="secondary-button" disabled>Benchmark</button>
      </div>
      <div className="status-grid">
        <Metric label="Datasets loaded" value={readiness?.datasets_loaded ?? '—'} />
        <Metric label="Telemetry rows" value={readiness?.telemetry_rows ?? '—'} />
        <Metric label="Anomaly labels" value={readiness?.anomaly_labels ?? '—'} />
        <Metric label="Subsystem labels" value={readiness?.subsystem_labels ?? '—'} />
        <Metric label="Epoch" value={train.isPending ? 'Running' : 'Idle'} />
        <Metric label="Loss" value={report?.training_curves?.transformer_autoencoder_loss ?? '—'} />
        <Metric label="Validation" value={report?.evaluation ? 'Available' : '—'} />
      </div>
      {readiness?.models && (
        <div className="mission-card">
          <h2>Model training readiness</h2>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Model family</th><th>Status</th><th>Reason</th></tr></thead>
              <tbody>
                {Object.entries(readiness.models).map(([name, value]: [string, any]) => (
                  <tr key={name}>
                    <td>{name}</td>
                    <td>{value.enabled ? 'Can train' : 'Disabled'}</td>
                    <td>{value.reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
      {report && <pre className="json-panel">{JSON.stringify(report, null, 2)}</pre>}
    </section>
  );
}

function Metric({ label, value }: { label: string; value: unknown }) {
  return <div className="mission-card metric-card"><span>{label}</span><strong>{String(value)}</strong></div>;
}
