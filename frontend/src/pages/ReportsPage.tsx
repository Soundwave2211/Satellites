import { useState } from 'react';
import { downloadReport } from '../api/hooks';
import { apiErrorMessage } from '../api/client';

export default function ReportsPage() {
  const [file, setFile] = useState<File | null>(null);
  const [status, setStatus] = useState('');

  async function run(format: 'json' | 'csv' | 'pdf') {
    if (!file) {
      setStatus('Choose the telemetry file used for the report.');
      return;
    }
    try {
      await downloadReport(file, 'Custom satellite', format);
      setStatus(`${format.toUpperCase()} report generated.`);
    } catch (error) {
      setStatus(apiErrorMessage(error));
    }
  }

  return (
    <section className="page-grid">
      <div className="page-heading">
        <p className="eyebrow">Reports</p>
        <h1>Generate mission-ready reports</h1>
        <p>Interactive analysis lives in the app. Download PDF, CSV, or JSON for review and archiving.</p>
      </div>
      <div className="mission-card report-panel">
        <label className="upload-box">
          <span>{file ? file.name : 'Choose telemetry file for report generation'}</span>
          <input type="file" accept=".csv,.xlsx,.xls,.json,.txt,.log,.zip,.parquet" onChange={(event) => setFile(event.target.files?.[0] || null)} />
        </label>
        <div className="report-actions">
          <button className="primary-button" onClick={() => run('pdf')}>Download PDF</button>
          <button className="secondary-button" onClick={() => run('csv')}>Download CSV</button>
          <button className="secondary-button" onClick={() => run('json')}>Download JSON</button>
        </div>
        <p className="status-line">{status}</p>
      </div>
    </section>
  );
}

