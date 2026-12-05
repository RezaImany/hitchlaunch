import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


spec = importlib.util.spec_from_file_location("ci_scope", Path(__file__).with_name("ci-scope.py"))
scope = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scope)


class DependabotScopeTests(unittest.TestCase):
    def test_fixture_only(self):
        self.assertEqual(scope.classify({scope.FIXTURE_DOCKERFILE}, dependency_update=True),
                         {"profile": "docker", "runner": "false", "fixture": "true"})

    def test_runner_only(self):
        self.assertEqual(scope.classify({scope.RUNNER_DOCKERFILE}, dependency_update=True),
                         {"profile": "docker", "runner": "true", "fixture": "false"})

    def test_shared_image_bump(self):
        self.assertEqual(scope.classify({scope.RUNNER_DOCKERFILE, scope.FIXTURE_DOCKERFILE}, dependency_update=True),
                         {"profile": "docker", "runner": "true", "fixture": "true"})

    def test_provider_versions_select_compatible_suites(self):
        plan = scope.classify({"providers/oci/modules/network/versions.tf", "providers/oci/stack/versions.tf",
                               "providers/render/stack/versions.tf"}, dependency_update=True)
        self.assertEqual(plan["profile"], "terraform")
        dirs = plan["provider-dirs"]
        self.assertEqual(scope.select_suites("terraform", dirs, ""), ["providers/oci", "providers/render"])
        self.assertEqual(scope.select_suites("tofu", dirs, "catalog deploy providers/aws providers/oci/modules/network"),
                         ["providers/oci/modules/network"])

    def test_shared_workflow_mixed_and_unknown_changes_get_full_ci(self):
        for files in (set(), {"shared/modules/docker-bootstrap/versions.tf"},
                      {".github/workflows/ci.yml"}, {"providers/render/stack/main.tf"},
                      {scope.FIXTURE_DOCKERFILE, "providers/render/stack/versions.tf"}):
            with self.subTest(files=files):
                self.assertEqual(scope.classify(files, dependency_update=True), {"profile": "all"})


class DocumentationScopeTests(unittest.TestCase):
    def test_license_and_markdown(self):
        self.assertEqual(scope.classify({"LICENSE", "NOTICE", "README.md", "docs/releasing.md"}),
                         {"profile": "docs"})

    def test_code_templates_and_workflows_get_full_ci(self):
        for path in ("docs/workflow-template.yml", "bin/hitchlaunch", ".github/workflows/ci.yml",
                     "providers/render/stack/main.tf", scope.RUNNER_DOCKERFILE):
            with self.subTest(path=path):
                self.assertEqual(scope.classify({"LICENSE", path}), {"profile": "all"})

    def test_release_commit_and_missing_base_get_full_ci(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)

            def git(*args):
                return subprocess.check_output(["git", *args], cwd=root, text=True).strip()

            def commit():
                git("add", ".")
                git("-c", "user.name=CI Scope Test", "-c", "user.email=ci@example.invalid",
                    "-c", "commit.gpgsign=false", "commit", "-qm", "Update fixture")
                return git("rev-parse", "HEAD")

            def profile(base, head, event):
                output = root / ".git" / "scope-output"
                output.write_text("", encoding="utf-8")
                subprocess.run([sys.executable, "-B", spec.origin, "classify", base, head, "--event", event],
                               cwd=root, env=dict(os.environ, GITHUB_OUTPUT=str(output)), check=True)
                return output.read_text(encoding="utf-8").strip()

            git("init", "-q")
            changelog = root / "CHANGELOG.md"
            changelog.write_text("# Changelog\n\n## [Unreleased]\n", encoding="utf-8")
            base = commit()
            (root / "LICENSE").write_text("Example license\n", encoding="utf-8")
            docs = commit()
            with changelog.open("a", encoding="utf-8") as file:
                file.write("\n## [0.1.0] - 2026-12-05\n\nRelease notes.\n")
            release = commit()
            (root / "README.md").write_text("# Fixture\n", encoding="utf-8")
            after_release = commit()

            self.assertEqual(profile(base, docs, "pull_request"), "profile=docs")
            self.assertEqual(profile(base, docs, "push"), "profile=docs")
            self.assertEqual(profile(docs, release, "pull_request"), "profile=all")
            self.assertEqual(profile(docs, release, "push"), "profile=all")
            self.assertEqual(profile(release, after_release, "push"), "profile=all")
            self.assertEqual(profile("0" * 40, docs, "push"), "profile=all")
            git("tag", "v0.1.0", release)
            self.assertEqual(profile(release, after_release, "push"), "profile=docs")


if __name__ == "__main__":
    unittest.main()
