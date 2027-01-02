#!/bin/bash
set -uo pipefail
mkdir -p /logs/verifier
exec python3 /tests/grade.py frontend/apps/admin/src/routes/AppMenu.svelte,frontend/apps/admin/src/routes/PictureQuality.svelte,frontend/apps/admin/src/routes/Viewers.svelte,frontend/packages/ui-kit/src/components/Switch.svelte,frontend/packages/ui-kit/src/index.js browser harness.mjs
