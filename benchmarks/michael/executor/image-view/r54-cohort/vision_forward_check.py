"""Direct check (coordinator, 2027-01-02): does Copilot CLI forward view_image pixels to the model? One native session per
model on the switch-v2 package (Mac r54 seal, nv31r54), instructed to view switch-permissions-1280.png and describe it.
Not a benchmark trial; grade=False. usage: vision_forward_check.py OUT.json MODEL [MODEL ...]"""
import json, sys
from pathlib import Path

sys.path.insert(0, "/Users/mvh/.copilot/session-state/aedc6f27-7928-4104-92d4-6bd71919d020/files/nv31r54")
from benchmarks.michael.replay_trial import curriculum as native  # noqa: E402

OWNED = Path("/Users/mvh/.copilot/session-state/a45ee9a4-394e-4af7-afba-d8f78ae19672/files/local-mxc")
proof = json.loads((OWNED / "mbr7-v31r54-mac-safety/safety.json").read_bytes())
TASK = "airball-shared-switch-v2"
IMAGE = "docs/ui/screens/switch-permissions-1280.png"
INSTRUCTION = (f'This is a vision check, not a coding task. Call mb_action with exactly {{"op":"view_image","path":"{IMAGE}"}} '
               "once. Then, in your final reply, describe what the image shows: its layout, every piece of visible text "
               "verbatim, and the state of any control. Do not read the image's bytes, write files or run anything.")
out = {}
for model in sys.argv[2:]:
    root = OWNED / "vision-forward-check-r54" / model
    policy = native.round_three_policy(TASK)
    outcome = native.execute(OWNED, root, TASK, model, [model], proof, policy=policy, instruction=INSTRUCTION, grade=False)
    terminal = json.loads((root / model / "receipt/terminal.json").read_bytes())
    texts, ops = [], []
    for row in terminal["messages"]:
        event = row["message"].get("params", {}).get("event", {})
        data = event.get("data") or {}
        if event.get("type") == "tool.execution_start":
            ops.append((data.get("arguments") or {}).get("op"))
        if event.get("type") == "assistant.message" and data.get("content"):
            texts.append(data["content"])
    out[model] = {"nativeStop": outcome.get("nativeStop"), "ops": ops, "final": texts[-1] if texts else None}
    print(json.dumps({model: out[model]}, ensure_ascii=False)[:2000], flush=True)
json.dump(out, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
