"""CPU-only tests for profile generation with synthetic /v1/models replies."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest

ROOT = Path(__file__).resolve().parents[1]
QWEN = ROOT / "file.qwen4-35b-a3b"
SUFFIXES = {262144: "", 524288: "-512k", 1048576: "-1m"}


class ModelContextTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.scratch = Path(self.temp.name)

    def invoke(self, project, base, requested, home, actual=None, model=None):
        config = tomllib.loads((project / "codex-client" / f"{base}.config.toml").read_text())
        listing = {"data": [{"id": config["model"] if model is None else model,
                              "max_model_len": requested if actual is None else actual}]}
        return subprocess.run(
            [sys.executable, str(ROOT / "model_context.py"), base, str(project), str(requested)],
            input=json.dumps(listing), text=True, capture_output=True, check=False,
            env={**os.environ, "CODEX_HOME": str(home)},
        )

    def verify_pair(self, home, base, window, model):
        name = base + SUFFIXES[window]
        profile_file = home / f"{name}.config.toml"
        catalog_file = home / f"{name}-models.json"
        profile = tomllib.loads(profile_file.read_text())
        catalog = json.loads(catalog_file.read_text())
        self.assertEqual(profile["model"], model)
        self.assertEqual(profile["model_catalog_json"], catalog_file.name)
        self.assertEqual(profile["model_context_window"], window)
        matching = [row for row in catalog["models"] if row["slug"] == model]
        self.assertEqual(len(matching), 1)
        self.assertEqual(matching[0]["context_window"], window)
        self.assertEqual(matching[0]["max_context_window"], window)
        self.assertEqual(profile_file.stat().st_mode & 0o777, 0o600)
        self.assertEqual(catalog_file.stat().st_mode & 0o777, 0o600)
        return profile_file, catalog_file

    def qwen_copy(self):
        project = self.scratch / "project"
        folder = project / "codex-client"
        shutil.copytree(QWEN / "codex-client", folder)
        return project, folder

    def test_repository_templates_and_supported_windows(self):
        files = sorted(ROOT.glob("file.*/codex-client/*.config.toml"))
        self.assertEqual(len(files), 6)
        self.assertIn(QWEN / "codex-client/qwen4.config.toml", files)
        for template in files:
            base = template.name.removesuffix(".config.toml")
            model = tomllib.loads(template.read_text())["model"]
            for window in SUFFIXES:
                with self.subTest(base=base, window=window):
                    home = self.scratch / base / str(window)
                    result = self.invoke(template.parent.parent, base, window, home)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn(f"codex --profile {base + SUFFIXES[window]}", result.stdout)
                    self.verify_pair(home, base, window, model)

    def test_legal_toml_spacing_digit_separator_and_comment(self):
        project, folder = self.qwen_copy()
        template = folder / "qwen4.config.toml"
        template.write_text(template.read_text().replace(
            "model_context_window = 262144", "model_context_window=262_144 # reserve window"))
        home = self.scratch / "home"
        result = self.invoke(project, "qwen4", 524288, home)
        self.assertEqual(result.returncode, 0, result.stderr)
        profile, catalog = self.verify_pair(home, "qwen4", 524288, "qwen4-35b-a3b")
        self.assertIn("model_context_window=524288 # reserve window", profile.read_text())

    def test_default_profile_references_renamed_source_catalog(self):
        project, folder = self.qwen_copy()
        template = folder / "qwen4.config.toml"
        template.write_text(template.read_text().replace(
            'model_catalog_json = "qwen4-models.json"',
            "model_catalog_json='source-models.json' # descriptive source name"))
        (folder / "qwen4-models.json").rename(folder / "source-models.json")
        home = self.scratch / "home"
        result = self.invoke(project, "qwen4", 262144, home)
        self.assertEqual(result.returncode, 0, result.stderr)
        profile, catalog = self.verify_pair(home, "qwen4", 262144, "qwen4-35b-a3b")
        self.assertIn("model_catalog_json='qwen4-models.json' # descriptive source name", profile.read_text())

    def test_stale_or_wrong_catalog_rejected_before_install(self):
        project, folder = self.qwen_copy()
        catalog = folder / "qwen4-models.json"
        data = json.loads(catalog.read_text())
        data["models"][0]["max_context_window"] = 131072
        catalog.write_text(json.dumps(data))
        home = self.scratch / "home"
        result = self.invoke(project, "qwen4", 524288, home)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Catalog must contain one matching model", result.stderr)
        self.assertFalse(home.exists())

    def test_duplicate_catalog_slug_rejected_before_install(self):
        project, folder = self.qwen_copy()
        catalog = folder / "qwen4-models.json"
        data = json.loads(catalog.read_text())
        data["models"].append(data["models"][0])
        catalog.write_text(json.dumps(data))
        home = self.scratch / "home"
        result = self.invoke(project, "qwen4", 262144, home)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Catalog must contain one matching model", result.stderr)
        self.assertFalse(home.exists())

    def test_wrong_template_window_rejected_before_install(self):
        project, folder = self.qwen_copy()
        template = folder / "qwen4.config.toml"
        template.write_text(template.read_text().replace(
            "model_context_window = 262144", "model_context_window = 131072"))
        home = self.scratch / "home"
        result = self.invoke(project, "qwen4", 524288, home)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Profile context does not match", result.stderr)
        self.assertFalse(home.exists())

    def test_wrong_model_or_server_window_rejected_without_install(self):
        for kwargs in ({"model": "other-model"}, {"actual": 262144}):
            with self.subTest(**kwargs):
                home = self.scratch / "home"
                result = self.invoke(QWEN, "qwen4", 524288, home, **kwargs)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(home.exists())

    def test_repeat_preserves_exact_bytes_and_mtime(self):
        home = self.scratch / "home"
        result = self.invoke(QWEN, "qwen4", 524288, home)
        self.assertEqual(result.returncode, 0, result.stderr)
        pair = self.verify_pair(home, "qwen4", 524288, "qwen4-35b-a3b")
        before = [(f.read_bytes(), f.stat().st_mtime_ns) for f in pair]
        result = self.invoke(QWEN, "qwen4", 524288, home)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(before, [(f.read_bytes(), f.stat().st_mtime_ns) for f in pair])

    def test_conflicting_profile_does_not_create_catalog_or_overwrite(self):
        home = self.scratch / "home"
        home.mkdir()
        profile = home / "qwen4-512k.config.toml"
        profile.write_text("# existing profile\n")
        result = self.invoke(QWEN, "qwen4", 524288, home)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Refusing to overwrite", result.stderr)
        self.assertEqual(profile.read_text(), "# existing profile\n")
        self.assertFalse((home / "qwen4-512k-models.json").exists())

    def test_symlink_catalog_is_not_followed(self):
        home = self.scratch / "home"
        home.mkdir()
        outside = self.scratch / "outside.json"
        outside.write_text("keep me")
        (home / "qwen4-512k-models.json").symlink_to(outside)
        result = self.invoke(QWEN, "qwen4", 524288, home)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Refusing to overwrite", result.stderr)
        self.assertEqual(outside.read_text(), "keep me")
        self.assertFalse((home / "qwen4-512k.config.toml").exists())


if __name__ == "__main__":
    unittest.main()
