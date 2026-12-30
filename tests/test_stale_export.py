"""Regressions for stale export."""

import hashlib
import json
import stat
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from artifactsealkit import analyze

ROOT = Path(__file__).resolve().parents[1] / "examples"


def example(name="stale_export"):
    return json.loads((ROOT / (name + ".json")).read_text(encoding="utf-8"))


class StaleExportTests(unittest.TestCase):
    def test_published_report_and_input_stability(self):
        data = example()
        self.assertEqual(analyze(data, ROOT), example("stale_export.report"))
        self.assertEqual(data, example())

    def test_undeclared_file_breaks_otherwise_matching_bundle(self):
        data = example()
        result = analyze(data, ROOT)
        self.assertFalse(result["ok"])
        self.assertEqual(
            result["summary"], {"matched": 1, "declared": 1, "failed": 0, "undeclared": 1}
        )
        del data["inventory_dirs"]
        self.assertTrue(analyze(data, ROOT)["ok"])

    def test_inventory_is_scoped_sorted_and_deduplicated(self):
        with TemporaryDirectory() as folder:
            base = Path(folder)
            (base / "out/sub").mkdir(parents=True)
            for path in ("out/sub/old", "out/.stale", "other", "out/new"):
                (base / path).write_bytes(b"fresh")
            data = {
                "files": {"out/new": hashlib.sha256(b"fresh").hexdigest()},
                "inventory_dirs": ["out/sub", "out"],
            }
            got = analyze(data, base)["details"]["failures"]
            self.assertEqual([v["path"] for v in got], ["out/.stale", "out/sub/old"])
            for extra in got:
                data["files"][extra["path"]] = data["files"]["out/new"]
            self.assertTrue(analyze(data, base)["ok"])

    def test_malformed_roots_fail_before_scan(self):
        for roots in ([], "out", [".."], ["bundle", "bundle"], ["record.txt"], ["absent"], [None]):
            with self.subTest(roots=roots), self.assertRaises(ValueError):
                analyze(dict(example(), inventory_dirs=roots), ROOT)

    def test_linked_folder_is_rejected(self):
        with TemporaryDirectory() as folder:
            base = Path(folder)
            (base / "out").mkdir()
            try:
                (base / "out/back").symlink_to(base, target_is_directory=True)
            except OSError:
                # Standard Windows sessions may lack permission to create symlinks.
                (base / "out/back").touch()
                original = Path.lstat

                def fake_lstat(path):
                    return (
                        SimpleNamespace(st_mode=stat.S_IFLNK)
                        if path.name == "back"
                        else original(path)
                    )

                with (
                    patch.object(Path, "lstat", fake_lstat),
                    self.assertRaisesRegex(ValueError, "linked"),
                ):
                    analyze(dict(example(), inventory_dirs=["out"]), base)
                return
            with self.assertRaisesRegex(ValueError, "linked"):
                analyze(dict(example(), inventory_dirs=["out"]), base)
