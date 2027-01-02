# Requirement coverage and ownership

Audit of PI-001 against the confirmed project-information requirements. This is
an information contract, not a dashboard configuration engine.

| Requirement | Classification | Representation / gap resolution |
|---|---|---|
| One project across repositories | Captured directly | `project.repositories`, identity/owner/boundary; stable project ID |
| Concise card headline/standing, latest progress | Captured directly | `standing`; optional evidenced `headline`, `latest_progress` |
| Configurable topline metrics | Captured directly | Project-defined `metrics` labels/units/readings; no computed qualification |
| Headline picture/snapshot | Captured directly | Optional `headline_visual`: selected image artifact, required alt text, normalized crop/focal point; null means absent |
| Blocker, owner decision, next meaningful step | Captured directly | `blockers` with optional owner, action owner + `human-decision`, `next_checkpoint_id` |
| Actions under cards and notification aggregation | Direct + consumer-owned | Stable action IDs/claims in record; aggregation, read/dismiss state and scrolling in consumer |
| Nested pillars/checkpoints/milestones; where we are now | Captured directly | Optional same-collection `parent_id`, cycle checks; project-specific titles/lifecycle and standing, not generic merge-derived stages |
| Plans, architecture, acceptance, verification, release | Evidence/artifact links | Existing source/artifact kinds link canonical records; separate implementation/verification/release claims |
| Complete readable tracking issue | Direct + evidence link | One marked block; preserve all surrounding raw human Markdown; consumer reads full issue separately |
| Provenance/revisions/freshness tooltip | Direct + consumer-owned | Claim timestamps/source IDs/revisions; tooltip rendering and clock comparison in consumer |
| Unknown/reported/verified | Captured directly | Existing claim semantics; source links do not prove a verified outcome |
| UI prototype, interactive diagram, large model/media | Evidence/artifact links | Optional bounded `resource` identity/version/type/access/URI/viewer metadata; never execute/fetch in validator |
| Preview availability independent of CI/merge | Captured directly | Resource `availability` claim; optional `preview` latest/last-working selections, independent of verification/release |
| Last-working preview if newest fails | Captured directly | Retain immutable artifact versions; latest may be unavailable, last-working must carry available evidence |
| Source PR, original/enhanced relationships | Captured directly | Optional resource `source_pr`, `derived_from_id`, thumbnail/checkpoint references; no relationship cycles |
| Private/authenticated references | Direct + consumer-owned | Explicit access mode; no tokens, signed URLs or bytes; authorization and safe authenticated delivery required at consumption |
| Future Clanker authorized context | Linked future interface | Same project/checkpoint/artifact IDs and sources; authorized consumer can supply this contract, not another tracker |
| Clanker viewport/playback and durable worker request states | Runtime-owned future interface | Runtime context should reference these IDs; no transient playback or worker state masquerading as project progress |
| Dark compact project-first UI, carousel/navigation/search/settings | Consumer-owned | Preserve product decisions in consumer; no universal theme/navigation fields |
| Compute scheduling/model workers | Runtime-owned | No scheduling/dispatch/provisioning fields or calls |

## Compatibility and installation

All additions are optional within version 1. Old v1 records remain valid.
Consumers accepting these extensions must update their strict schema/semantic
validator together; an old strict validator will reject new optional fields.
Keep artifact IDs stable **per immutable version**; a new version gets a new
ID, while old preview references remain usable.

In another repository, copy this skill directory under `.github/skills/` and
`tools/validators/project_information.py` to the same relative location, or
install through the host's skill-package mechanism preserving those paths.
The helper uses only Python standard library and the bundled schema; it does
not install dependencies or grant GitHub/media permissions. Read SKILL.md for
the scaffold/update authorization gates.

Real-project rehearsal lives in [real-project.md](real-project.md); it is
test output, not a replacement project source of truth.
