# Dataset Guide

SatLog Doctor accepts CSV, Excel, JSON, Parquet, TXT/log, and ZIP uploads. The mapper uses `config/telemetry_mapping.yaml` to recognise common channel aliases such as `VBAT`, `Battery_V`, and `BattVoltage`.

Pseudo-labels may be used only when ground-truth labels are absent. They are not treated as truth labels.
