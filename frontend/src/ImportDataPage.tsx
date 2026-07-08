import React, { useEffect, useMemo, useState } from 'react';
import { Download, Eye, FileUp, Loader2, RefreshCw, Trash2, Wand2 } from 'lucide-react';

const API_BASE = import.meta.env.VITE_API_BASE || 'http://127.0.0.1:8000';

type SourceStatus = {
  source_id: string;
  display_name: string;
  simple_type: string;
  source_type: string;
  description: string;
  official_url: string;
  automatic_download: boolean;
  requires_login: boolean;
  requires_api_key: boolean;
  expected_files: string[];
  accepted_extensions: string[];
  raw_folder: string;
  processed_folder: string;
  status: string;
  last_downloaded?: string | null;
  last_processed?: string | null;
  rows: number;
  columns: number;
  quality_score?: number | null;
  quality_grade?: string | null;
  quality_warnings: string[];
};

type SourceDetails = {
  source: SourceStatus;
  raw_files: string[];
  processed_files: string[];
  quality_report: Record<string, unknown>;
};

export default function ImportDataPage() {
  const [sources, setSources] = useState<SourceStatus[]>([]);
  const [loadingId, setLoadingId] = useState<string>('');
  const [message, setMessage] = useState<string>('');
  const [details, setDetails] = useState<SourceDetails | null>(null);

  async function loadSources() {
    setMessage('Loading import sources...');
    const response = await fetch(`${API_BASE}/api/sources`);
    const payload = await response.json();
    setSources(payload);
    setMessage('');
  }

  useEffect(() => {
    loadSources().catch((error) => setMessage(error.message));
  }, []);

  async function runAction(sourceId: string, action: 'download' | 'process' | 'details' | 'delete') {
    setLoadingId(`${sourceId}:${action}`);
    try {
      const method = action === 'details' ? 'GET' : action === 'delete' ? 'DELETE' : 'POST';
      const path = action === 'details'
        ? `/api/sources/${sourceId}/details`
        : action === 'download'
          ? `/api/sources/download/${sourceId}`
          : action === 'process'
            ? `/api/sources/process/${sourceId}`
            : `/api/sources/${sourceId}`;
      const response = await fetch(`${API_BASE}${path}`, { method });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || 'Action failed');
      if (action === 'details') setDetails(payload);
      setMessage(action === 'details' ? 'Details loaded.' : `${action} complete.`);
      await loadSources();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : String(error));
    } finally {
      setLoadingId('');
    }
  }

  async function uploadFile(sourceId: string, file: File | null) {
    if (!file) return;
    setLoadingId(`${sourceId}:upload`);
    const body = new FormData();
    body.append('file', file);
    try {
      const response = await fetch(`${API_BASE}/api/sources/upload/${sourceId}`, { method: 'POST', body });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || 'Upload failed');
      setMessage(`Uploaded ${file.name}.`);
      await loadSources();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : String(error));
    } finally {
      setLoadingId('');
    }
  }

  async function processAll() {
    setLoadingId('all:process');
    try {
      const response = await fetch(`${API_BASE}/api/sources/process-all`, { method: 'POST' });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.detail || 'Process all failed');
      setMessage('All available sources processed.');
      await loadSources();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : String(error));
    } finally {
      setLoadingId('');
    }
  }

  const totals = useMemo(() => {
    const rows = sources.reduce((sum, source) => sum + (source.rows || 0), 0);
    const processed = sources.filter((source) => source.status.includes('processed')).length;
    return { rows, processed };
  }, [sources]);

  return (
    <section className="import-page">
      <div className="import-header">
        <div>
          <p className="eyebrow">Data Import Centre</p>
          <h2>Prepare public and custom datasets for training.</h2>
          <p>Download only public sources that allow it. Upload licence-gated datasets manually.</p>
        </div>
        <div className="import-actions">
          <button className="secondary-button" onClick={() => loadSources()}>
            <RefreshCw size={16} /> Refresh
          </button>
          <button className="primary-button" onClick={processAll} disabled={loadingId === 'all:process'}>
            {loadingId === 'all:process' ? <Loader2 className="spin" size={16} /> : <Wand2 size={16} />}
            Process all
          </button>
        </div>
      </div>

      <div className="metric-row import-metrics">
        <div><span>Supported sources</span><strong>{sources.length}</strong></div>
        <div><span>Processed sources</span><strong>{totals.processed}</strong></div>
        <div><span>Processed rows</span><strong>{totals.rows.toLocaleString()}</strong></div>
      </div>

      {message && <p className="status-line">{message}</p>}

      <div className="source-grid">
        {sources.map((source) => (
          <article className="source-card" key={source.source_id}>
            <div className="source-title">
              <div>
                <p className="eyebrow">{source.simple_type}</p>
                <h3>{source.display_name}</h3>
              </div>
              <span className={`source-status ${source.status.replace(/\s+/g, '-')}`}>{source.status}</span>
            </div>
            <p>{source.description}</p>
            <div className="source-usage">
              <strong>Type:</strong> {sourceUsage(source).type}<br />
              <strong>Useful for:</strong> {sourceUsage(source).useful}<br />
              <strong>Not useful for:</strong> {sourceUsage(source).notUseful}
            </div>
            <dl>
              <dt>Automatic download</dt><dd>{source.automatic_download ? 'Yes' : 'No'}</dd>
              <dt>Login/API key</dt><dd>{source.requires_login || source.requires_api_key ? 'Required' : 'No'}</dd>
              <dt>Expected files</dt><dd>{source.expected_files.join(', ')}</dd>
              <dt>Rows / columns</dt><dd>{source.rows || 0} / {source.columns || 0}</dd>
              <dt>Quality</dt><dd>{source.quality_score ?? 'Not processed'} {source.quality_grade ? `(${source.quality_grade})` : ''}</dd>
              <dt>Raw folder</dt><dd>{source.raw_folder}</dd>
            </dl>
            {source.official_url && <a className="source-link" href={source.official_url} target="_blank" rel="noreferrer">Official source</a>}
            <div className="source-buttons">
              <button className="icon-button" disabled={!source.automatic_download || !!loadingId} onClick={() => runAction(source.source_id, 'download')}>
                <Download size={15} /> Download
              </button>
              <label className="icon-button file-button">
                <FileUp size={15} /> Upload
                <input type="file" accept={source.accepted_extensions.join(',')} onChange={(event) => uploadFile(source.source_id, event.target.files?.[0] || null)} />
              </label>
              <button className="icon-button" disabled={!!loadingId} onClick={() => runAction(source.source_id, 'process')}>
                <Wand2 size={15} /> Process
              </button>
              <button className="icon-button" disabled={!!loadingId} onClick={() => runAction(source.source_id, 'details')}>
                <Eye size={15} /> Details
              </button>
              <button className="icon-button danger" disabled={!!loadingId} onClick={() => runAction(source.source_id, 'delete')}>
                <Trash2 size={15} /> Delete
              </button>
            </div>
          </article>
        ))}
      </div>

      {details && (
        <aside className="details-panel">
          <h3>{details.source.display_name} details</h3>
          <p>Raw files: {details.raw_files.length}. Processed files: {details.processed_files.length}.</p>
          <pre>{JSON.stringify(details.quality_report, null, 2)}</pre>
        </aside>
      )}
    </section>
  );
}

function sourceUsage(source: SourceStatus) {
  const id = source.source_id.toLowerCase();
  const text = `${source.display_name} ${source.description} ${source.source_type}`.toLowerCase();
  if (id.includes('celestrak') || text.includes('celestrak') || text.includes('satcat')) {
    return {
      type: 'orbit/catalogue metadata',
      useful: 'satellite identity, orbit context, catalogue cross-reference',
      notUseful: 'health telemetry, subsystem fault detection, battery or ADCS diagnosis'
    };
  }
  if (id.includes('satnogs_observation') || text.includes('observations')) {
    return {
      type: 'ground-station observation metadata',
      useful: 'communications/contact history and pass context',
      notUseful: 'full spacecraft health telemetry unless decoded telemetry frames are also available'
    };
  }
  if (id.includes('opssat') || text.includes('opssat')) {
    return {
      type: 'real satellite anomaly telemetry',
      useful: 'training anomaly detection and fault recognition models',
      notUseful: 'orbit catalogue identity by itself'
    };
  }
  if (text.includes('battery') || id.includes('battery')) {
    return {
      type: 'battery degradation data',
      useful: 'battery health and RUL modelling when degradation labels exist',
      notUseful: 'full satellite subsystem diagnosis by itself'
    };
  }
  if (text.includes('packet') || text.includes('tinygs') || text.includes('radio')) {
    return {
      type: 'packet or radio log',
      useful: 'communication link, packet reception, signal-quality analysis',
      notUseful: 'battery, thermal, ADCS, or payload diagnosis without matching telemetry channels'
    };
  }
  if (text.includes('anomaly')) {
    return {
      type: 'anomaly dataset',
      useful: 'training and validating anomaly/fault models',
      notUseful: 'mission-specific diagnosis unless channels match the uploaded spacecraft logs'
    };
  }
  return {
    type: source.simple_type || 'custom dataset',
    useful: 'training or context if columns map to telemetry channels',
    notUseful: 'diagnosing missing subsystems that are not represented in the file'
  };
}
