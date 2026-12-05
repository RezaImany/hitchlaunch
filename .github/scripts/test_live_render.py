import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location("live_render", Path(__file__).with_name("live-render.py"))
live = importlib.util.module_from_spec(spec)
spec.loader.exec_module(live)
changes_spec = importlib.util.spec_from_file_location("live_changes", Path(__file__).with_name("live-changes.py"))
live_changes = importlib.util.module_from_spec(changes_spec)
changes_spec.loader.exec_module(live_changes)
COMMIT = "a" * 40
REPO = "example/hitchlaunch"


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.intent = live.intent_for("1000", "2", COMMIT, "tea-test", "oregon")
        self.service = {
            "id": "srv-test",
            "name": "hl-1000-2-web",
            "type": "web_service",
            "ownerId": "tea-test",
            "serviceDetails": {"runtime": "image", "plan": "free", "region": "oregon", "numInstances": 1},
        }
        self.env = [{"envVar": {"key": key, "value": value}}
                    for key, value in {"HITCHLAUNCH_MANAGED": "hl-1000-2", "LIVE_RUN_COMMIT": COMMIT}.items()]

    def test_refuses_replacement_with_the_same_name(self):
        with patch.object(live, "services", return_value=[self.service]):
            with self.assertRaisesRegex(ValueError, "differs from the recorded ID"):
                live.resolve_service(self.intent, "srv-deleted")

    def test_refuses_unrelated_service_with_missing_commit_marker(self):
        with patch.object(live, "services", return_value=[self.service]), patch.object(live, "listing", return_value=[]):
            with self.assertRaisesRegex(ValueError, "project and commit markers"):
                live.resolve_service(self.intent)

    def test_refuses_to_recover_in_a_different_workspace(self):
        with patch.object(live, "workspace", return_value="tea-other"), patch.object(live, "render") as api:
            with self.assertRaisesRegex(ValueError, "Recorded workspace differs"):
                live.clean(self.intent, "srv-test")
        api.assert_not_called()

    def test_recovery_after_interrupted_create_is_idempotent(self):
        visible = [self.service]

        def render(path, method="GET", missing=False):
            self.assertEqual(path, "/services/srv-test")
            if method == "DELETE":
                visible.clear()
            return visible[0] if visible else None

        with patch.object(live, "workspace", return_value="tea-test"), patch.object(
                live, "no_registry_login"), patch.object(live, "services", side_effect=lambda _: visible), patch.object(
                live, "listing", return_value=self.env), patch.object(live, "render", side_effect=render) as api, patch.object(
                live.time, "sleep"), patch.object(live, "summary"):
            live.clean(self.intent, None)
            live.clean(self.intent, "srv-test")
        deletes = [call for call in api.call_args_list if call.kwargs.get("method") == "DELETE"]
        self.assertEqual(len(deletes), 1)

    def test_recovery_waits_for_the_list_to_drop_a_deleted_service(self):
        with patch.object(live, "workspace", return_value="tea-test"), patch.object(
                live, "no_registry_login"), patch.object(
                live, "services", side_effect=[[self.service], [self.service], [], []]), patch.object(
                live, "render", return_value=None) as api, patch.object(live.time, "sleep"), patch.object(
                live, "summary") as report:
            live.clean(self.intent, self.service["id"])
        self.assertFalse(any(call.kwargs.get("method") == "DELETE" for call in api.call_args_list))
        self.assertIn("is absent", report.call_args.args[0])


class ChangeSelectionTests(unittest.TestCase):
    def test_rename_away_from_render_selects_the_live_test(self):
        with tempfile.TemporaryDirectory() as temp:
            def git(*args):
                return subprocess.check_output(["git", "-C", temp, *args], text=True).strip()

            git("init", "-q")
            git("config", "user.name", "HitchLaunch fixture")
            git("config", "user.email", "fixture@example.com")
            git("config", "diff.renames", "true")
            source = Path(temp, "providers/render/stack/main.tf")
            source.parent.mkdir(parents=True)
            source.write_text('resource "terraform_data" "fixture" {}\n', encoding="utf-8")
            git("add", ".")
            git("commit", "-qm", "initial")
            before = git("rev-parse", "HEAD")
            git("mv", "providers/render/stack/main.tf", "unrelated.tf")
            git("commit", "-qm", "move adapter")
            previous_dir = Path.cwd()
            os.chdir(temp)
            try:
                self.assertTrue(live_changes.needs_render(before, git("rev-parse", "HEAD")))
            finally:
                os.chdir(previous_dir)


class ReleaseGateTests(unittest.TestCase):
    def setUp(self):
        self.run = {
            "id": 2000, "run_attempt": 1, "workflow_id": 13, "event": "workflow_dispatch",
            "head_branch": "main", "head_repository": {"id": 3},
            "repository": {"id": 3, "full_name": REPO}, "head_sha": COMMIT,
            "html_url": "https://github.com/example/hitchlaunch/actions/runs/2000",
        }
        self.job = {"name": "render / Render lifecycle", "conclusion": "success",
                    "steps": [{"name": live.PASS_STEP, "conclusion": "success"}],
                    "html_url": "https://github.com/example/hitchlaunch/actions/runs/2000/job/123"}
        self.ci_run = {**self.run, "id": 1000, "event": "push", "workflow_id": 12}
        self.ci_jobs = [{"name": name, "conclusion": "success", "steps": []} for name in live.REQUIRED_CI]

    def gate(self):
        def github(path):
            if "/workflows/12/" in path:
                return {"workflow_runs": [self.ci_run]}
            if "/workflows/13/" in path:
                return {"workflow_runs": [self.run]}
            if "/runs/1000/" in path:
                return {"jobs": self.ci_jobs}
            return {"jobs": [self.job]}

        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {
                "GITHUB_REPOSITORY": REPO, "GITHUB_SHA": COMMIT, "GITHUB_OUTPUT": f"{temp}/output",
                "GITHUB_STEP_SUMMARY": f"{temp}/summary",
        }), patch.object(live, "github_json", side_effect=github), patch.object(
            live, "trusted_actions", return_value={12: "push", 13: "workflow_dispatch"}
        ):
            live.release_gate(0)
            return Path(temp, "output").read_text()

    def test_accepts_exact_verified_main_commit(self):
        self.assertIn("run-url=https://github.com/example/hitchlaunch/actions/runs/2000/job/123", self.gate())

    def test_rejects_skipped_evidence(self):
        self.job["steps"][0]["conclusion"] = "skipped"
        with self.assertRaisesRegex(ValueError, "No passing Render lifecycle"):
            self.gate()

    def test_rejects_other_commit(self):
        self.run["head_sha"] = "b" * 40
        with self.assertRaisesRegex(ValueError, "No passing Render lifecycle"):
            self.gate()

    def test_rejects_fork(self):
        self.run["head_repository"] = {"id": 9}
        with self.assertRaisesRegex(ValueError, "No passing Render lifecycle"):
            self.gate()

    def test_rejects_missing_required_ci_check(self):
        self.ci_jobs.pop()
        with self.assertRaisesRegex(ValueError, "No passing required CI"):
            self.gate()


if __name__ == "__main__":
    unittest.main()
