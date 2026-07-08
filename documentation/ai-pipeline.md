# AI Pipeline

The training path standardises datasets, detects available labels, trains tabular and sequence models, calibrates supported classifier probabilities, and saves artifacts in `backend/saved_models`.

The inference path maps uploaded telemetry into the common schema, computes anomaly/model outputs, combines them with the ensemble manager, applies YAML-backed rules, and returns confidence, uncertainty, diagnosis, risk, and recommendations.

If RUL/degradation labels are unavailable, the system reports risk trend only.
