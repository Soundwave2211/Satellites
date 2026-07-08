export default function SettingsPage() {
  return (
    <section className="page-grid">
      <div className="page-heading">
        <p className="eyebrow">Settings</p>
        <h1>Operator preferences</h1>
        <p>Configure how SatLog Doctor displays telemetry, thresholds, exports, and language.</p>
      </div>
      <div className="settings-grid">
        {['Theme', 'Telemetry units', 'Window length', 'Confidence threshold', 'Risk threshold', 'Export preferences', 'Language'].map((label) => (
          <label className="mission-card field" key={label}>
            <span>{label}</span>
            <input placeholder="Default" />
          </label>
        ))}
      </div>
    </section>
  );
}

