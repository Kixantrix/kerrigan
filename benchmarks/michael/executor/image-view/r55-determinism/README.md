# r55 browser determinism (native r55 48930589 = r54 + curriculum d5b9ec4: grader r5.4, airball-shared-switch-v3)

connect-previs-v2 and voxel-v3 are identical on both hosts. **airball-shared-switch-v3 is not deterministic on either host:**
- **ai-01:** reference 7/10 pass; 3 graded fails at ~39 s (differing rows 1, 7, 10). Base identical.
  - Diagnostic rerun (`switch-v3-rows-ai-01.json`): 2/10 fail. Each failure is a random row with `page.goto: Timeout 30000ms exceeded … waiting until "load"`.
  - r5.4 launch faults now recover on the first retry (runs 1, 3 and 8), with no ungraded runs.
- **Mac:** reference 9/10 pass; run 8 fails "the five-step scale keeps its steps and names" at 41.5 s (30 s bound). Passing runs are bimodal, 6.6 s or 11.6 s (+5 s). Diagnostic rerun (`switch-v3-rows-mac.json`): 10/10 pass, 4 runs at 11.6–11.8 s.
- **Read:** an intermittent navigation whose `load` event never fires (a hang, not slowness), plus a separate ~5 s stall in some passing runs on arm64.
