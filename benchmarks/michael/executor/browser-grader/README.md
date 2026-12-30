# Browser grader image builds on the grading hosts (hand-off from curriculum, 2026-12-30)

Source: `kixantrix-jubilant-waddle` @ `6809499`, `benchmarks/michael/replay_grader` (Dockerfile.browser), built locally.

## Mac, Colima `mbench` (native arm64)

- `docker build --platform linux/arm64 -f Dockerfile.browser -t michael-replay-grader-browser:r5-arm64 .` (buildx 0.39.1)
- Image `sha256:8c80068b9d768f08a9bd5e29a9ca993d44406ac96f20e6ae8b92832328dcbe58`, 231,271,925 bytes
  (pinned: `17ba797c...`, 231,138,845 bytes).
- Attestation `api.attest_browser_image`: **`10920a4c1e133a7b37a6bf9886ff3dce2cbf6e978351723eb0014be67374b804`** —
  differs from the lock's `7121210468e5a7ef7a1fce8ef3469adb7e3f7b5bb7a861cab5f552bcabe60544`.
- `/opt/mbb/dpkg.lock` from the built image (`dpkg-arm64.built.lock`) is byte-identical to the committed
  `browser/dpkg-arm64.lock` (sha256 `b81b9380...`), so the Debian package set matches; the difference is in other files.
- `browser-r5-arm64.manifest.txt`: the full sorted per-file listing that `manifest.sh` hashes (path, mode, size, sha256 /
  symlink target); its sha256 reproduces the attestation above, so it can be diffed line by line against the pinning
  host's listing.
- 128m native smoke (`browser/smoke.mjs`, exact command from the hand-off): `{"ok":true,"geo":{"inside":true,"right":true,
  "fill":"rgb(255, 106, 61)"},"ms":100,"arch":"arm64"}`, exit 0.

## ai-02, rootless podman as `mbench` (amd64)

- `podman build --platform linux/amd64 -f Dockerfile.browser -t michael-replay-grader-browser:r5-amd64 .` (podman 5.7.0;
  build-time egress opened temporarily for 443 and, for Debian's port-80 mirror, 80, then closed).
- Image `sha256:0e593888406c6afedcb37b1739f42a27589536e4d3495552f3908bae8aa626d6` (podman size 601,948,214 uncompressed;
  pinned `30f176d4...`).
- Attestation (`manifest.sh` run exactly as `attest_browser_image` does: read-only, no network, last line):
  **`77ca9db97c568a6160bdf9627c77ead584aae8da11eb7e2d36a8e2904c6a0ce8`** — differs from the lock's
  `ac5dddfc13b2bb9fb3f99ee73ebd4cd822e082f12e2b8bc737a930b6cf559272`.
- `/opt/mbb/dpkg.lock` (`dpkg-amd64.built.lock`) is byte-identical to `browser/dpkg-amd64.lock` (`b81b9380...`).
- `browser-r5-amd64.manifest.txt`: full per-file listing (9,287 entries) behind that attestation.
- 128m smoke: `{"ok":true,"geo":{"inside":true,"right":true,"fill":"rgb(255, 106, 61)"},"ms":185,"arch":"x64"}`, exit 0.

Both hosts' Debian package sets match the locks; the attestation differences are in non-dpkg content. Diff the listings
against the pinning host's to see which files.
