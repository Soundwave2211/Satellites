import React from 'react';
import { CheckCircle2, HelpCircle, XCircle } from 'lucide-react';
import ErrorTimeline from './ErrorTimeline.jsx';
import ExplanationCard from './ExplanationCard.jsx';
import SeverityBadge from './SeverityBadge.jsx';

export default function ResultsPanel({ result }) {
  if (!result) {
    return (
      <div className="results-panel empty-state">
        <HelpCircle size={28} />
        <h2>Results will appear here</h2>
        <p>Upload a telemetry log and run analysis to see health score, fault diagnosis, confidence, uncertainty, and only the rows that look anomalous.</p>
      </div>
    );
  }

  const detected = result.error_detected;
  return (
    <div className="results-panel">
      <section className="result-summary">
        <div className={detected ? 'state-icon state-bad' : 'state-icon state-good'}>
          {detected ? <XCircle size={26} /> : <CheckCircle2 size={26} />}
        </div>
        <div>
          <p className="eyebrow">{result.satellite_type}</p>
          <h2>{detected ? result.likely_error_type : 'Telemetry appears normal within available channels'}</h2>
          <p>{result.uncertainty === 'high' ? 'I am not sufficiently confident. Review the evidence before acting.' : result.affected_part}</p>
        </div>
        <SeverityBadge severity={result.severity} />
      </section>

      <section className="metric-row">
        <div><span>Health score</span><strong>{result.overall_health_score}/100</strong></div>
        <div><span>Confidence</span><strong>{result.confidence}%</strong></div>
        <div><span>Uncertainty</span><strong>{result.uncertainty}</strong></div>
      </section>

      <section className="metric-row">
        <div><span>Subsystem</span><strong>{result.affected_subsystem}</strong></div>
        <div><span>Input type</span><strong>{result.file_detection?.data_type || 'Unknown'}</strong></div>
        <div><span>Source</span><strong>{result.file_detection?.source || 'Custom telemetry logs'}</strong></div>
      </section>

      <ExplanationCard result={result} />

      <section className="explanation compact">
        <h3>Time until serious failure</h3>
        <p>{result.time_until_serious_failure?.supported ? result.time_until_serious_failure?.estimate : 'Insufficient evidence to estimate time till serious failure.'}</p>
        <h3>Why</h3>
        <p>{result.time_until_serious_failure?.reason || 'The available data does not support a reliable forecast.'}</p>
      </section>

      <section>
        <h3>Anomaly timeline</h3>
        <ErrorTimeline timeline={result.timeline} />
      </section>

      <section>
        <h3>Error rows only ({result.only_error_rows_count || 0})</h3>
        <div className="table-wrap">
          {(result.anomalous_rows || []).length ? <table>
            <thead>
              <tr>
                {Object.keys(result.anomalous_rows?.[0] || {}).map((key) => <th key={key}>{key}</th>)}
              </tr>
            </thead>
            <tbody>
              {(result.anomalous_rows || []).map((row, index) => (
                <tr key={index}>
                  {Object.values(row).map((value, cell) => (
                    <td key={cell}>{typeof value === 'number' ? value.toFixed(4) : String(value)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table> : <p className="empty-table">No rows crossed the anomaly threshold.</p>}
        </div>
      </section>
    </div>
  );
}
