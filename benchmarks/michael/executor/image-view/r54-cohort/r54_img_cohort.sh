#!/bin/bash
# r54 image cohort from the Mac harness (coordinator rulings 2027-01-02). Tasks: airball-shared-switch-v2,
# airball-connect-previs-v2, voxel-ring-occlusion-v3. Source nv31r54 (1b74f0af), safety mbr7-v31r54-mac-safety.
#  - cloud: claude-sonnet-5.5, claude-opus-5.5, gpt-6.2-sol, gemini-4-neon; 2 repeats (two roots each), native cloud rows
#    (Copilot CLI built-in view tool); models in parallel, repeats sequential.
#  - local: Nano E+vision on ai-02 via BYOK (ai-02 bench proxy :8772, high effort, --vision 8); 2 repeats in parallel.
#    Harness host = Mac (v30-style cross-host), disclosed; pass rates comparable across hosts, timings not.
#    Nano concurrency: up to 2 bench streams, sharing the server with the live Clanker endpoint (:8790).
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files
P=/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc/validation-venv/bin/python
cd $F/nv31r54
export DOCKER_HOST=unix://$HOME/.colima/mbench/docker.sock DOCKER_CONFIG=/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc/docker-buildkit-v10 PYTHONPATH=. MB_BYOK_SAFETY=mbr7-v31r54-mac-safety MB_BYOK_REPO=$F/nv31r54 PYTHONDONTWRITEBYTECODE=1
for m in claude-sonnet-5.5 gpt-6.2-sol gemini-4-neon claude-opus-5.5; do
  ( for r in 1 2; do timeout 21600 $P $F/controllers/byok_cohort.py mbr7-v31r54-cloud-img-$m-r$r $m - - $F/img3v.json > $F/r54/cloud-$m-r$r.log 2>&1; done ) &
done
for r in 1 2; do
  timeout 21600 $P $F/controllers/byok_cohort.py mbr7-v31r54-img-nano-fracEvis-mac-r$r nemochonk-nano-95b-a7b-preview \
    http://100.102.141.104:8772/v1 '*:8772' $F/img3v.json --vision 8 > $F/r54/nano-Evis-r$r.log 2>&1 &
done
wait; echo "r54 image cohort done $(date -u +%FT%TZ)" >> $F/r54/cohort.log
