## Goal

Exercise **Track C — Voxel 3D game assets + textures** of [`playbooks/asset-design.md`](../blob/main/playbooks/asset-design.md) on a single **hero ship**: a textured voxel/low-poly model exported engine-ready as **glTF**, regenerable from a committed source file, with mesh/texture validity enforced as tests.

## Toolchain

**Blockbench** is the playbook default (voxel + low-poly + UV paint + native glTF). For a fully headless/deterministic cloud run, a **Python `.vox` writer + headless Blender glTF export** (or Goxel CLI export) is an acceptable substitute so the build needs no GUI. Record the choice in `plan.md`. GUI sculpting, if used, is `local-attested` and the `.bbmodel`/`.vox` is committed as source.

## Boundaries (briefing packet)

- **Touch:** `assets/_playbook-test/voxel/**` only (source model + texture recipe, `shared/palette`, exports, manifest, local `build.*` + `smoke.*`).
- **Read-only:** `playbooks/asset-design.md`.
- **Out of scope:** planets/aliens/fleet, any other `assets/` track, repo-level `scripts/`, a hand-built GUI model that can't be regenerated headlessly (keep this test deterministic).

## Steps

1. Define `shared/` palette + grid scale so the asset reads as part of one world.
2. Author the hero ship as the committed source (`.vox`/`.bbmodel`, or a Python `.vox` generator) in `source/`.
3. Apply a UV texture / material recipe; export **glTF** (`exports/ship.glb` or `.gltf` + textures) via a scripted, reproducible step.
4. `manifest.yaml` + local `build.*` (re-export) + `smoke.*` (validate).

## Acceptance criteria (each maps to a test in `smoke.*`)

- [ ] `exports/ship.glb` (or `.gltf`) regenerates from source via `build.*` with no GUI step.
- [ ] glTF validates (passes a glTF validator / loads without errors).
- [ ] Mesh is **manifold** and within a declared tri-count budget.
- [ ] Texture dimensions are **power-of-two**.
- [ ] Re-running `build.*` is deterministic.

## Routing

Procedural generation, headless Blender/Goxel export, and validation are **cloud-safe**. GUI hand-modeling is `local-attested` — out of scope for this deterministic test.

## Verification

`smoke.*` re-exports the ship and asserts glTF validity, manifold mesh, tri budget, and power-of-two textures. One AC → one assertion.
