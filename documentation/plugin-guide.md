# Plugin Guide

Plugin interfaces live in `backend/src/plugins/base.py`.

Plugins may add:

- telemetry parsers
- satellite profiles
- models
- recommendation rules
- report templates

Place trusted plugin packages under the top-level `plugins/` directory and register them through `backend/src/plugins/manager.py`.
