#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
exec python3 /tests/grade.py prototype/js/renderer.js,prototype/js/scene.js node harness.mjs
