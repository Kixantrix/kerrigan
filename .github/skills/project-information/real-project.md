# Real-project rehearsal (local test output, not canonical standing)

Project: **Voxel Hero Ship - Track C**. Existing public
[tracking issue #419](https://github.com/Kixantrix/kerrigan/issues/419) directly
defines this single-asset project and its boundaries. At the read on
2027-01-02T04:37:58Z it had no project-information block, was open, and listed
Kixantrix as author/human assignee. That is the source for the draft accountable
owner, not an inference from a merged PR. No issue was created or updated.

[real-project.json](real-project.json) is a **scaffold test fixture**, not a
second project tracker. [real-project-issue.md](real-project-issue.md) is the
issue-body display snapshot (one final LF added by `gh`); the test reconstructs
the exact raw body by removing that known final LF and verifies SHA-256
`54b7450bade47c9c303493597f94ca6784eeeed8c779dcc9bc5e5be9ae8c09cc`.
It builds a reviewed local draft by
appending exactly one record and then replacing only that block.
Canonical project content remains at the linked issue and repository artifacts.

## Grounding and findings

- Plan at commit `39d15b6980bd765f9cdc3d031b86b46ca24032fb`,
  `assets/_playbook-test/voxel/plan.md`: toolchain choice, source generator,
  file layout and one-to-one acceptance criteria. Claims about the pipeline
  are initially **reported**, not fresh execution evidence.
- Manifest at the same commit: declared triangle budget 2000. It is a
  constraint, not a measured metric or proof of a passing mesh.
- Committed `exports/ship.glb`: inspected locally, 34,404 bytes,
  SHA-256 `9ad5e3ca391ea701e036c913421bbfd2260368f03ba00e22823bdd3bca7f5d51`.
  The update adds this exact observed metric and upgrades only "export bytes
  present at this revision" to verified; no claim of glTF validity.
- Public [source PR #422](https://github.com/Kixantrix/kerrigan/pull/422):
  merge commit matches the pinned project content. It is a provenance link,
  not qualification, verification or release evidence.
- No licensed headline raster/snapshot is present in this bounded project.
  `headline_visual` remains null; the glTF is a versioned model reference,
  not a fabricated image. Runtime registration/preview availability is unknown.
- Checkpoint qualification, current smoke execution and release remain unknown.
  Empty blockers means none recorded, not no blockers. The next checkpoint is
  derived from the actual issue criteria. No new human decision is invented.

## Reproducible exercise

An installed satellite can validate the bundled record offline:

```bash
python3 tools/validators/project_information.py .github/skills/project-information/real-project.json
```

That command validates the fixture, not the scaffold/update rehearsal. For the
full exercise, use the reviewed **upstream Kerrigan checkout at the installed
source pin**, which includes the tests and committed plan/model fixtures:

```bash
python3 -m unittest tests.validators.test_project_information.ProjectInformationTests.test_real_project_scaffold_update_and_stale_rejection -v
```

These tests and build fixtures are not distributed in the satellite bundle.
The upstream test checks actual committed plan/model bytes against pinned citations,
loads the real issue snapshot, asserts no existing record, scaffolds a local
draft, validates/extracts, performs an evidenced update, validates/extracts
again, checks stable IDs and exact human-prose preservation, and rejects a
concurrently edited raw body. It saves no live resources and fetches no media.
The generated reviewed draft can be saved by the caller from the test's
`reviewed_body` for local review. Tests themselves perform no file writes.
For this rehearsal it is saved in the executing session's artifact folder,
not installed as the tracking issue's current record.

This rehearses **the skill's information workflow**, not the asset build/smoke
or dashboard. It deliberately does not execute the generator, launch viewers
or certify the project. Any future publication requires the owner's reviewed
draft and remote concurrency/authorization gates.
