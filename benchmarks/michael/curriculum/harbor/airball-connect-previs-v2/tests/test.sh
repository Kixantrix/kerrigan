#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
exec python3 /tests/grade.py specs/projects/airball-dvr/previs/connect.css,specs/projects/airball-dvr/previs/connect.html browser harness.mjs
