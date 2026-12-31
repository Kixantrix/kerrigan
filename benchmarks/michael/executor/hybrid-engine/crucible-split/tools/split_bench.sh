#!/bin/bash
# usage: split_bench.sh LABEL -> appends to ~/nc/hybrid/split-bench.jsonl (server already up on :8790)
L=$1; U=http://127.0.0.1:8790/v1; M=nemochonk-nano-95b-a7b-preview; O=~/nc/hybrid/split-bench.jsonl
for w in 6000 24000; do echo "{\"label\":\"$L\",\"t\":\"$(date -u +%FT%TZ)\",\"test\":\"prefill\",\"result\":$(python3 ~/nc/prefill_probe.py $U $w)}" >> $O; done
for spec in "1 none" "4 none" "4 high" "1 high"; do set -- $spec
  echo "{\"label\":\"$L\",\"t\":\"$(date -u +%FT%TZ)\",\"test\":\"conc\",\"effort\":\"$2\",\"result\":$(python3 ~/nc/conc_bench.py $U $M $1 $2 512)}" >> $O; done
grep "\"label\":\"$L\"" $O | python3 -c "
import json,sys
for l in sys.stdin:
  d=json.loads(l); r=d[\"result\"]
  print(d[\"test\"], d.get(\"effort\",\"\"), r.get(\"n\",\"\"), r.get(\"aggregate_decode_tps\", r.get(\"prefill_tps\")), r.get(\"prompt_tokens\"), r.get(\"errors\",\"\"))"
