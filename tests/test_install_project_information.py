"""PI-DIST-001: unit/integration/CLI e2e tests (cloud-linux; portable)."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import install_project_information as installer


class InstallationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.source, self.target = self.root / "source", self.root / "target"
        for directory in (self.source, self.target):
            directory.mkdir()
            self.git(directory, "init", "-q")
            self.git(directory, "config", "user.name", "Fixture")
            self.git(directory, "config", "user.email", "fixture@example.invalid")
        for relative in installer.FILES:
            path = self.source / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("public fixture\n")
        (self.source / f"{installer.SKILL}/schema.json").write_text('{"version":1}\n')
        (self.source / f"{installer.SKILL}/example.json").write_text('{"version":1}\n')
        (self.source / "tools/validators/project_information.py").write_text(
            "import json\nfrom pathlib import Path\n"
            "root = Path(__file__).resolve().parents[2]\n"
            "assert json.loads((root / '.github/skills/project-information/schema.json').read_text())"
            " == json.loads((root / '.github/skills/project-information/example.json').read_text())\n"
        )
        self.revision = self.commit()
        self.manifest = installer.make_manifest(self.source, self.revision)
        (self.target / "AGENTS.md").write_text("# Project\nLocal instructions stay.\n")
        (self.target / "kerrigan-version.json").write_text('{"version":"local","custom":true}\n')
        self.original = installer.snapshot(self.target, ("AGENTS.md", "kerrigan-version.json"))

    def git(self, directory, *args):
        return subprocess.check_output(["git", "-C", str(directory), *args]).decode().strip()

    def commit(self):
        self.git(self.source, "add", ".")
        self.git(self.source, "commit", "-qm", "public test fixture")
        return self.git(self.source, "rev-parse", "HEAD")

    def install(self, manifest=None, apply=True):
        return installer.install(self.source, self.target, manifest or self.manifest, apply)

    def test_initial_dry_run_apply_and_clean_checkout_dependency(self):
        tool = str(Path(installer.__file__))
        manifest = self.root / "release.json"
        result = subprocess.check_output(
            [sys.executable, tool, "manifest", "--source-dir", str(self.source),
             "--revision", self.revision],
        )
        manifest.write_bytes(result)
        self.assertEqual(json.loads(result), self.manifest)
        command = [sys.executable, tool, "install", "--source-dir", str(self.source),
                   "--target", str(self.target), "--manifest", str(manifest)]
        preview = subprocess.check_output(command).decode()
        self.assertIn("dry-run", preview)
        self.assertFalse((self.target / ".github").exists())
        unrelated = self.target / f"{installer.SKILL}/local-notes.md"
        unrelated.parent.mkdir(parents=True)
        unrelated.write_text("Contributor-owned notes\n")
        self.assertIn("installed:", subprocess.check_output(command + ["--apply"]).decode())
        self.assertIn("already installed:", subprocess.check_output(command + ["--apply"]).decode())
        self.assertEqual(unrelated.read_text(), "Contributor-owned notes\n")
        self.assertEqual(installer.snapshot(self.target, ("AGENTS.md", "kerrigan-version.json")), self.original)
        for path in installer.FILES:
            self.assertEqual((self.target / path).read_bytes(), (self.source / path).read_bytes())
        self.git(self.target, "add", ".")
        self.git(self.target, "commit", "-qm", "installed")
        clean = self.root / "clean"
        subprocess.run(["git", "clone", "-q", str(self.target), str(clean)], check=True)
        subprocess.run([sys.executable, "-I", str(clean / "tools/validators/project_information.py")],
                       cwd=self.root, check=True)

    def test_idempotent_and_upgrade(self):
        self.install()
        before = installer.snapshot(self.target, (*installer.FILES, installer.RECEIPT))
        self.assertIn("already installed", self.install())
        self.assertEqual(before, installer.snapshot(self.target, (*installer.FILES, installer.RECEIPT)))
        path = self.source / f"{installer.SKILL}/SKILL.md"
        path.write_text("new public version\n")
        revision = self.commit()
        new = installer.make_manifest(self.source, revision)
        self.install(new)
        self.assertEqual((self.target / f"{installer.SKILL}/SKILL.md").read_text(), "new public version\n")
        self.assertEqual(json.loads((self.target / installer.RECEIPT).read_text())["revision"], revision)

    def test_local_modification_and_missing_file_conflict_even_if_matches_new_source(self):
        self.install()
        relative = installer.FILES[0]
        (self.target / relative).write_text("local customization\n")
        (self.source / relative).write_text("local customization\n")
        new = installer.make_manifest(self.source, self.commit())
        with self.assertRaisesRegex(installer.InstallError, "local modification"):
            self.install(new)
        (self.target / relative).unlink()
        with self.assertRaisesRegex(installer.InstallError, "missing installed"):
            self.install(new)

    def test_unmanaged_identical_bytes_are_not_adopted(self):
        path = self.target / installer.FILES[0]
        path.parent.mkdir(parents=True)
        path.write_bytes((self.source / installer.FILES[0]).read_bytes())
        with self.assertRaisesRegex(installer.InstallError, "unmanaged"):
            self.install()

    def test_malformed_manifests_and_integrity(self):
        variants = []
        for revision in ("main", "latest", "a" * 39, "A" * 40):
            value = copy.deepcopy(self.manifest)
            value["revision"] = revision
            variants.append(value)
        for path in ("../escape", "/tmp/escape", ".github/skills/../escape"):
            value = copy.deepcopy(self.manifest)
            value["files"][path] = "a" * 64
            variants.append(value)
        value = copy.deepcopy(self.manifest)
        value["files"].pop(installer.FILES[-1])
        variants.extend((value, [], {"format": 1}))
        for value in variants:
            with self.subTest(value=value), self.assertRaises(installer.InstallError):
                installer.validate_manifest(value)
        value = copy.deepcopy(self.manifest)
        value["files"][installer.FILES[0]] = "0" * 64
        with self.assertRaisesRegex(installer.InstallError, "integrity mismatch"):
            self.install(value)
        self.assertFalse((self.target / ".github").exists())

    def test_concurrent_change_before_apply_is_not_overwritten(self):
        real_snapshot = installer.snapshot
        count = 0

        def concurrent(root, paths):
            nonlocal count
            count += 1
            if count == 2:
                path = self.target / installer.FILES[0]
                path.parent.mkdir(parents=True)
                path.write_text("contributor edit\n")
            return real_snapshot(root, paths)

        with patch.object(installer, "snapshot", side_effect=concurrent):
            with self.assertRaisesRegex(installer.InstallError, "target changed"):
                self.install()
        self.assertEqual((self.target / installer.FILES[0]).read_text(), "contributor edit\n")
        self.assertFalse((self.target / installer.RECEIPT).exists())

    def test_rollback_failure_is_reported_not_success(self):
        self.install()
        for relative in installer.FILES[:2]:
            (self.source / relative).write_text("upgrade\n")
        new = installer.make_manifest(self.source, self.commit())
        real_write = installer.atomic_write
        count = 0

        def fail_write_and_rollback(path, data, mode=0o644):
            nonlocal count
            count += 1
            if count >= 2:
                raise OSError("persistent disk failure")
            real_write(path, data, mode)

        with patch.object(installer, "atomic_write", side_effect=fail_write_and_rollback):
            with self.assertRaisesRegex(installer.InstallError, "rollback incomplete"):
                self.install(new)
        self.assertEqual(json.loads((self.target / installer.RECEIPT).read_text()), self.manifest)
        with self.assertRaisesRegex(installer.InstallError, "local modification"):
            self.install(new)

    def test_duplicate_or_malformed_receipt_and_dirty_source(self):
        manifest = self.root / "manifest.json"
        manifest.write_text('{"format":1,"format":1}')
        with self.assertRaisesRegex(installer.InstallError, "duplicate"):
            installer.load_manifest(manifest)
        self.install()
        (self.target / installer.RECEIPT).write_text("{")
        with self.assertRaisesRegex(installer.InstallError, "cannot read manifest"):
            self.install()
        (self.source / installer.FILES[0]).write_text("uncommitted source")
        with self.assertRaisesRegex(installer.InstallError, "checkout does not match"):
            self.install()

    def test_pinned_source_executable_and_symlink_blobs_are_refused(self):
        path = self.source / installer.FILES[0]
        path.chmod(0o755)
        revision = self.commit()
        with self.assertRaisesRegex(installer.InstallError, "non-executable regular file"):
            installer.make_manifest(self.source, revision)
        path.unlink()
        path.symlink_to("schema.json")
        revision = self.commit()
        with self.assertRaisesRegex(installer.InstallError, "regular file"):
            installer.make_manifest(self.source, revision)

    def test_symlink_dotdot_is_checked_before_path_normalization(self):
        external = self.root / "external"
        external.mkdir()
        child = external / "child"
        child.mkdir()
        other = external / "target"
        other.mkdir()
        self.git(other, "init", "-q")
        link = self.root / "link"
        link.symlink_to(child, target_is_directory=True)
        supplied = str(link) + "/../target"
        self.assertEqual(Path(supplied).resolve(), other)
        with self.assertRaisesRegex(installer.InstallError, "symlink"):
            installer.install(self.source, supplied, self.manifest)
        self.assertFalse((self.target / ".github").exists())
        self.assertFalse((other / ".github").exists())
        with self.assertRaisesRegex(installer.InstallError, "symlink"):
            installer.worktree(str(link) + "/../source")

    def test_missing_partial_clone_blobs_do_not_trigger_transport(self):
        self.git(self.source, "config", "uploadpack.allowFilter", "true")
        partial = self.root / "partial"
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout",
                        self.source.as_uri(), str(partial)], check=True)
        # A local promisor remote is available: unrestricted Git would fetch it.
        with self.assertRaises(installer.InstallError):
            installer.make_manifest(partial, self.revision)
        path = installer.FILES[0]
        unrestricted = subprocess.check_output(
            ["git", "-C", str(partial), "show", f"{self.revision}:{path}"],
            stderr=subprocess.DEVNULL,
        )
        self.assertEqual(unrestricted, (self.source / path).read_bytes())

    def test_symlink_target_source_and_root_attacks(self):
        outside = self.root / "outside"
        outside.mkdir()
        (self.target / ".github").symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(installer.InstallError, "symlink"):
            self.install()
        self.assertEqual(list(outside.iterdir()), [])
        (self.target / ".github").unlink()
        (self.target / ".github").write_text("not a directory")
        with self.assertRaisesRegex(installer.InstallError, "expected directory"):
            self.install()
        (self.target / ".github").unlink()
        link = self.root / "alias"
        link.symlink_to(self.target, target_is_directory=True)
        with self.assertRaisesRegex(installer.InstallError, "symlink"):
            installer.install(self.source, link, self.manifest)
        with self.assertRaisesRegex(installer.InstallError, "different worktrees"):
            installer.install(self.source, self.source, self.manifest)
        with self.assertRaises(installer.InstallError):
            installer.install(self.source, outside, self.manifest)
        nested = self.target / "nested"
        nested.mkdir()
        with self.assertRaisesRegex(installer.InstallError, "worktree root"):
            installer.install(self.source, nested, self.manifest)
        source_path = self.source / installer.FILES[0]
        source_path.unlink()
        source_path.symlink_to(outside / "skill")
        with self.assertRaisesRegex(installer.InstallError, "symlink"):
            self.install()

    def test_partial_install_and_upgrade_roll_back(self):
        real_write = installer.atomic_write
        for upgrading in (False, True):
            if upgrading:
                self.install()
                for path in installer.FILES[:2]:
                    (self.source / path).write_text("upgrade\n")
                self.manifest = installer.make_manifest(self.source, self.commit())
            before = installer.snapshot(self.target, (*installer.FILES, installer.RECEIPT))
            count = 0

            def fail_once(path, data, mode=0o644):
                nonlocal count
                count += 1
                if count == 2:
                    raise OSError("injected disk failure")
                real_write(path, data, mode)

            with patch.object(installer, "atomic_write", side_effect=fail_once):
                with self.assertRaisesRegex(installer.InstallError, "rolled back"):
                    self.install()
            self.assertEqual(before, installer.snapshot(self.target, (*installer.FILES, installer.RECEIPT)))
            self.assertFalse((self.target / ".project-information-install.lock").exists())
            if not upgrading:
                self.assertFalse((self.target / ".github").exists())

    def test_lock_and_cli_offline_diagnostics(self):
        lock = self.target / ".project-information-install.lock"
        lock.write_text("another installer")
        with self.assertRaisesRegex(installer.InstallError, "install lock exists"):
            self.install()
        self.assertEqual(lock.read_text(), "another installer")
        lock.unlink()
        path = self.root / "release.json"
        path.write_bytes(installer.encoded(self.manifest))
        command = [sys.executable, str(Path(installer.__file__)), "install",
                   "--source-dir", str(self.source), "--target", str(self.target),
                   "--manifest", str(path)]
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("dry-run", result.stdout)
        self.assertFalse((self.target / ".github").exists())
        path.write_text("{}")
        result = subprocess.run(command, capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("manifest must contain", result.stderr)


if __name__ == "__main__":
    unittest.main()
