#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
exec python3 /tests/grade.py frontend/apps/viewer/src/lib/layers.js node harness.mjs
