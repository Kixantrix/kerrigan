#!/bin/bash
# Mac MTPLX (standing local.qwen4-mtplx, :8090) Copilot CLI BYOK v30 tune: bench VM off during inference,
# deferred grading after release. Run the whole chain under caffeinate -i.
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files; C=$F/controllers; L=$F/mac-byok.log
S=/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc; P=$S/validation-venv/bin/python
A=${1:-mbr5-tune-byok-v30-mac-mtplx}; T=${2:-$C/local_tasks_sweep8.json}
log(){ echo "$(date -u +%FT%TZ) $*" >> $L; }
/opt/homebrew/bin/colima stop -p mbench >/dev/null 2>&1; log "bench VM stopped rc=$?"
python3 /Users/mvh/.copilot/repos/copilot-worktrees/kerrigan/kixantrix-verbose-enigma/benchmarks/michael/executor/controllers/mac_preflight.py 8090 > $F/mac-byok-preflight-$A.json 2>&1
rc=$?; log "preflight rc=$rc $(python3 -c "import json;print(json.load(open('$F/mac-byok-preflight-$A.json'))['refusals'])" 2>&1)"
if [ $rc -ne 0 ]; then log "REFUSED"; PATH=/opt/homebrew/bin:$PATH /Users/mvh/.copilot/repos/copilot-worktrees/kerrigan/kixantrix-verbose-enigma/benchmarks/michael/executor/controllers/mbench_vm.sh start >/dev/null 2>&1; exit 3; fi
cd $F/native-v30
export DOCKER_HOST=unix://$HOME/.colima/mbench/docker.sock DOCKER_CONFIG=$S/docker-buildkit-v10 PYTHONPATH=. MB_BYOK_SAFETY=mbr5-v30-safety MB_BYOK_REPO=$F/native-v30
timeout 28800 $P $C/byok_cohort.py $A qwen4-35b-a3b http://127.0.0.1:8090/v1 'localhost:8090' $T --defer >> $L 2>&1
REL=$(python3 -c "import time;print(int(time.time()*1000))"); log "inference done; released $REL; health $(curl -s -m3 127.0.0.1:8090/health | head -c 60)"
PATH=/opt/homebrew/bin:$PATH /Users/mvh/.copilot/repos/copilot-worktrees/kerrigan/kixantrix-verbose-enigma/benchmarks/michael/executor/controllers/mbench_vm.sh start >/dev/null 2>&1; log "bench VM started rc=$?"
$P $C/byok_finalize.py $A qwen4-35b-a3b $REL >> $L 2>&1
log "MAC BYOK END $A"
