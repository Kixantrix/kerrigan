"""H2 analysis: fixed hot-set hit rate for Nano's routed experts, train -> held-out test.
usage: h2_analyze.py h2-train.json h2-test.json [budget_gib ...]
Expert size from the ggml-org MXFP4 GGUF: ffn_up_exps + ffn_down_exps = 2 x 855,638,016 B per MoE layer / 512 experts."""
import json, sys

EXPERT_BYTES = 2 * 855638016 / 512
tr, te = (json.load(open(p)) for p in sys.argv[1:3])
budgets = [float(x) for x in sys.argv[3:]] or [14, 20, 22, 24]
layers = sorted(int(k) for k in tr["layers"])
n_exp = max(len(tr["layers"][str(l)]["gen"]) for l in layers)
total = len(layers) * n_exp


def counts(d, kinds):
    out = {}
    for l in layers:
        L = d["layers"][str(l)]
        for k in kinds:
            v = L.get(k, [])
            for e, c in enumerate(v):
                out[(l, e)] = out.get((l, e), 0) + c
    return out


report = {"layers": len(layers), "expertsPerLayer": n_exp, "expertMiB": round(EXPERT_BYTES / 2**20, 3),
          "tokens": {"train": tr["tokens"], "test": te["tokens"]}, "rows": []}
for fit_kind, fit in (("gen", ["gen"]), ("all", ["gen", "ctx"])):
    ctr = counts(tr, fit)
    rank = sorted(ctr, key=lambda k: -ctr[k])
    for eval_kind, ev in (("gen", ["gen"]), ("ctx", ["ctx"])):
        cte = counts(te, ev); tot = sum(cte.values())
        oracle = sorted(cte.values(), reverse=True)
        for gib in budgets:
            k = int(gib * 2**30 / EXPERT_BYTES)
            hot = set(rank[:k])
            hit = sum(c for key, c in cte.items() if key in hot) / tot
            report["rows"].append({"fitOn": fit_kind, "evalOn": eval_kind, "budgetGiB": gib, "experts": k,
                                   "fractionOfExperts": round(k / total, 3), "hitRate": round(hit, 4),
                                   "uniformHitRate": round(k / total, 4),
                                   "oracleHitRate": round(sum(oracle[:k]) / tot, 4)})
# per-layer concentration (test gen): share of routed reads captured by each layer's top 10% / 25% experts
conc = []
for l in layers:
    v = sorted(te["layers"][str(l)]["gen"], reverse=True); s = sum(v) or 1
    conc.append({"layer": l, "top10pct": round(sum(v[:n_exp // 10]) / s, 3), "top25pct": round(sum(v[:n_exp // 4]) / s, 3),
                 "unused": sum(1 for x in v if x == 0)})
report["perLayerConcentrationTestGen"] = conc
print(json.dumps(report, indent=1))
