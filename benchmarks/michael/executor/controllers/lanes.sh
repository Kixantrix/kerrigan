#!/bin/bash
# usage: lanes.sh ALIAS MODEL PORT SPLITPREFIX N [extra byok_cohort args...]  (run as mbench inside the slice via mb_run.sh)
# Queue modes: MB_QUEUE_URL set -> cross-host queue server; else $C/queue-ALIAS.json -> local shared queue; else pre-split lanes.
# MODEL_HOST (default the ai-02 tailnet IP) is where the bench proxy for PORT listens.
A=$1; M=$2; PORT=$3; S=$4; N=$5; shift 5
P=/srv/mbench/opt/validation-venv/bin/python; C=/srv/mbench/controllers; Q=$C/queue-$A.json; MH=${MB_MODEL_HOST:-100.102.141.104}
for ((i=0;i<N;i++)); do
  if [ -n "${MB_QUEUE_URL:-}" ]; then T=$C/tasks_placeholder.json; X=(--queue-url "$MB_QUEUE_URL")
  elif [ -f "$Q" ]; then T=$Q; X=(--queue "$Q"); else T=$C/${S}_$i.json; X=(); fi
  MB_QUEUE_WORKER=$(hostname)-$i MB_QUEUE_BASIS="$(cat "$Q.basis" 2>/dev/null)" MB_QUEUE_WORKERS=$N $P $C/byok_cohort.py $A $M http://$MH:$PORT/v1 "*:$PORT" "$T" "${X[@]}" "$@" > /srv/mbench/logs/$A-$(hostname)-lane$i.log 2>&1 &
done
wait; echo "lanes done $(date -u +%FT%TZ)"
