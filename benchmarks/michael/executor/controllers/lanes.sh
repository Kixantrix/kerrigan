#!/bin/bash
# usage: lanes.sh ALIAS MODEL PORT SPLITPREFIX N [extra byok_cohort args...]  (run as mbench inside the slice via mb_run.sh)
# Shared-queue mode (default for new runs, 2026-12-30): if $C/queue-ALIAS.json exists (ordered task list, longest-expected
# first), N workers each claim the next task from it; otherwise pre-split lanes from SPLITPREFIX_i.json.
A=$1; M=$2; PORT=$3; S=$4; N=$5; shift 5
P=/srv/mbench/opt/validation-venv/bin/python; C=/srv/mbench/controllers; Q=$C/queue-$A.json
for ((i=0;i<N;i++)); do
  if [ -f "$Q" ]; then T=$Q; X=(--queue "$Q"); else T=$C/${S}_$i.json; X=(); fi
  MB_QUEUE_BASIS="$(cat "$Q.basis" 2>/dev/null)" MB_QUEUE_WORKERS=$N $P $C/byok_cohort.py $A $M http://100.102.141.104:$PORT/v1 "*:$PORT" "$T" "${X[@]}" "$@" > /srv/mbench/logs/$A-lane$i.log 2>&1 &
done
wait; echo "lanes done $(date -u +%FT%TZ)"
