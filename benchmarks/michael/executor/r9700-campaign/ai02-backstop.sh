#!/bin/bash
# Michael Bench campaign hang guard (ai-02): stop bench servers on the iGPU and restore Flash-Next Halogen if it is not running.
for c in crucible-nano crucible-fn hy-llama; do podman stop -t 60 $c 2>/dev/null; done
systemctl --user is-active -q halogen || systemctl --user start halogen
echo "$(date -u +%FT%TZ) backstop ran; halogen $(systemctl --user is-active halogen)" >> /srv/cache/mb-ai02-backstop.log
