import { ArrowDownTrayIcon, CpuChipIcon, CubeTransparentIcon, PuzzlePieceIcon, ShieldCheckIcon } from "@heroicons/react/24/outline";
import { Link } from "react-router-dom";

const desktopBuilds = [
  {
    family: "Windows",
    builds: [
      { name: "Windows 11 / 10", arch: "x64", format: ".exe installer" },
      { name: "Windows 11", arch: "ARM64", format: ".msix package" },
      { name: "Portable Windows", arch: "x64", format: ".zip" }
    ]
  },
  {
    family: "macOS",
    builds: [
      { name: "macOS Apple Silicon", arch: "arm64", format: ".dmg" },
      { name: "macOS Intel", arch: "x64", format: ".dmg" },
      { name: "macOS Universal", arch: "universal", format: ".pkg" }
    ]
  },
  {
    family: "Linux",
    builds: [
      { name: "Ubuntu / Debian", arch: "x64", format: ".deb" },
      { name: "Fedora / RHEL", arch: "x64", format: ".rpm" },
      { name: "Any Linux", arch: "x64", format: "AppImage" },
      { name: "Server / lab machine", arch: "multi-arch", format: "Docker Compose" }
    ]
  }
];

const extensions = [
  ["Yamcs Telemetry Bridge", "Mission control adapter", "Yamcs packets, parameter streams, event logs", "POST /api/telemetry/ingest"],
  ["OpenC3 COSMOS Extension", "Command/telemetry bridge", "COSMOS target packets and decoded values", "SatLog telemetry JSON rows"],
  ["NASA Open MCT Panel", "Operator UI extension", "Open MCT telemetry objects", "Anomaly cards and report links"],
  ["MQTT Listener", "Streaming connector", "Topic payloads from ground software", "Buffered telemetry log batches"],
  ["Kafka / RabbitMQ Workers", "High-throughput ingestion", "Telemetry queues and event streams", "Normalised SatLog Doctor datalogs"],
  ["CSV Watch Folder", "Ground-station utility", "New .csv, .log, .parquet files", "Automatic readiness check and analysis"]
];

const pipelineSteps = [
  "Receive telemetry from a log file, ground-station folder, or telemetry app extension.",
  "Standardise different column names into one spacecraft-health schema.",
  "Run a readiness check so the app knows what it can and cannot diagnose.",
  "Compare telemetry patterns with local trained models and calibrated baselines.",
  "Return anomaly rows, likely subsystem, evidence, uncertainty, and next engineering actions."
];

export default function DownloadPortalPage() {
  return (
    <main className="download-portal">
      <nav className="download-nav">
        <div className="download-brand">
          <span>SD</span>
          <strong>SatLog Doctor</strong>
        </div>
        <div>
          <a href="#downloads">Downloads</a>
          <a href="#extensions">Extensions</a>
          <a href="#pipeline">How it works</a>
          <Link to="/app">Open Web App</Link>
        </div>
      </nav>

      <section className="download-hero">
        <div>
          <p className="eyebrow">Satellite Health AI Desktop + Connectors</p>
          <h1>Download the app that turns telemetry logs into engineering answers.</h1>
          <p>
            SatLog Doctor standardises CubeSat, PocketQube, and custom telemetry logs, detects anomaly rows,
            explains likely subsystem faults, and shows uncertainty instead of guessing.
          </p>
          <div className="hero-actions">
            <a className="primary-button" href="#downloads">
              <ArrowDownTrayIcon />
              Choose your platform
            </a>
            <Link className="secondary-button" to="/app/upload">Try web analysis</Link>
          </div>
        </div>

        <div className="mission-console-preview">
          <div className="console-topline">
            <span>MISSION HEALTH</span>
            <strong>82 / 100</strong>
          </div>
          <div className="console-row critical">
            <span>Battery thermal anomaly</span>
            <strong>High</strong>
          </div>
          <div className="console-row">
            <span>Subsystem</span>
            <strong>EPS / Battery</strong>
          </div>
          <div className="console-row">
            <span>Evidence</span>
            <strong>Temp rise + voltage drop</strong>
          </div>
          <div className="console-row muted">
            <span>RUL</span>
            <strong>Insufficient evidence</strong>
          </div>
        </div>
      </section>

      <section id="downloads" className="download-section">
        <div className="section-kicker">
          <CpuChipIcon />
          <div>
            <p className="eyebrow">Desktop downloads</p>
            <h2>Builds for lab laptops, ground stations, and server machines.</h2>
          </div>
        </div>
        <div className="download-grid">
          {desktopBuilds.map((platform) => (
            <article className="download-card" key={platform.family}>
              <h3>{platform.family}</h3>
              {platform.builds.map((build) => (
                <div className="build-row" key={`${platform.family}-${build.name}-${build.arch}`}>
                  <div>
                    <strong>{build.name}</strong>
                    <span>{build.arch} · {build.format}</span>
                  </div>
                  <a href="/downloads/satlog-doctor-release-manifest.txt" download>
                    Download
                  </a>
                </div>
              ))}
            </article>
          ))}
        </div>
        <p className="download-note">
          This local build includes download manifests. Signed binaries should be attached from CI release artifacts before public distribution.
        </p>
      </section>

      <section id="extensions" className="download-section">
        <div className="section-kicker">
          <PuzzlePieceIcon />
          <div>
            <p className="eyebrow">Telemetry app extensions</p>
            <h2>Connect the apps that already receive telemetry logs.</h2>
          </div>
        </div>
        <div className="extension-grid">
          {extensions.map(([name, type, receives, output]) => (
            <article className="extension-card" key={name}>
              <CubeTransparentIcon />
              <h3>{name}</h3>
              <p>{type}</p>
              <dl>
                <dt>Receives</dt>
                <dd>{receives}</dd>
                <dt>Sends to</dt>
                <dd>{output}</dd>
              </dl>
              <a href="/downloads/extensions/telemetry-extension-manifest.txt" download>
                Download extension manifest
              </a>
            </article>
          ))}
        </div>
      </section>

      <section id="pipeline" className="download-section pipeline-section">
        <div className="section-kicker">
          <ShieldCheckIcon />
          <div>
            <p className="eyebrow">How diagnosis works</p>
            <h2>Not exact-value matching. Pattern comparison after standardisation.</h2>
          </div>
        </div>
        <ol className="pipeline-list">
          {pipelineSteps.map((step) => <li key={step}>{step}</li>)}
        </ol>
      </section>
    </main>
  );
}
