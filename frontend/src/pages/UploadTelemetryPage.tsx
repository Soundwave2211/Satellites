import { useMemo, useState } from 'react';
import { useForm } from 'react-hook-form';
import { useNavigate } from 'react-router-dom';
import { CloudArrowUpIcon } from '@heroicons/react/24/outline';
import { Loader2 } from 'lucide-react';
import { analyseTelemetry } from '../api/hooks';
import { apiErrorMessage } from '../api/client';
import { saveAnalysis } from '../utils/storage';

type FormValues = {
  satelliteType: string;
};

const supportedFormats = ['CSV', 'Excel', 'JSON', 'TXT', 'ZIP', 'Parquet'];

export default function UploadTelemetryPage() {
  const navigate = useNavigate();
  const { register, watch } = useForm<FormValues>({ defaultValues: { satelliteType: 'Auto Detect' } });
  const [file, setFile] = useState<File | null>(null);
  const [resultText, setResultText] = useState('');
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const satelliteType = watch('satelliteType');

  const fileInfo = useMemo(() => {
    if (!file) return null;
    const suffix = file.name.split('.').pop()?.toUpperCase() || 'UNKNOWN';
    return {
      format: suffix,
      size: `${(file.size / 1024).toFixed(1)} KB`,
      name: file.name
    };
  }, [file]);

  function setDropped(files: FileList | null) {
    const next = files?.[0];
    if (next) setFile(next);
  }

  async function analyse() {
    if (!file) {
      setResultText('Choose a telemetry file first.');
      return;
    }
    setLoading(true);
    setProgress(12);
    setResultText('Uploading and analysing telemetry...');
    try {
      const timer = window.setInterval(() => setProgress((value) => Math.min(value + 12, 88)), 350);
      const result = await analyseTelemetry(file, satelliteType === 'Auto Detect' ? 'Custom satellite' : satelliteType);
      window.clearInterval(timer);
      setProgress(100);
      saveAnalysis({
        id: crypto.randomUUID(),
        createdAt: new Date().toISOString(),
        filename: file.name,
        satelliteType,
        result
      });
      setResultText('Analysis complete.');
      navigate('/app/analysis', { state: { result, filename: file.name, satelliteType } });
    } catch (error) {
      setResultText(apiErrorMessage(error));
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="page-grid">
      <div className="page-heading">
        <p className="eyebrow">Upload Telemetry</p>
        <h1>Upload telemetry log for analysis</h1>
        <p>Upload one CubeSat, PocketQube, or custom satellite datalog. SatLog Doctor will check what the file can diagnose, then show only suspicious rows by default.</p>
      </div>

      <div className="upload-layout">
        <div
          className="drop-zone"
          onDragOver={(event) => event.preventDefault()}
          onDrop={(event) => {
            event.preventDefault();
            setDropped(event.dataTransfer.files);
          }}
        >
          <CloudArrowUpIcon />
          <h2>{file ? file.name : 'Drop telemetry log here'}</h2>
          <p>Supported telemetry/log formats: {supportedFormats.join(', ')}. Examples: custom telemetry CSV, dataset.csv, segments.csv, packet logs.</p>
          <label className="primary-button browse-button">
            Browse files
            <input type="file" accept=".csv,.xlsx,.xls,.json,.txt,.log,.zip,.parquet" onChange={(event) => setDropped(event.target.files)} />
          </label>
        </div>

        <aside className="mission-card upload-side">
          <label className="field">
            <span>Satellite type</span>
            <select {...register('satelliteType')}>
              <option>Auto Detect</option>
              <option>CubeSat</option>
              <option>PocketQube</option>
              <option>Custom Satellite</option>
            </select>
          </label>

          <div className="detected-list">
            <Info label="Detected format" value={fileInfo?.format || 'Waiting for file'} />
            <Info label="Detected satellite" value={satelliteType === 'Auto Detect' ? 'Will infer from file if available' : satelliteType} />
            <Info label="Telemetry readiness check" value="Returned after analysis" />
            <Info label="Can diagnose" value="Returned after analysis" />
            <Info label="File size" value={fileInfo?.size || '—'} />
            <Info label="Rows" value="Returned after analysis" />
            <Info label="Columns" value="Returned after analysis" />
          </div>

          <div className="progress-track"><span style={{ width: `${progress}%` }} /></div>
          <button className="primary-button" onClick={analyse} disabled={!file || loading}>
            {loading ? <Loader2 className="spin" size={18} /> : null}
            Analyse Datalog
          </button>
          {resultText && <p className="status-line">{resultText}</p>}
        </aside>
      </div>
    </section>
  );
}

function Info({ label, value }: { label: string; value: string }) {
  return (
    <div>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}
