# Native arm64 browser-grader re-check at 1d8c28b (Mac Colima mbench, 2026-12-31)

Scratch worktree of kixantrix-jubilant-waddle @1d8c28b (includes 5aa296f). Image: loaded `michael-replay-grader-browser:r5-arm64`
`8c80068b...` (attestation `1bf5f52b...`, unchanged). Colima VM nproc 6.

| Check | Result |
|---|---|
| smoke.mjs (256m, fsize 16m) | `{"ok":true,"pages":2,"arch":"arm64"}`, exit 0 |
| airball-shared-switch calibrate | base 2/14 fail, oracle 14/14 pass (native, 256m) |
| airball-connect-previs calibrate | base 0/14 fail, oracle 14/14 pass |
| vision_controls airball-shared-switch | no-image control fails exactly the 4 image-only rows |
| vision_controls airball-connect-previs | no-image control fails exactly the 12 image-only rows |

This fixes the 032a142 native-arm64 failure (`../README.md`: oracle 5/14). The files here are the receipts these commands wrote.
They differ from the committed ones only in host-specific fields.
