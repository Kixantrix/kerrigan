#!/bin/bash
# usage: hf_one.sh REPO REV FILE DIR SHA256  (one pinned file, resumable, verified)
set -e; R=$1; V=$2; F=$3; D=$4; S=$5; cd $D
for i in 1 2 3 4 5 6; do curl -sSL --retry 5 -C - -o "$F" "https://huggingface.co/$R/resolve/$V/$F" && break; sleep 30; done
echo "$S  $F" | sha256sum -c - && echo "$R@$V $F sha256 $S verified $(date -u +%FT%TZ)" >> .source
