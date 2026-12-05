import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

GUARD = Path(__file__).with_name("check_credentials.py").resolve()


class CredentialGuardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git("init", "-q")
        self.git("config", "user.name", "Guard test")
        self.git("config", "user.email", "guard@example.invalid")
        self.git("config", "core.hooksPath", str(self.root / "no-hooks"))
        self.git("-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "Initial")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, stderr=subprocess.PIPE)

    def stage(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")
        self.git("add", "-f", "--", name)

    def guard(self, *args, input=None):
        return subprocess.run([sys.executable, str(GUARD), *args], cwd=self.root,
                              input=input, capture_output=True, text=True)

    def test_clean_content_passes(self):
        self.stage("settings.json", json.dumps({"project": "liturgicalbooks"}))
        self.assertEqual(self.guard("--staged").returncode, 0)

    def test_renamed_google_key_is_rejected_without_echoing_secret(self):
        secret = "synthetic-test-value-never-real"
        self.stage("nested/renamed.json", json.dumps({"type": "service_account", "private_key": secret}))
        result = self.guard("--staged")
        self.assertEqual(result.returncode, 1)
        self.assertIn("nested/renamed.json", result.stderr)
        self.assertNotIn(secret, result.stderr + result.stdout)

    def test_pem_private_key_in_unusual_file_is_rejected(self):
        self.stage("notes.txt", "-----BEGIN " + "PRIVATE KEY-----\nsynthetic\n")
        self.assertEqual(self.guard("--staged").returncode, 1)

    def test_historical_key_deleted_later_still_blocks_push(self):
        self.stage("renamed.json", json.dumps(dict(type="service_account", private_key="synthetic")))
        self.git("-c", "commit.gpgsign=false", "commit", "-qm", "Synthetic fixture")
        self.git("rm", "-q", "renamed.json")
        self.git("-c", "commit.gpgsign=false", "commit", "-qm", "Delete fixture")
        tip = self.git("rev-parse", "HEAD").decode().strip()
        line = f"refs/heads/test {tip} refs/heads/test {'0' * 40}\n"
        self.assertEqual(self.guard("--pre-push", input=line).returncode, 1)

    def test_push_deletion_needs_no_scan(self):
        line = f"(delete) {'0' * 40} refs/heads/test {'1' * 40}\n"
        self.assertEqual(self.guard("--pre-push", input=line).returncode, 0)

    def test_public_certificate_is_allowed(self):
        self.stage("public.pem", "-----BEGIN " + "CERTIFICATE-----\nsynthetic\n")
        self.assertEqual(self.guard("--staged").returncode, 0)


if __name__ == "__main__":
    unittest.main()
