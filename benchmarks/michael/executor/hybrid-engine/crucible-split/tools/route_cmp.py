"""Compare CRUCIBLE_ROUTE_DUMP records appended after OFFSET in two dumps: per-MoE-layer mean top-10 overlap of matching rows.
usage: route_cmp.py A.bin A_OFFSET B.bin B_OFFSET"""
import struct, sys, collections
def read(path, off):
    d = open(path, "rb").read(); i = max(off, 16); recs = []
    while i + 16 <= len(d):
        magic, layer, rows, flags, slots = struct.unpack_from("<IHHII", d, i); i += 16
        meta = [struct.unpack_from("<BBHi", d, i + 8 * r) for r in range(rows)]; i += 8 * rows
        ids = struct.unpack_from("<%di" % slots, d, i); i += 4 * slots
        k = 0; per = []
        for m in meta: per.append(set(ids[k:k + m[0]])); k += m[0]
        recs.append((layer, per))
    return recs
a = read(sys.argv[1], int(sys.argv[2])); b = read(sys.argv[3], int(sys.argv[4]))
by_a = collections.defaultdict(list); by_b = collections.defaultdict(list)
for l, p in a: by_a[l] += p
for l, p in b: by_b[l] += p
out = []
for l in sorted(by_a):
    ra, rb = by_a[l], by_b.get(l, [])
    n = min(len(ra), len(rb))
    if not n: continue
    ov = sum(len(ra[i] & rb[i]) for i in range(n)) / (10.0 * n)
    exact = sum(ra[i] == rb[i] for i in range(n)) / n
    out.append((l, n, round(ov, 3), round(exact, 3)))
print("layer rows mean_top10_overlap exact_set_match")
for o in out: print(*o)
