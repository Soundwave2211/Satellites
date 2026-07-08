import { readHistory } from '../utils/storage';

const modelNames = ['Transformer', 'LSTM', 'Isolation Forest', 'Random Forest', 'XGBoost', 'Transformer Classifier'];

export default function ModelsPage() {
  const latest = readHistory()[0]?.result;
  const outputs = latest?.model_outputs || {};
  return (
    <section className="page-grid">
      <div className="page-heading">
        <p className="eyebrow">Models</p>
        <h1>Model registry</h1>
        <p>Current AI engine version, training metadata, and last observed model outputs.</p>
      </div>
      <div className="model-grid">
        {modelNames.map((name) => {
          const key = name.toLowerCase().replace(/\s+/g, '_');
          return (
            <div className="mission-card model-card" key={name}>
              <h2>{name}</h2>
              <dl>
                <dt>Version</dt><dd>{latest?.model_version || 'No recent analysis'}</dd>
                <dt>Training date</dt><dd>See training report</dd>
                <dt>Datasets</dt><dd>Processed Import Centre outputs</dd>
                <dt>Accuracy</dt><dd>Training report</dd>
                <dt>F1</dt><dd>Training report</dd>
                <dt>Recall</dt><dd>Training report</dd>
                <dt>Precision</dt><dd>Training report</dd>
                <dt>ROC AUC</dt><dd>Training report</dd>
                <dt>Last confidence</dt><dd>{String(outputs[key]?.confidence ?? '—')}</dd>
              </dl>
            </div>
          );
        })}
      </div>
    </section>
  );
}
