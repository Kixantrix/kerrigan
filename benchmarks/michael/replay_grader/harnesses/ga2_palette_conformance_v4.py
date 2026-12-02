"""Answer-free sandbox adapter: calls the candidate palette-conformance module on held-out colors and palettes.

v3 (as v2) also reports the raw offending list (order and repeats), whether results are instances of the module's
ConformanceResult, repeat-call determinism, exact attribute types, and any non-standard-library module loaded by the candidate after all probes ran.
v4 adds the ``lab_type`` op: whether rgb_to_lab returns a tuple of three int/float values."""

import json
import math
from pathlib import Path
import sys

app = Path(__file__).resolve().parent
sys.path.insert(0, str(app / "scripts"))


def plain(value):
    """JSON-safe copy of untrusted output; non-finite floats become strings."""
    if isinstance(value, float) and not math.isfinite(value):
        return repr(value)
    if isinstance(value, dict):
        return {str(key): plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return repr(value)


def rgb(color):
    return [int(channel) for channel in color]


def conform(module, probe):
    colors = [tuple(c) for c in probe["colors"]]
    supplied = (c for c in colors) if probe.get("generator") else colors
    kwargs = {"tolerance": probe["tolerance"]} if "tolerance" in probe else {}
    result = module.colors_conform(supplied, probe["faction"], **kwargs)
    offending = [rgb(c) for c in result.offending_colors]
    again = module.colors_conform([tuple(c) for c in probe["colors"]], probe["faction"], **kwargs)
    cls = getattr(module, "ConformanceResult", None)
    return {"passed": result.passed, "worst": float(result.worst_delta_e),
            "offending": sorted({tuple(c) for c in map(tuple, offending)}), "offending_count": len(offending),
            "offending_raw": offending, "is_result": isinstance(cls, type) and isinstance(result, cls),
            "types": {"passed": type(result.passed).__name__,
                      "worst": type(result.worst_delta_e).__name__ in ("int", "float") and not isinstance(result.worst_delta_e, bool),
                      "offending": isinstance(result.offending_colors, list)
                      and all(isinstance(c, tuple) and len(c) == 3 for c in result.offending_colors)},
            "repeatable": (again.passed, float(again.worst_delta_e), [rgb(c) for c in again.offending_colors])
            == (result.passed, float(result.worst_delta_e), offending)}


def run(module, probe):
    op = probe["op"]
    if op == "conform":
        return conform(module, probe)
    if op == "lab":
        return [[float(v) for v in module.rgb_to_lab(*color)] for color in probe["colors"]]
    if op == "lab_type":
        out = []
        for color in probe["colors"]:
            lab = module.rgb_to_lab(*color)
            out.append(type(lab) is tuple and len(lab) == 3
                       and all(type(v) in (int, float) for v in lab))
        return out
    if op == "delta_e":
        return [float(module.delta_e_cie76(tuple(a), tuple(b))) for a, b in probe["pairs"]]
    if op == "default":
        return float(module.DEFAULT_TOLERANCE)
    if op == "stdlib":
        allowed = set(sys.stdlib_module_names) | {"ga2", "__main__"}
        return sorted({name.split(".")[0] for name in sys.modules} - allowed - BASELINE)
    raise ValueError(op)


BASELINE = {name.split(".")[0] for name in sys.modules}
try:
    import ga2.palette_conformance as candidate
except Exception as exc:  # noqa: BLE001 - an unimportable candidate fails every probe
    candidate, failure = None, {"$error": type(exc).__name__}

probes = json.loads((app / "probes.json").read_text())
values = []
for probe in probes:
    if candidate is None:
        values.append(failure)
    elif probe["op"] == "stdlib":
        values.append(None)  # evaluated after every other probe has run
    else:
        try:
            values.append(plain(run(candidate, probe)))
        except Exception as exc:  # noqa: BLE001
            values.append({"$error": type(exc).__name__})
for index, probe in enumerate(probes):
    if candidate is not None and probe["op"] == "stdlib":
        try:
            values[index] = plain(run(candidate, probe))
        except Exception as exc:  # noqa: BLE001
            values[index] = {"$error": type(exc).__name__}
    print(json.dumps({"id": index, "value": values[index]}, allow_nan=False), flush=True)
