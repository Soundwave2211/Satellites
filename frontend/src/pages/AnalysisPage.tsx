import { lazy, Suspense, useMemo, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { flexRender, getCoreRowModel, useReactTable } from '@tanstack/react-table';
import type { ColumnDef } from '@tanstack/react-table';
import { Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis, ReferenceLine, CartesianGrid } from 'recharts';
import HealthGauge from './shared/HealthGauge';
import type { AnalysisResult } from '../types/api';
import { readHistory } from '../utils/storage';
import { severityClass } from '../utils/format';
import { downloadStoredReport } from '../api/hooks';

const PlotlyChannelChart = lazy(() => import('./shared/PlotlyChannelChart'));

export default function AnalysisPage() {
  const location = useLocation();
  const latest = (location.state as { result?: AnalysisResult } | null)?.result || readHistory()[0]?.result;
  const [showNormalRows, setShowNormalRows] = useState(false);
  const [selected, setSelected] = useState<Record<string, unknown> | null>(null);
  const [channel, setChannel] = useState('anomaly_score');
  const [filters, setFilters] = useState({ severity: 'All', subsystem: 'All', confidence: 'All', source: 'All', time: '' });

  if (!latest) {
    return (
      <section className="page-grid">
        <div className="page-heading">
          <p className="eyebrow">Analysis</p>
          <h1>No analysis loaded</h1>
          <p>Upload telemetry first. Analysis results will appear here.</p>
        </div>
      </section>
    );
  }

  const anomalyRows = latest.error_rows || latest.anomalous_rows || [];
  const rows = filterRows(showNormalRows ? buildRowsFromTimeline(latest) : anomalyRows, latest, filters);
  const columns = useMemo<ColumnDef<Record<string, unknown>>[]>(() => [
    { header: 'Timestamp', accessorKey: 'timestamp' },
    { header: 'Row', accessorKey: 'row_number' },
    { header: 'Affected subsystem', cell: ({ row }) => String(row.original.affected_subsystem || latest.affected_subsystem || 'Unknown subsystem') },
    { header: 'Likely fault', cell: ({ row }) => String(row.original.likely_fault || latest.likely_error_type || 'Diagnosis uncertain') },
    { header: 'Severity', cell: ({ row }) => <span className={`severity severity-${severityClass(String(row.original.severity || latest.severity || 'Medium'))}`}>{String(row.original.severity || latest.severity || 'Medium')}</span> },
    { header: 'Confidence', cell: ({ row }) => `${Math.min(Number(row.original.confidence ?? latest.confidence ?? 0), 99).toFixed(1)}%` },
    { header: 'Evidence columns', cell: ({ row }) => Array.isArray(row.original.evidence_columns) ? row.original.evidence_columns.join(', ') : latest.supporting_evidence?.[0] || 'See details' },
    { header: 'Recommended check', cell: ({ row }) => Array.isArray(row.original.recommended_checks_actions) ? row.original.recommended_checks_actions[0] : latest.recommended_checks?.[0] || 'Manual review' }
  ], [latest]);

  const table = useReactTable({ data: rows, columns, getCoreRowModel: getCoreRowModel() });
  const timeline = latest.timeline || [];
  const channelOptions = ['anomaly_score', ...(latest.feature_evidence || []).map((item) => item.feature)].slice(0, 10);

  return (
    <section className="page-grid">
      <div className="page-heading">
        <p className="eyebrow">Analysis</p>
        <h1>{latest.error_detected ? latest.likely_error_type || 'Satellite fault detected' : 'Mission health summary'}</h1>
        <p>{latest.mission_health_summary || (latest.error_detected ? latest.explanation : 'Telemetry appears normal within the limits of available channels.')}</p>
      </div>

      <div className="analysis-summary">
        <HealthGauge score={latest.overall_health_score ?? 50} reason={latest.health_score_reason} />
        <div className="status-grid">
          <Metric label="Anomaly rows detected" value={latest.only_error_rows_count ?? 0} />
          <Metric label="Affected subsystem summary" value={(latest.affected_subsystems || [latest.affected_subsystem || 'Unknown subsystem']).join(', ')} />
          <Metric label="Risk level" value={latest.risk_level || 'Insufficient evidence'} />
          <Metric label="Model confidence" value={`${Math.min(latest.confidence ?? 0, 99)}%`} />
          <Metric label="Uncertainty" value={latest.uncertainty || '—'} />
          <Metric label="Time till serious failure" value={supportedFailureTime(latest)} />
        </div>
      </div>

      <div className="mission-card">
        <div className="section-header">
          <div>
            <h2>Telemetry readiness check</h2>
            <p>{latest.telemetry_readiness?.detected_format || latest.file_detection?.data_type || 'Telemetry format was inferred during analysis.'}</p>
          </div>
        </div>
        <ReadinessGrid result={latest} />
      </div>

      <div className="mission-card">
        <div className="section-header">
          <div>
            <h2>Interactive timeline</h2>
            <p>Normal telemetry, anomalies, and critical thresholds in one view.</p>
          </div>
          <label className="toggle-line">
            <input type="checkbox" checked={showNormalRows} onChange={(event) => setShowNormalRows(event.target.checked)} />
            Show Normal Rows
          </label>
        </div>
        <ResponsiveContainer width="100%" height={260}>
          <LineChart data={timeline} margin={{ top: 10, right: 20, left: 0, bottom: 10 }}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="index" />
            <YAxis domain={[0, 1]} />
            <Tooltip />
            <ReferenceLine y={0.48} stroke="#ea580c" strokeDasharray="4 4" />
            <ReferenceLine y={0.82} stroke="#dc2626" strokeDasharray="4 4" />
            <Line dataKey="score" stroke="#38bdf8" strokeWidth={2} dot={false} />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="mission-card">
        <div className="section-header">
          <h2>Channel chart</h2>
          <select value={channel} onChange={(event) => setChannel(event.target.value)}>
            {channelOptions.map((option) => <option key={option}>{option}</option>)}
          </select>
        </div>
        <Suspense fallback={<div className="chart-loading">Loading chart...</div>}>
          <PlotlyChannelChart x={timeline.map((point) => point.index)} y={timeline.map((point) => point.score)} name={channel} />
        </Suspense>
      </div>

      <div className="mission-card">
        <div className="section-header">
          <h2>Error rows</h2>
          <p>Only anomalous rows are shown by default.</p>
        </div>
        <div className="filter-bar">
          <select value={filters.severity} onChange={(event) => setFilters({ ...filters, severity: event.target.value })}>
            <option>All</option><option>Low</option><option>Medium</option><option>High</option><option>Critical</option>
          </select>
          <select value={filters.subsystem} onChange={(event) => setFilters({ ...filters, subsystem: event.target.value })}>
            <option>All</option><option>Power</option><option>Battery</option><option>Thermal</option><option>ADCS</option><option>Communication</option><option>Payload</option><option>OBC</option><option>Unknown</option>
          </select>
          <select value={filters.confidence} onChange={(event) => setFilters({ ...filters, confidence: event.target.value })}>
            <option>All</option><option>Above 50%</option><option>Above 70%</option><option>Above 90%</option>
          </select>
          <select value={filters.source} onChange={(event) => setFilters({ ...filters, source: event.target.value })}>
            <option>All</option><option>{latest.file_detection?.source || 'Custom telemetry logs'}</option>
          </select>
          <input placeholder="Time contains..." value={filters.time} onChange={(event) => setFilters({ ...filters, time: event.target.value })} />
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              {table.getHeaderGroups().map((group) => (
                <tr key={group.id}>
                  {group.headers.map((header) => <th key={header.id}>{flexRender(header.column.columnDef.header, header.getContext())}</th>)}
                </tr>
              ))}
            </thead>
            <tbody>
              {table.getRowModel().rows.length ? table.getRowModel().rows.map((row) => (
                <tr key={row.id} onClick={() => setSelected(row.original)}>
                  {row.getVisibleCells().map((cell) => <td key={cell.id}>{flexRender(cell.column.columnDef.cell, cell.getContext())}</td>)}
                </tr>
              )) : <tr><td colSpan={columns.length}>Telemetry appears normal within the limits of available channels.</td></tr>}
            </tbody>
          </table>
        </div>
      </div>

      <section className="analysis-panels">
        <EvidencePanel result={latest} />
        <Recommendations result={latest} />
        <UncertaintyPanel result={latest} />
      </section>
      <ReportButtons result={latest} />
      <SubsystemCards result={latest} />
      {selected && <DetailsPanel row={selected} result={latest} onClose={() => setSelected(null)} />}
    </section>
  );
}

function buildRowsFromTimeline(result: AnalysisResult) {
  return (result.timeline || []).map((point) => ({ timestamp: point.timestamp, row_number: point.index + 1, anomaly_score: point.score }));
}

function filterRows(rows: Record<string, unknown>[], result: AnalysisResult, filters: { severity: string; subsystem: string; confidence: string; source: string; time: string }) {
  return rows.filter((row) => {
    if (filters.severity !== 'All' && (result.severity || '').toLowerCase() !== filters.severity.toLowerCase()) return false;
    if (filters.subsystem !== 'All' && !(result.affected_subsystem || '').toLowerCase().includes(filters.subsystem.toLowerCase().slice(0, 5))) return false;
    if (filters.confidence !== 'All') {
      const threshold = Number(filters.confidence.match(/\d+/)?.[0] || 0);
      if ((result.confidence || 0) < threshold) return false;
    }
    if (filters.source !== 'All' && result.file_detection?.source !== filters.source) return false;
    if (filters.time && !String(row.timestamp || '').toLowerCase().includes(filters.time.toLowerCase())) return false;
    return true;
  });
}

function Metric({ label, value }: { label: string; value: string | number }) {
  return <div className="mission-card metric-card"><span>{label}</span><strong>{value}</strong></div>;
}

function SubsystemCards({ result }: { result: AnalysisResult }) {
  const subsystems = ['Power', 'Battery', 'Thermal', 'ADCS', 'Communications', 'Payload', 'OBC', 'Unknown'];
  return (
    <div className="subsystem-grid">
      {subsystems.map((name) => {
        const active = (result.affected_subsystems || [result.affected_subsystem || '']).join(' ').toLowerCase().includes(name.toLowerCase().slice(0, 5));
        return (
          <div key={name} className={`mission-card subsystem-card ${active ? 'active' : ''}`}>
            <span>{name}</span>
            <strong>{active ? result.severity || 'Watch' : 'Nominal'}</strong>
            <p>{active ? result.recommended_checks?.[0] || 'Review subsystem telemetry.' : 'No current anomaly signal.'}</p>
          </div>
        );
      })}
    </div>
  );
}

function Recommendations({ result }: { result: AnalysisResult }) {
  const actions = result.recommended_corrective_actions || result.recommendations?.engineering_actions || [];
  return (
    <div className="mission-card">
      <h2>Recommendations</h2>
      <ul className="action-list">
        {actions.map((action) => <li key={action}>{action}</li>)}
        {!actions.length && <li>Continue monitoring and compare this pass with the previous nominal pass.</li>}
      </ul>
    </div>
  );
}

function EvidencePanel({ result }: { result: AnalysisResult }) {
  return (
    <div className="mission-card">
      <h2>Evidence panel</h2>
      <p>{result.evidence || result.reason || 'No single fault pattern was strong enough to name.'}</p>
      <ul className="action-list">
        {(result.feature_evidence || []).slice(0, 6).map((item) => <li key={item.feature}>{item.feature}: {item.direction}</li>)}
        {!result.feature_evidence?.length && <li>Channels checked: {(result.channels_checked || []).slice(0, 8).join(', ') || 'No mapped telemetry channels.'}</li>}
      </ul>
    </div>
  );
}

function UncertaintyPanel({ result }: { result: AnalysisResult }) {
  const limitations = result.telemetry_readiness?.limitations || result.channels_not_checked || [];
  return (
    <div className="mission-card">
      <h2>Uncertainty panel</h2>
      <p>Uncertainty: {result.uncertainty || 'unknown'}. Confidence is capped below 100% and depends on available channels.</p>
      <ul className="action-list">
        {limitations.map((item) => <li key={item}>{item}</li>)}
        {!limitations.length && <li>No major channel limitations were reported by the readiness check.</li>}
      </ul>
    </div>
  );
}

function ReportButtons({ result }: { result: AnalysisResult }) {
  async function download(format: 'json' | 'csv' | 'pdf') {
    if (result.analysis_id) {
      await downloadStoredReport(result.analysis_id, format);
      return;
    }
    if (format === 'json') {
      downloadBlob(JSON.stringify(result, null, 2), 'application/json', 'satlog-doctor-analysis.json');
    }
    if (format === 'csv') {
      const rows = result.error_rows || [];
      const headers = Object.keys(rows[0] || { message: 'No anomaly rows' });
      const csv = [headers.join(','), ...rows.map((row) => headers.map((key) => JSON.stringify(row[key] ?? '')).join(','))].join('\n');
      downloadBlob(csv, 'text/csv', 'satlog-doctor-anomaly-rows.csv');
    }
  }
  return (
    <div className="mission-card report-actions">
      <h2>Download engineering report</h2>
      <button className="secondary-button" onClick={() => download('csv')}>Download CSV</button>
      <button className="secondary-button" onClick={() => download('pdf')} disabled={!result.analysis_id}>Download PDF</button>
      <button className="secondary-button" onClick={() => download('json')}>Download JSON</button>
    </div>
  );
}

function ReadinessGrid({ result }: { result: AnalysisResult }) {
  const readiness = result.telemetry_readiness;
  const checks = [
    ['Timestamp found', readiness?.timestamp_found],
    ['Telemetry values found', readiness?.telemetry_values_found],
    ['Anomaly labels found', readiness?.anomaly_labels_found],
    ['Subsystem columns found', readiness?.subsystem_columns_found],
    ['Battery columns found', readiness?.battery_columns_found],
    ['Communication columns found', readiness?.communication_columns_found],
    ['ADCS columns found', readiness?.adcs_columns_found],
    ['RUL labels found', readiness?.rul_labels_found]
  ];
  return (
    <>
      <div className="status-grid">
        {checks.map(([label, ok]) => <Metric key={String(label)} label={String(label)} value={ok ? 'Yes' : 'No'} />)}
      </div>
      <p>Can diagnose: {(readiness?.diagnosable_faults || ['generic unknown anomalies']).join(', ')}.</p>
      <p>Missing important columns: {(readiness?.missing_important_columns || []).join(', ') || 'None reported'}.</p>
    </>
  );
}

function supportedFailureTime(result: AnalysisResult) {
  return result.time_until_serious_failure?.supported
    ? result.time_until_serious_failure?.estimate || result.rul?.estimate || 'Insufficient evidence'
    : 'Insufficient evidence to estimate time till serious failure.';
}

function downloadBlob(content: string, type: string, filename: string) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

function DetailsPanel({ row, result, onClose }: { row: Record<string, unknown>; result: AnalysisResult; onClose: () => void }) {
  return (
    <aside className="side-panel">
      <button className="close-button" onClick={onClose}>Close</button>
      <h2>Anomaly details</h2>
      <dl>
        <dt>Timestamp</dt><dd>{String(row.timestamp || 'Unknown')}</dd>
        <dt>Detected anomaly</dt><dd>{String(row.likely_fault || result.likely_error_type || 'Diagnosis uncertain')}</dd>
        <dt>Likely subsystem</dt><dd>{String(row.affected_subsystem || result.affected_subsystem || 'Unknown subsystem')}</dd>
        <dt>Confidence</dt><dd>{Math.min(Number(row.confidence ?? result.confidence ?? 0), 99)}%</dd>
      </dl>
      <h3>Evidence</h3>
      <p>{result.supporting_evidence?.join(' ') || result.evidence}</p>
      <h3>Explanation</h3>
      <p>{result.explanation}</p>
      <h3>Possible causes</h3>
      <ul>{((row.possible_causes as string[]) || result.possible_causes || []).map((cause) => <li key={cause}>{cause}</li>)}</ul>
      <h3>Recommended actions</h3>
      <ul>{((row.recommended_checks_actions as string[]) || result.recommended_corrective_actions || []).map((action) => <li key={action}>{action}</li>)}</ul>
      <h3>Time till serious failure</h3>
      <p>{String(row.time_till_serious_failure || supportedFailureTime(result))}</p>
      <h3>Feature importance</h3>
      <ul>{(result.feature_evidence || []).map((item) => <li key={item.feature}>{item.feature}: {(item.importance * 100).toFixed(0)}%</li>)}</ul>
      <h3>Raw telemetry</h3>
      <pre>{JSON.stringify(row, null, 2)}</pre>
    </aside>
  );
}
