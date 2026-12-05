import importlib.util
from pathlib import Path
import unittest


spec = importlib.util.spec_from_file_location("ci_scope", Path(__file__).with_name("ci-scope.py"))
scope = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scope)


class DependabotScopeTests(unittest.TestCase):
    def test_fixture_only(self):
        self.assertEqual(scope.classify({scope.FIXTURE_DOCKERFILE}),
                         {"profile": "docker", "runner": "false", "fixture": "true"})

    def test_runner_only(self):
        self.assertEqual(scope.classify({scope.RUNNER_DOCKERFILE}),
                         {"profile": "docker", "runner": "true", "fixture": "false"})

    def test_shared_image_bump(self):
        self.assertEqual(scope.classify({scope.RUNNER_DOCKERFILE, scope.FIXTURE_DOCKERFILE}),
                         {"profile": "docker", "runner": "true", "fixture": "true"})

    def test_provider_versions_select_compatible_suites(self):
        plan = scope.classify({"providers/oci/modules/network/versions.tf", "providers/oci/stack/versions.tf",
                               "providers/render/stack/versions.tf"})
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
                self.assertEqual(scope.classify(files), {"profile": "all"})


if __name__ == "__main__":
    unittest.main()
