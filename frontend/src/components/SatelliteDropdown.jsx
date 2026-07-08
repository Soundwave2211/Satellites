import React from 'react';

export default function SatelliteDropdown({ value, onChange }) {
  return (
    <label className="field">
      <span>Satellite type</span>
      <select value={value} onChange={(event) => onChange(event.target.value)}>
        <option>CubeSat</option>
        <option>PocketQube</option>
        <option>Custom satellite</option>
      </select>
    </label>
  );
}

