#!/bin/bash
REQ='{"model":"nemochonk-nano-95b-a7b-preview","messages":[{"role":"user","content":"Explain in three sentences why the sky is blue, then list the first ten prime numbers and their sum."}],"max_tokens":3,"temperature":0,"reasoning_effort":"low","spec":0}'
export XDG_RUNTIME_DIR=/run/user/1000
for mode in inv stock; do D=~/nc/hybrid/rd-$mode
  if [ $mode = stock ]; then systemctl --user stop cr-split; systemctl --user reset-failed cr-split 2>/dev/null; MB_ROUTE_DUMP=$D PLUGIN=$HOME/nc/hybrid/plugins/split-exact.so MB_SPLIT_LAYERS= ~/nc/cr_split.sh --ctx 262144 --streams 4 --no-vision >/dev/null 2>&1; sleep 3; fi
  O=$(stat -c %s $D/routes.bin)
  curl -s http://127.0.0.1:8790/v1/chat/completions -H "Content-Type: application/json" -d "$REQ" > $D/resp.json
  python3 -c "import json;d=json.load(open('$D/resp.json'));m=d['choices'][0]['message'];print('$mode text:',repr((m.get('reasoning_content') or '')+'|'+(m.get('content') or '')))"
  sleep 1; python3 ~/nc/route_steps.py $D/routes.bin $O > $D/steps.txt; echo "$mode records $(wc -l < $D/steps.txt)"
done
paste <(cut -f2,3,5,6 ~/nc/hybrid/rd-stock/steps.txt) <(cut -f2,3,5,6 ~/nc/hybrid/rd-inv/steps.txt) | awk -F'\t' 'NR>28 && NR<=90 {m=($4==$8)?"=":"X"; print NR-1, $1, $2, $3, $7, m}'
