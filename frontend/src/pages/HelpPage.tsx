export default function HelpPage() {
  return (
    <section className="page-grid">
      <div className="page-heading">
        <p className="eyebrow">Help</p>
        <h1>How to read SatLog Doctor</h1>
        <p>Plain-English guidance for students, CubeSat teams, and operators.</p>
      </div>
      <div className="mission-card prose-card">
        <h2>Confidence and uncertainty</h2>
        <p>Confidence tells you how strongly the AI evidence supports the result. High uncertainty means the system is deliberately cautious.</p>
        <h2>Time until serious failure</h2>
        <p>Displayed only when the backend has evidence. Otherwise the app says insufficient evidence.</p>
        <h2>Normal rows</h2>
        <p>Normal rows are hidden by default so engineers can focus on suspicious telemetry.</p>
      </div>
    </section>
  );
}
