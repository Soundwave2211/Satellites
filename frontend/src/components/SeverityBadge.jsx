import React from 'react';

export default function SeverityBadge({ severity }) {
  const key = (severity || 'unknown').toLowerCase();
  return <span className={`severity severity-${key}`}>{severity || 'Unknown'}</span>;
}

