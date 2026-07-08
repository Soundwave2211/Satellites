import { useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import { readHistory } from '../utils/storage';

export default function HistoryPage() {
  const [params] = useSearchParams();
  const query = (params.get('q') || '').toLowerCase();
  const rows = useMemo(() => readHistory().filter((item) => {
    const text = `${item.filename} ${item.satelliteType} ${item.result.likely_error_type} ${item.result.affected_subsystem}`.toLowerCase();
    return !query || text.includes(query);
  }), [query]);
  return (
    <section className="page-grid">
      <div className="page-heading">
        <p className="eyebrow">History</p>
        <h1>Analysis history</h1>
        <p>Search by satellite, timestamp, subsystem, error, source, or confidence.</p>
      </div>
      <div className="mission-card table-wrap">
        <table>
          <thead><tr><th>Time</th><th>File</th><th>Satellite</th><th>Error</th><th>Subsystem</th><th>Confidence</th></tr></thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.id}>
                <td>{new Date(row.createdAt).toLocaleString()}</td>
                <td>{row.filename}</td>
                <td>{row.satelliteType}</td>
                <td>{row.result.likely_error_type}</td>
                <td>{row.result.affected_subsystem}</td>
                <td>{row.result.confidence}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}

