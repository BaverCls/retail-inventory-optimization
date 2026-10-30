# System integration tests

Reserved for cross-module contract and system tests after interfaces are agreed.
Do not fabricate domain payloads to populate this directory.

CENG-2 leads final system integration and testing under finalized Progress Report
No. 1. CENG-1 retains tests for its data pipeline, analytical implementations, and
supporting software; IE-1/IE-2 confirm methodological and operational evaluation
requirements. Existing tests are preserved.

The current health test is in `backend/tests/test_health.py`. Run it from the
root with `.\.venv\Scripts\python.exe -m pytest backend/tests` after installation.
Frontend validation is `npm.cmd run build` in `frontend/`; it includes typecheck.
Frontend interaction tests run with `npm.cmd test` in `frontend/` on Node 22.12+.
Module owners keep implementation tests with their own modules.
