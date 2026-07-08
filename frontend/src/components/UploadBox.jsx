import React from 'react';
import { FileUp } from 'lucide-react';

export default function UploadBox({ file, onFile }) {
  return (
    <label className="upload-box">
      <FileUp size={26} />
      <span>{file ? file.name : 'Upload telemetry, packet, catalogue, or ZIP logs'}</span>
      <input
        type="file"
        accept=".csv,.xlsx,.xls,.json,.parquet,.txt,.log,.zip,text/csv,application/json"
        onChange={(event) => onFile(event.target.files?.[0] || null)}
      />
    </label>
  );
}
