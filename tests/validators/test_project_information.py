"""PI-001 synthetic unit/integration checks; environment: cloud-linux."""

import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "validators"))

from project_information import (
    END, START, body_digest, extract_record, render_block, replace_record, validate_record,
)

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = ROOT / ".github/skills/project-information/example.json"


class ProjectInformationTests(unittest.TestCase):
    def setUp(self):
        self.record = json.loads(EXAMPLE.read_text())

    def test_unknown_stale_and_separate_lifecycle(self):
        self.record["standing"]["review_after"] = self.record["standing"]["observed_at"]
        self.assertEqual(validate_record(self.record), [])
        checkpoint = self.record["checkpoints"][0]
        self.assertEqual(checkpoint["release"]["assurance"], "unknown")
        self.assertEqual(extract_record(render_block(self.record)), self.record)

    def test_claim_evidence_and_freshness_errors(self):
        for change, message in [
            ({"source_ids": []}, "require source evidence"),
            ({"source_ids": ["missing"]}, "unknown sources ID"),
            ({"assurance": "unknown"}, "unknown requires null"),
            ({"value": None}, "require a value"),
            ({"observed_at": "2027-01-04T12:00:00Z"}, "observed_at <= updated_at"),
            ({"review_after": "2026-01-01T12:00:00Z"}, "review_after >= observed_at"),
            ({"observed_at": "2027-01-01T10:00:00Z"}, "source observation exceeds"),
        ]:
            with self.subTest(change=change):
                record = copy.deepcopy(self.record)
                record["standing"].update(change)
                self.assertIn(message, "\n".join(validate_record(record)))
        self.record["sources"][1]["revision"] = None
        self.assertIn("requires a source revision", "\n".join(validate_record(self.record)))

    def test_duplicate_ids_and_bad_references(self):
        for group in ["sources", "pillars", "checkpoints", "actions", "metrics", "artifacts"]:
            with self.subTest(group=group):
                record = copy.deepcopy(self.record)
                record[group].append(copy.deepcopy(record[group][0]))
                self.assertIn("duplicate IDs", "\n".join(validate_record(record)))
        self.record["next_checkpoint_id"] = "missing"
        self.record["checkpoints"][0]["pillar_id"] = "missing"
        self.record["actions"][0]["checkpoint_id"] = "missing"
        self.record["artifacts"][0]["source_id"] = "missing"
        self.assertEqual(len(validate_record(self.record)), 4)

    def test_schema_and_uri_bounds(self):
        for field, value, message in [
            ("version", 2, "expected version 1"),
            ("version", True, "expected version 1"),
            ("updated_at", "2027-01-01", "RFC3339"),
            ("metrics", [{}] * 51, "length outside"),
            ("standing", {"value": "bare assertion"}, "required"),
        ]:
            with self.subTest(field=field):
                record = copy.deepcopy(self.record)
                record[field] = value
                self.assertIn(message, "\n".join(validate_record(record)))
        for uri in ["http://github.com/a/b", "https://user:secret@github.com/a/b",
                    "https://github.com/a/b/extra", "https://github.com/a/b?x=1",
                    "https://github.com/../b", "https://github.com/a/%62"]:
            with self.subTest(uri=uri):
                record = copy.deepcopy(self.record)
                record["project"]["repositories"] = [uri]
                self.assertTrue(validate_record(record))
        self.record["metrics"][0]["reading"]["value"] = float("inf")
        self.assertIn("finite", "\n".join(validate_record(self.record)))
        self.record["metrics"][0]["reading"]["value"] = 10 ** 1000
        self.assertIn("binary64", "\n".join(validate_record(self.record)))

    def test_record_and_containing_issue_identity(self):
        self.assertEqual(extract_record(render_block(self.record),
                         issue_url=self.record["project"]["tracking_issue"]), self.record)
        with self.assertRaisesRegex(ValueError, "containing issue"):
            extract_record(render_block(self.record), issue_url="https://github.com/a/b/issues/2")
        self.record["project"]["tracking_issue"] = "https://github.com/a/b/pull/1"
        self.assertIn("canonical repository issue", "\n".join(validate_record(self.record)))

    def test_malformed_multiple_and_duplicate_json_sections(self):
        block = render_block(self.record)
        for body in ["no record", block + "\n" + block, block.replace(END, ""),
                     block.replace(":v1", ":v2"), block.replace("```json", "```"),
                     block.replace('"version": 1,', '"version": 1, "version": 1,'),
                     block + "\n<!-- project-information:v1 -->",
                     block.replace(START, "prefix " + START)]:
            with self.subTest(body=body[:80]):
                with self.assertRaises(ValueError):
                    extract_record(body)

    def test_existing_record_update_preserves_human_prose(self):
        before = "# Human plan\r\nKeep the approved direction: café.\r\n\r\n"
        after = "\r\n\r\n## Human decisions\r\nDo not release yet.\r\n"
        original = before + render_block(self.record).replace("\n", "\r\n") + after
        self.record["standing"]["value"] = "Waiting for owner"
        updated = replace_record(original, self.record, expected_digest=body_digest(original))
        self.assertTrue(updated.startswith(before))
        self.assertTrue(updated.endswith(after))
        self.assertEqual(extract_record(updated), self.record)
        self.assertEqual(extract_record(updated)["actions"][0]["kind"], "human-decision")

    def test_concurrent_prose_or_record_edit_rejected(self):
        body = render_block(self.record)
        for latest in [body + "\nNew human decision", body.replace("Recorded", "Changed")]:
            with self.subTest(latest=latest[-30:]):
                with self.assertRaisesRegex(ValueError, "stale issue body"):
                    replace_record(latest, self.record, expected_digest=body_digest(body))

    def test_identity_and_backward_time_rejected(self):
        body = render_block(self.record)
        changed = copy.deepcopy(self.record)
        changed["project"]["owner"] = "another-owner"
        with self.assertRaisesRegex(ValueError, "immutable"):
            replace_record(body, changed, expected_digest=body_digest(body))
        changed = copy.deepcopy(self.record)
        changed["updated_at"] = "2027-01-01T11:30:00Z"
        def move_observation(value):
            if isinstance(value, dict):
                if "assurance" in value:
                    value["observed_at"] = "2027-01-01T11:00:00Z"
                for child in value.values():
                    move_observation(child)
            elif isinstance(value, list):
                for child in value:
                    move_observation(child)
        move_observation(changed)
        with self.assertRaisesRegex(ValueError, "backwards"):
            replace_record(body, changed, expected_digest=body_digest(body))
        with self.assertRaisesRegex(ValueError, "required"):
            replace_record(body, {}, expected_digest=body_digest(body))

    def test_source_revision_time_and_duplicate_evidence(self):
        for change, message in [
            ({"revision": " "}, "required pattern"),
            ({"observed_at": "2027-01-03T12:00:00Z"}, "exceeds updated_at"),
            ({"uri": "https://@github.com/a/b"}, "without credentials"),
        ]:
            with self.subTest(change=change):
                record = copy.deepcopy(self.record)
                record["sources"][0].update(change)
                self.assertIn(message, "\n".join(validate_record(record)))
        self.record["standing"]["source_ids"] *= 2
        self.assertIn("duplicate values", "\n".join(validate_record(self.record)))

    def test_utf8_record_and_rendered_block_bounds(self):
        block = render_block(self.record) + "\n"
        boundary = block + "x" * (60000 - len(block.encode("utf-8")))
        self.assertEqual(extract_record(boundary), self.record)
        with self.assertRaisesRegex(ValueError, "60000"):
            extract_record(boundary + "x")
        statement = self.record["standing"]
        self.record["blockers"] = [
            {"id": f"block-{i}", "statement": {**statement, "value": "é" * 1900}}
            for i in range(20)
        ]
        self.assertIn("60000", "\n".join(validate_record(self.record)))
        with self.assertRaisesRegex(ValueError, "60000"):
            render_block(self.record)

    def test_cli_and_oversized_body(self):
        result = subprocess.run([sys.executable, str(ROOT / "tools/validators/project_information.py"),
                                 str(EXAMPLE)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        with self.assertRaisesRegex(ValueError, "60000"):
            extract_record("x" * 60001)

    def test_original_v1_records_remain_valid(self):
        old = copy.deepcopy(self.record)
        old.pop("headline_visual")
        old.pop("preview")
        old["artifacts"] = old["artifacts"][:1]
        self.assertEqual(validate_record(old), [])
        self.assertEqual(extract_record(render_block(old)), old)

    def test_array_values_in_enum_and_const_fields_return_errors(self):
        for target, key in [("record", "version"), ("claim", "assurance"),
                            ("project", "boundary"), ("resource", "access")]:
            with self.subTest(key=key):
                record = copy.deepcopy(self.record)
                parent = {"record": record, "claim": record["standing"],
                          "project": record["project"],
                          "resource": record["artifacts"][1]["resource"]}[target]
                parent[key] = ["invalid"]
                self.assertTrue(validate_record(record))
                with self.assertRaises(ValueError):
                    render_block(record)

    def test_marker_text_round_trips_and_updates(self):
        self.record["standing"]["value"] = f"Describe {START} and {END} literally."
        block = render_block(self.record)
        self.assertEqual(block.count("<!-- project-information"), 1)
        self.assertEqual(extract_record(block), self.record)
        updated = copy.deepcopy(self.record)
        updated["standing"]["value"] += " Keep human prose."
        self.assertEqual(extract_record(replace_record(block, updated,
                         expected_digest=body_digest(block))), updated)

    def test_source_authentication_parameters_rejected(self):
        for key in ("authorization", "auth", "key", "access_key", "api-key",
                    "AUTH", "%61uth", "X-Amz-Credential", "sig"):
            with self.subTest(key=key):
                record = copy.deepcopy(self.record)
                record["sources"][0]["uri"] += f"?{key}=not-a-real-secret"
                self.assertIn("forbidden", "\n".join(validate_record(record)))
        self.record["sources"][0]["uri"] += "?view=summary"
        self.assertEqual(validate_record(self.record), [])

    def test_invalid_timezone_offsets_rejected(self):
        for offset in ("+00:60", "-01:99", "+24:00"):
            with self.subTest(offset=offset):
                record = copy.deepcopy(self.record)
                record["updated_at"] = "2027-01-01T12:00:00" + offset
                self.assertIn("RFC3339", "\n".join(validate_record(record)))

    def test_malformed_percent_escapes_rejected(self):
        for target in ("source", "resource", "viewer"):
            for suffix in ("%GG", "%", "%A"):
                with self.subTest(target=target, suffix=suffix):
                    record = copy.deepcopy(self.record)
                    if target == "source":
                        record["sources"][0]["uri"] += "/" + suffix
                    else:
                        resource = record["artifacts"][1]["resource"]
                        resource["viewer_uri" if target == "viewer" else "uri"] = resource["uri"] + "/" + suffix
                    self.assertTrue(validate_record(record))
        self.record["sources"][0]["uri"] += "#human%20decisions"
        self.assertEqual(validate_record(self.record), [])

    def test_credential_fragments_rejected_and_anchors_preserved(self):
        for target in ("source", "resource", "viewer"):
            for fragment in ("access_token=not-a-real-secret&token_type=bearer",
                             "%61uth=not-a-real-secret", "key=not-a-real-secret"):
                with self.subTest(target=target, fragment=fragment):
                    record = copy.deepcopy(self.record)
                    if target == "source":
                        record["sources"][0]["uri"] += "#" + fragment
                    else:
                        resource = record["artifacts"][1]["resource"]
                        resource["viewer_uri" if target == "viewer" else "uri"] = resource["uri"] + "#" + fragment
                    self.assertIn("without credentials", "\n".join(validate_record(record)))
        self.record["sources"][0]["uri"] += "#human-decisions"
        self.record["artifacts"][1]["resource"]["viewer_uri"] = "https://host.example/view#preview"
        self.assertEqual(validate_record(self.record), [])

    def test_cli_checks_original_crlf_bytes(self):
        block = render_block(self.record)
        raw = (block + "\n" * 30000).replace("\n", "\r\n").encode("utf-8")
        self.assertGreater(len(raw), 60000)
        self.assertLess(len(raw.decode().replace("\r\n", "\n").encode()), 60000)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "issue.md"
            path.write_bytes(raw)
            result = subprocess.run([sys.executable, str(ROOT / "tools/validators/project_information.py"),
                                     str(path), "--issue-body"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("60000", result.stdout)

    def test_visual_bounds_versions_and_fallback(self):
        for change, message in [
            ({"artifact_id": "missing"}, "unknown artifacts"),
            ({"artifact_id": "measurement-report"}, "image artifact"),
            ({"version": "wrong"}, "match selected"),
            ({"alt": " "}, "alternative text"),
            ({"focal_point": {"x": -0.1, "y": 0.5}}, "minimum"),
            ({"crop": {"x": 0.9, "y": 0, "width": 0.2, "height": 1}}, "image bounds"),
            ({"crop": {"x": 0, "y": 0, "width": 0, "height": 1}}, "exclusiveMinimum"),
        ]:
            with self.subTest(change=change):
                record = copy.deepcopy(self.record)
                record["headline_visual"].update(change)
                self.assertIn(message, "\n".join(validate_record(record)))
        self.record["headline_visual"] = None
        self.assertEqual(validate_record(self.record), [])
        self.record["artifacts"][1]["resource"]["availability"].update(value=None, assurance="unknown")
        self.record["preview"]["last_working_artifact_id"] = None
        self.assertEqual(validate_record(self.record), [])

    def test_artifact_links_relationships_and_independent_preview(self):
        self.assertEqual(validate_record(self.record), [])
        for change, message in [
            ({"version": "latest"}, "mutable aliases"),
            ({"uri": "https://host.example/image?X-Amz-Signature=secret"}, "signed URLs"),
            ({"viewer_uri": "https://host.example/view?token=secret"}, "signed URLs"),
            ({"source_pr": "https://github.com/other/repo/pull/1"}, "listed repository"),
            ({"derived_from_id": "snapshot-v2"}, "reference cycle"),
            ({"checkpoint_id": "missing"}, "unknown checkpoints"),
            ({"thumbnail_artifact_id": "measurement-report"}, "image artifact"),
        ]:
            with self.subTest(change=change):
                record = copy.deepcopy(self.record)
                record["artifacts"][2]["resource"].update(change)
                self.assertIn(message, "\n".join(validate_record(record)))
        self.record["preview"]["last_working_artifact_id"] = "snapshot-v2"
        self.assertIn("requires available evidence", "\n".join(validate_record(self.record)))
        self.record["preview"]["last_working_artifact_id"] = "snapshot-v1"
        self.record["artifacts"][1]["resource"]["thumbnail_artifact_id"] = "snapshot-v2"
        self.record["artifacts"][2]["resource"]["thumbnail_artifact_id"] = "snapshot-v1"
        self.assertIn("cycle", "\n".join(validate_record(self.record)))

    def test_nested_context_cycles_and_immutable_artifact_update(self):
        for group in ("pillars", "checkpoints"):
            with self.subTest(group=group):
                record = copy.deepcopy(self.record)
                child = copy.deepcopy(record[group][0])
                child["id"] = "child"
                child["parent_id"] = record[group][0]["id"]
                record[group].append(child)
                self.assertEqual(validate_record(record), [])
                record[group][0]["parent_id"] = "child"
                self.assertIn("cycle", "\n".join(validate_record(record)))
        body = render_block(self.record)
        for key, value in [("version", "snapshot-3"), ("uri", "https://host.example/different"),
                           ("media_type", "image/jpeg"), ("access", "public")]:
            with self.subTest(key=key):
                changed = copy.deepcopy(self.record)
                changed["artifacts"][2]["resource"][key] = value
                with self.assertRaisesRegex(ValueError, "immutable"):
                    replace_record(body, changed, expected_digest=body_digest(body))
        changed = copy.deepcopy(self.record)
        changed["artifacts"][2]["resource"]["availability"]["value"] = "available"
        self.assertEqual(extract_record(replace_record(body, changed, expected_digest=body_digest(body))), changed)

    def test_real_project_scaffold_update_and_stale_rejection(self):
        skill = ROOT / ".github/skills/project-information"
        record = json.loads((skill / "real-project.json").read_text())
        # The gh display snapshot adds exactly one final LF absent from raw body.
        original = (skill / "real-project-issue.md").read_text().removesuffix("\n")
        self.assertEqual(body_digest(original), "54b7450bade47c9c303493597f94ca6784eeeed8c779dcc9bc5e5be9ae8c09cc")
        self.assertNotIn(START, original)
        plan = (ROOT / "assets/_playbook-test/voxel/plan.md").read_text()
        self.assertIn("Pure-Python voxel writer", plan)
        self.assertIn("39d15b6980bd765f9cdc3d031b86b46ca24032fb", record["sources"][1]["uri"])
        model = (ROOT / "assets/_playbook-test/voxel/exports/ship.glb").read_bytes()
        digest = hashlib.sha256(model).hexdigest()
        self.assertEqual("sha256:" + digest, record["sources"][2]["revision"])
        self.assertEqual(len(model), 34404)
        scaffold = original + "\n\n" + render_block(record) + "\n"
        self.assertEqual(extract_record(scaffold, issue_url=record["project"]["tracking_issue"]), record)
        updated = copy.deepcopy(record)
        updated["updated_at"] = "2027-01-02T04:38:00Z"
        implementation = updated["checkpoints"][0]["implementation"]
        implementation.update(value="Committed export bytes inspected; model validity not checked.",
                              assurance="verified", source_ids=["model"], observed_at=updated["updated_at"])
        updated["latest_progress"] = copy.deepcopy(implementation)
        updated["metrics"] = [{"id": "export-bytes", "label": "Committed export size", "unit": "bytes",
                               "reading": {**implementation, "value": len(model)}}]
        self.reviewed_body = replace_record(scaffold, updated, expected_digest=body_digest(scaffold))
        self.assertTrue(self.reviewed_body.startswith(original + "\n\n"))
        self.assertEqual(extract_record(self.reviewed_body), updated)
        self.assertEqual(updated["project"], record["project"])
        self.assertEqual(updated["artifacts"], record["artifacts"])
        self.assertEqual(updated["checkpoints"][0]["verification"]["assurance"], "unknown")
        self.assertIsNone(updated["headline_visual"])
        with self.assertRaisesRegex(ValueError, "stale issue body"):
            replace_record(scaffold + "\nHuman edit", updated, expected_digest=body_digest(scaffold))


if __name__ == "__main__":
    unittest.main()
