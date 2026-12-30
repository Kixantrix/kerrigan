#!/bin/bash
# Mac Glimmer (Splash 1.9.3, Meta INT4 + BF16 DFlash2 draft, 262K) Copilot CLI BYOK v30 8-task at low and medium; VM off during
# inference (deferred grading), then grade, then restore local.qwen4-mtplx. Run under caffeinate -i.
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files; C=$F/controllers; L=$F/mac-glimmer-byok.log; G="/Users/mvh/Library/Application Support/LocalModelEval/glimmer-mac"
S=/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc; P=$S/validation-venv/bin/python
log(){ echo "$(date -u +%FT%TZ) $*" >> $L; }
launchctl bootout gui/501/local.qwen4-mtplx 2>/dev/null; log "mtplx stopped"
PATH=/opt/homebrew/bin:$PATH colima stop -p mbench >/dev/null 2>&1; log "VM stopped rc=$?"
for E in low medium; do
  ( "$G/splash/splash" serve --model local/glimmer --model-dir "$G/models/glimmer-gguf/Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf" --draft-model "$G/models/glimmer-assistant" --port 8801 --max-context 262144 --language-only --no-webui --served-model-name glimmer --default-reasoning-effort $E > "$G/splash-$E.log" 2>&1 & )
  for i in $(seq 1 120); do curl -s -m3 127.0.0.1:8801/v1/models | grep -q glimmer && break; sleep 5; done
  log "splash $E ready: $(curl -s -m3 127.0.0.1:8801/v1/models | head -c 120)"
  python3 /Users/mvh/.copilot/repos/copilot-worktrees/kerrigan/kixantrix-verbose-enigma/benchmarks/michael/executor/controllers/mac_preflight.py 8801 > $F/mac-glimmer-preflight-$E.json 2>&1; log "preflight rc=$?"
  cd $F/native-v30
  export DOCKER_HOST=unix://$HOME/.colima/mbench/docker.sock DOCKER_CONFIG=$S/docker-buildkit-v10 PYTHONPATH=. MB_BYOK_SAFETY=mbr5-v30-safety MB_BYOK_REPO=$F/native-v30
  PATH=$F/docker-shim:$PATH timeout 21600 $P $C/byok_cohort.py mbr6-tune-byok-v30-glimmer-mac-splash-$E glimmer http://127.0.0.1:8801/v1 'localhost:8801' $C/local_tasks_sweep8.json --defer >> $L 2>&1
  echo "$(python3 -c 'import time;print(int(time.time()*1000))')" > $F/mac-glimmer-released-$E.txt
  kill $(lsof -nP -iTCP:8801 -sTCP:LISTEN -t) 2>/dev/null; sleep 8
done
log "inference done; starting VM"
PATH=/opt/homebrew/bin:$PATH /Users/mvh/.copilot/repos/copilot-worktrees/kerrigan/kixantrix-verbose-enigma/benchmarks/michael/executor/controllers/mbench_vm.sh start > /dev/null 2>&1
cd $F/native-v30; export DOCKER_HOST=unix://$HOME/.colima/mbench/docker.sock DOCKER_CONFIG=$S/docker-buildkit-v10 PYTHONPATH=.
for E in low medium; do $P $C/byok_finalize.py mbr6-tune-byok-v30-glimmer-mac-splash-$E glimmer $(cat $F/mac-glimmer-released-$E.txt) >> $L 2>&1; done
launchctl bootstrap gui/501 $HOME/Library/LaunchAgents/local.qwen4-mtplx.plist; log "mtplx bootstrap rc=$?"
for i in $(seq 1 60); do curl -s -m3 127.0.0.1:8090/health | grep -q '"ok":true' && break; sleep 5; done
log "mtplx health: $(curl -s -m3 127.0.0.1:8090/health | head -c 120)"
log "MAC GLIMMER CHAIN END"
