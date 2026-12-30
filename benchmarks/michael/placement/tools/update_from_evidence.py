#!/usr/bin/env python3
"""Refresh bench results in data/models.json from the R9700 campaign evidence.

Every variant bench entry that carries a "key" is matched to a run root in
byok-results.json (written by executor/r9700-campaign/extract_byok.py). The
script rewrites pass, total and median_s on that entry's line only, so the
hand-formatted JSON keeps its layout. Run roots that no card references are
listed so new results can be mapped to a card.

Usage (from benchmarks/michael/placement/):
  python3 tools/update_from_evidence.py            # update in place
  python3 tools/update_from_evidence.py --check    # exit 1 if models.json is stale
  python3 tools/update_from_evidence.py --evidence path/to/byok-results.json
"""
import argparse
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
DEFAULT_EVIDENCE = HERE.parent / "executor" / "r9700-campaign" / "byok-results.json"
MODELS = HERE / "data" / "models.json"

LINE = re.compile(r'"key":\s*"(?P<key>[^"]+)"')
FIELD = r'("{name}":\s*)([0-9.]+|null)'


def half_up(x):
    return None if x is None else int(x + 0.5)


def refresh(text, results):
    used, changes = set(), []
    out = []
    for line in text.splitlines(keepends=True):
        m = LINE.search(line)
        if m and m.group("key") in results:
            key = m.group("key")
            used.add(key)
            r = results[key]
            new = {"pass": r["pass"], "total": r["total"], "median_s": half_up(r.get("medianPassSeconds"))}
            for name, value in new.items():
                pat = re.compile(FIELD.format(name=name))
                fm = pat.search(line)
                if not fm:
                    continue
                rendered = "null" if value is None else str(value)
                if fm.group(2) != rendered:
                    changes.append(f"{key}: {name} {fm.group(2)} -> {rendered}")
                    line = pat.sub(lambda mm: mm.group(1) + rendered, line, count=1)
        elif m:
            changes.append(f"{m.group('key')}: not in evidence (left as is)")
        out.append(line)
    return "".join(out), changes, sorted(set(results) - used)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--evidence", type=Path, default=DEFAULT_EVIDENCE)
    ap.add_argument("--models", type=Path, default=MODELS)
    ap.add_argument("--check", action="store_true", help="don't write; exit 1 if anything would change")
    args = ap.parse_args()

    results = json.loads(args.evidence.read_text())
    text = args.models.read_text()
    new_text, changes, unmapped = refresh(text, results)
    json.loads(new_text)  # never write invalid JSON

    for c in changes:
        print(c)
    for k in unmapped:
        r = results[k]
        print(f"unmapped run root: {k} ({r['pass']}/{r['total']}, median {half_up(r.get('medianPassSeconds'))} s); add it to a variant's bench list with \"key\"")
    stale = new_text != text
    if args.check:
        print("models.json is stale" if stale else "models.json is up to date")
        return 1 if stale else 0
    if stale:
        args.models.write_text(new_text)
        print(f"updated {args.models}")
    else:
        print("no changes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
