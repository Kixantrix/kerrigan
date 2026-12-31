#!/bin/bash
# Waits for the 1M code-edit retry, then a fresh Crucible 4 x 262144 (default cache settings) for the retention test:
# 8 distinct sessions of ~120K tokens (more than the 4 slots), then resend all 8.
for i in $(seq 360); do systemctl --user is-active -q tc-depth-a2 || break; sleep 10; done
journalctl --user -u cr-nano --no-pager -o cat | grep "^crucible_turn" > ~/nc/tc-depth-turns-all.jsonl
cd ~/nc; ~/nc/cr_serve.sh --ctx 262144 --streams 4 >/dev/null 2>&1
python3 tc_retention.py http://127.0.0.1:8790/v1 nemochonk-nano-95b-a7b-preview 8 90000 > tc-retention.jsonl 2>&1
journalctl --user -u cr-nano --no-pager -o cat | grep -E "^crucible_turn|fit|evict|shrink" | tail -60 > tc-retention-crucible.log
echo "{\"done\":true}" >> tc-retention.jsonl
