# r54 image cohort (Mac harness, Mac seal mbr7-v31r54-mac-safety; native r54 1b74f0af)

- **Tasks:** airball-shared-switch-v2 (graded v2; v3 regrade on hold for grader r5.4 navigation hangs), airball-connect-previs-v2, voxel-ring-occlusion-v3.
- **Rows:** 4 cloud models × 2 repeats (native cloud rows, `mb_action` with the `view_image` op). Local Nano E+vision × 2 via BYOK to ai-02 (Mac harness; pass rates comparable across hosts, timings not). Stock control skipped (coordinator ruling: split vision regression already disproven twice).

| Row | switch-v2 | connect-previs-v2 | voxel-v3 | Pass |
|---|---|---|---|---|
| Nano E+vision (local) r1 / r2 | ✓ / ✓ | ✓ / ✓ | ✓ / ✓ | 6/6 |
| gemini-4-neon r1 / r2 | ✓ / ✓ | ✓ / ✓ | ✓ (a2) / ✓ | 6/6 |
| claude-sonnet-5.5 r1 / r2 | ✗ harness (page.goto 5 s) / ✓ | ✓ (a2) / ✓ | ✓ / ✓ | 5/6 (1 harness) |
| claude-opus-5.5 r1 / r2 | ✓ / ✓ | ✓ / ✓ | ✗ model / ✗ unresolved | 4/6 |
| gpt-6.2-sol r1 / r2 | ✗ unresolved / ✗ model | ✗ model / ✗ model (partial) | ✗ unresolved / ✗ unresolved | 0/6 |

- Attempts a1 are preserved: cloud `transport_probe_failed` at launch (Sonnet r1 connect-previs-v2, Gemini r1 voxel-v3).
- **gpt-6.2-sol and vision:**
  - The `view_image` op was offered identically to every model (same tool description and policy).
  - gpt called it in only 1 of 6 tasks. Elsewhere it read image bytes and wrote its own decoders.
  - Direct forwarding check (`vision_forward_check.py`, `vision-forward-check.json`): gpt-6.2-sol called `view_image` on switch-permissions-1280.png and described it accurately (all text verbatim, toggle on, blue track, knob right). **CLI forwarding is verified.**
  - Its failures are attributed as model, with the note "did not use the available view_image op; tried to decode images from bytes".
- **Information-only regrade** (`regrade_r54.py`, `regrade-r54.json`): retired v1/v2 outputs graded against switch-v2 / voxel-v3; non-scoring; reports under `<root>/regrade-r54/`.
