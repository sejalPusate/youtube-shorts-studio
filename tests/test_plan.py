import json
import subprocess
import sys
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from pydantic import ValidationError
from studio.__main__ import load
from studio.schema import Package
from studio.registry import CHARACTERS, REGISTRY, SET, NOTE, character_status

SAMPLE = "projects/rain-letters/ep01/script.json"


class PlanTests(unittest.TestCase):
    def test_sample(self):
        plan = load(SAMPLE)
        self.assertEqual((len(plan.shots), len(plan.cast), plan.episode.target_seconds), (4, 2, 24))
        self.assertIn(("prop", "folded_note"), plan.dependencies())
        for kind, key in plan.dependencies():
            self.assertIn(key, REGISTRY[kind])
        self.assertEqual(REGISTRY["sfx"]["rain"], "missing")
        self.assertIn("en_mira", REGISTRY["voice"])

    def test_adult_cast_and_shelter(self):
        data = load(SAMPLE).model_dump()
        for actor in data["cast"]:
            actor["asset_id"] += "_adult"
        for action in ("gesture", "look_left", "look_right"):
            data["shots"][0]["actors"][0]["action_id"] = action
            refs = Package.model_validate(data).dependencies()
            self.assertIn(("action", action), refs)
            self.assertIn(("character", "mira_adult"), refs)
        self.assertEqual(REGISTRY["prop"]["folded_note"], character_status(NOTE))
        self.assertEqual(REGISTRY["action"]["present_note"], character_status(NOTE))
        for name in ("wide", "two_shot", "close_left", "close_right"):
            self.assertEqual(REGISTRY["camera"][name], character_status(SET))

    def test_character_registry(self):
        self.assertEqual(set(CHARACTERS), {"mira", "tavi", "mira_adult", "tavi_adult"})
        with TemporaryDirectory() as folder:
            path = Path(folder) / "mira.blend"
            self.assertEqual(character_status(path), "missing")
            path.write_bytes(b"invalid")
            self.assertEqual(character_status(path), "unverified")
            path.write_bytes(b"BLENDER-v405")
            self.assertEqual(character_status(path), "unverified")
            path.write_bytes(b"BLENDER-v405" + b"ENDB" + bytes(20))
            self.assertEqual(character_status(path), "available")

    def test_hindi(self):
        data = load(SAMPLE).model_dump()
        data["episode"]["language"] = "hi"
        for member in data["cast"]:
            member["voice_id"] = "hi_" + member["id"]
        data["shots"][1]["dialogue"][0]["text"] = "तुम लौट आए।"
        Package.model_validate(data)

    def test_errors(self):
        for path, value in [
            ("series_id", "../escape"), ("series_id", "com1"), ("schema_version", "2"),
            ("episode.language", "fr"), ("episode.target_seconds", 25),
            ("shots.0.target_seconds", True), ("ending.duration_seconds", 0),
            ("shots.1.id", "s01"), ("cast.1.id", "mira"), ("cast.0.voice_id", "hi_mira"),
            ("cast.0.asset_id", "unknown"), ("shots.0.environment_id", "moon"),
            ("shots.0.actors.0.action_id", "fly"), ("shots.0.actors.0.expression", "angry"),
            ("shots.0.actors.1.position", "left"), ("shots.1.camera_id", "close_right"),
            ("shots.0.actors.0.character_id", "ghost"), ("shots.1.dialogue.0.speaker", "tavi"),
            ("shots.2.dialogue.0.id", "l1"), ("shots.0.sfx.0", "unknown"), ("file", "/etc"),
        ]:
            with self.subTest(path=path):
                data = json.loads(Path(SAMPLE).read_text())
                keys = tuple(int(k) if k.isdigit() else k for k in path.split("."))
                obj = data
                for key in keys[:-1]:
                    obj = obj[key]
                obj[keys[-1]] = value
                with self.assertRaises(ValidationError) as caught:
                    Package.model_validate(data)
                self.assertIn(keys, [e["loc"] for e in caught.exception.errors()])

    def test_cli(self):
        for cmd, path, status, message in [
            ("inspect", SAMPLE, 0, "21-24s end card"),
            ("validate", SAMPLE, 0, "Render blocked"),
            ("validate", "../foo.json", 2, "relative"),
            ("validate", "tests/fixtures/invalid.json", 2, "line 1 column"),
            ("inspect", "tests/fixtures/unsupported.json", 2, "shots.0.camera_id"),
        ]:
            with self.subTest(path=path):
                result = subprocess.run([sys.executable, "-m", "studio", cmd, path],
                                        capture_output=True, encoding="utf8")
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertIn(message, result.stdout + result.stderr)
