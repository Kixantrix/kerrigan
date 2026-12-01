#!/bin/bash
# v22 Mac launcher. usage: mac_window_v22.sh ROOT READY_JSON ACCEPT_JSON LEASE_SHA256 DEADLINE_EPOCH END_EPOCH
# 1. Prebinds itself (pid/argv/start) in <owned>/<ROOT>-launcher.json BEFORE any settings entry.
# 2. Starts the driver ONLY if, before DEADLINE (rechecked on the wall clock even when files already exist):
#    READY {max_response_tokens_readback: int 32768, root, leaseSha256, finite atMs in [launcher start, now]}  (owner readback)
#    ACCEPT {coordinatorAccepted: true, root, leaseSha256, readySha256 == sha256(READY), finite atMs >= READY.atMs, <= now}
#    and neither <root>/stop.json nor <READY dir>/admissions-closed.json exists (checked before and after validation).
#    Otherwise the driver stays closed (no HTTP). The launcher remains the parent of timeout -> driver.
set -u
F=/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files; C=$F/controllers
S=/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc
ROOT=$1 READY=$2 ACCEPT=$3 LEASE=$4 DEADLINE_EPOCH=$5 END_EPOCH=$6
START_MS=$(python3 -c "import time;print(int(time.time()*1000))")
python3 - "$S/$ROOT-launcher.json" "$$" "$START_MS" "$ROOT" "$LEASE" "$0" "$@" <<'PY' || exit 4
import json, os, sys
path, pid, start, root, lease, *argv = sys.argv[1:]
fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
os.write(fd, json.dumps({"pid": int(pid), "startMs": int(start), "root": root, "leaseSha256": lease, "argv": argv}).encode())
os.fsync(fd); os.close(fd)
PY
# Shared grading marker: exclusive create (an existing marker is refused, never overwritten); cleanup unlinks it
# only if its exact bytes are still our own binding (root, lease, launcher pid/start).
MARKER=$S/mac-window-active.json
OWN=$(printf '{"root":"%s","leaseSha256":"%s","launcherPid":%s,"startMs":%s}' "$ROOT" "$LEASE" "$$" "$START_MS")
python3 - "$MARKER" "$OWN" <<'PY' || { echo "shared marker already present: refusing"; exit 5; }
import os, sys
fd = os.open(sys.argv[1], os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
os.write(fd, sys.argv[2].encode()); os.fsync(fd); os.close(fd)
PY
release_marker() {
  python3 - "$MARKER" "$OWN" <<'PY'
import os, sys
try:
    if open(sys.argv[1], "rb").read() == sys.argv[2].encode():
        os.unlink(sys.argv[1])
    else:
        print("marker not ours; left in place")
except FileNotFoundError:
    print("marker already absent")
PY
}
trap release_marker EXIT
python3 - "$READY" "$ACCEPT" "$ROOT" "$LEASE" "$START_MS" "$DEADLINE_EPOCH" "$S/$ROOT/stop.json" <<'PY' || { echo "gate not satisfied by deadline: driver stays closed"; exit 3; }
import hashlib, json, math, os, sys, time
ready, accept, root, lease, start, deadline, stop = sys.argv[1:]
start, deadline = int(start), int(deadline)
closed = os.path.join(os.path.dirname(ready), "admissions-closed.json")   # owner closed this epoch: never reopen
def load(p):
    try: return open(p, "rb").read()
    except OSError: return None
def stamp(v, low):
    return (type(v) in (int, float) and not isinstance(v, bool) and math.isfinite(v)
            and low <= v <= time.time() * 1000)
def shut():
    return os.path.exists(stop) or os.path.exists(closed)
while time.time() <= deadline:
    if shut(): sys.exit(1)
    r, a = load(ready), load(accept)
    if r and a:
        try: R, A = json.loads(r), json.loads(a)
        except ValueError: sys.exit(1)
        if not (isinstance(R, dict) and isinstance(A, dict)): sys.exit(1)
        ok = (type(R.get("max_response_tokens_readback")) is int and R["max_response_tokens_readback"] == 32768
              and R.get("root") == root and R.get("leaseSha256") == lease and stamp(R.get("atMs"), start)
              and A.get("coordinatorAccepted") is True and A.get("root") == root and A.get("leaseSha256") == lease
              and A.get("readySha256") == hashlib.sha256(r).hexdigest()
              and stamp(A.get("atMs"), start) and A["atMs"] >= R["atMs"])
        if not ok or shut(): sys.exit(1)
        sys.exit(0 if time.time() <= deadline else 1)      # wall-clock recheck after validation
    time.sleep(0.5)
sys.exit(1)
PY
echo "gate satisfied $(date -u +%T.%N)"
cd $F/native-conc
DOCKER_HOST=unix://$HOME/.colima/default/docker.sock MB_LOCAL_TASKS=local_tasks_v22.json PYTHONPATH=.:$C \
  /usr/bin/timeout $(( END_EPOCH - $(date +%s) )) $S/validation-venv/bin/python $C/local_window_controller.py run --root $S/$ROOT; echo "run exit $?"
pgrep -fl "caffeinate -i -w" || echo "no caffeinate remains"
