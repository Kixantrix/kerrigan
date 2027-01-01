"""Per-record listing after OFFSET: record index, layer, rows, flags, first token id, sorted ids of the first row."""
import struct, sys
d = open(sys.argv[1], "rb").read(); i = max(int(sys.argv[2]), 16); n = 0
while i + 16 <= len(d):
    magic, layer, rows, flags, slots = struct.unpack_from("<IHHII", d, i); i += 16
    meta = [struct.unpack_from("<BBHi", d, i + 8 * r) for r in range(rows)]; i += 8 * rows
    ids = struct.unpack_from("<%di" % slots, d, i); i += 4 * slots
    print(n, layer, rows, flags, meta[0][3], sorted(ids[:meta[0][0]]), sep="\t"); n += 1
