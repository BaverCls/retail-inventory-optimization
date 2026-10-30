# System integration tests

Reserved for cross-module contract and system tests after interfaces are agreed.
Do not fabricate domain payloads to populate this directory.

The current health test is in `backend/tests/test_health.py`. Run it from the
root with `.\.venv\Scripts\python.exe -m pytest backend/tests` after installation.
Frontend validation is `npm.cmd run build` in `frontend/`; it includes typecheck.
Module owners keep implementation tests with their own modules.
