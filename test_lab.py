"""Offline functional checks. Do not start training, Ollama or a browser."""
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch
import urllib.request

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "app"))
import chat
import hub
import services


def examples():
    return json.loads((ROOT / "app" / "starter.json").read_text(encoding="utf-8"))


class LabTests(unittest.TestCase):
    def test_starter(self):
        rows = hub.validate(examples())
        self.assertEqual(len(rows), 10)
        self.assertEqual(sum(r["split"] == "validate" for r in rows), 2)

    def test_duplicate_across_splits(self):
        rows = examples()
        rows[1]["question"] = rows[0]["question"].upper() + " "
        with self.assertRaises(ValueError):
            hub.validate(rows)

    def test_validation_required(self):
        rows = examples()
        for row in rows:
            row["split"] = "train"
        with self.assertRaises(ValueError):
            hub.validate(rows)

    def test_reference_is_idle(self):
        snap = hub.Hub().snapshot()
        self.assertFalse(snap["active"])
        self.assertEqual(snap["status"], "Recorded test")
        self.assertEqual([r["step"] for r in snap["rows"]], list(range(9)))
        for row in snap["rows"]:
            self.assertEqual(len(row["units"]), 128)
            self.assertTrue(all(math.isfinite(v) for v in row["units"]))
        self.assertAlmostEqual(snap["best"][1], min(r["val"] for r in snap["rows"]))

    def test_power(self):
        lab = hub.Hub()
        lab.act("off", {})
        end = time.monotonic() + 3
        while lab.snapshot()["power"] != "off" and time.monotonic() < end:
            time.sleep(0.01)
        self.assertEqual(lab.snapshot()["power"], "off")
        lab.act("on", {})
        self.assertEqual(lab.snapshot()["power"], "on")
        self.assertFalse(lab.snapshot()["active"])

    def test_existing_chat_reused(self):
        manager = Mock()
        with patch.object(chat, "check", return_value="ready"):
            chat.ensure(manager, "WebUI")
        manager.start.assert_not_called()

    def test_chat_stops_only_owned(self):
        manager = services.Services()
        proc = Mock()
        manager.owned["WebUI"] = proc
        with patch.object(services, "endprocess") as end:
            manager.disable()
            manager.disable()
            end.assert_called_once_with(proc)

    def test_clean_lab(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            shutil.copytree(ROOT / "app", root / "app",
                            ignore=shutil.ignore_patterns("paths.json", "__pycache__"))
            (root / "data").mkdir()
            shutil.copyfile(ROOT / "data/reference.json", root / "data/reference.json")
            proc = subprocess.Popen([sys.executable, "-I", "-B", str(root / "app/hub.py")],
                                    env=dict(os.environ, LAB_NO_BROWSER="1"), cwd=root)
            try:
                end = time.monotonic() + 12
                while time.monotonic() < end and proc.poll() is None:
                    try:
                        if services.local_get(services.URL + "/ping") == {"lipiarc_lab": "v1"}:
                            break
                    except OSError:
                        time.sleep(0.1)
                self.assertIsNone(proc.poll())
                self.assertFalse(services.local_get(services.URL + "/live")["active"])
                self.assertEqual(services.local_get(services.URL + "/data"), examples())
                self.assertEqual(list((root / "runs").iterdir()), [])
            finally:
                if proc.poll() is None:
                    proc.terminate()
                proc.wait(timeout=8)
