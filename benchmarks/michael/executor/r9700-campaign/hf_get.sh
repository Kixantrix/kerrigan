#!/bin/bash
# usage: hf_get.sh REPO REV DIR  (all files at a pinned revision, resumable)
set -e; R=$1; V=$2; D=$3; cd $D
curl -s "https://huggingface.co/api/models/$R/revision/$V" | python3 -c "import json,sys;[print(s[\"rfilename\"]) for s in json.load(sys.stdin)[\"siblings\"]]" > .files
while read f; do mkdir -p "$(dirname "$f")"; curl -sSL -C - -o "$f" "https://huggingface.co/$R/resolve/$V/$f"; done < .files
echo "$R@$V" > .source; echo done
