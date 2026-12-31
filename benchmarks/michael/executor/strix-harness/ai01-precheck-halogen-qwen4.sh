#!/bin/bash
# Stopping the ai-01 brain (halogen-qwen4) requires clanker-voice idle: /healthz calls == 0.
# Since 2026-12-31 (user direction) Clanker is stopped and disabled; then there is no live voice use to protect.
if [ "$(systemctl is-active clanker-voice)" != active ] && [ "$(systemctl is-enabled clanker-voice 2>/dev/null)" = disabled ]; then exit 0; fi
curl -s -m 5 http://100.78.2.50:8766/healthz | python3 -c "import json,sys; sys.exit(0 if json.load(sys.stdin).get(\"calls\") == 0 else 1)"
