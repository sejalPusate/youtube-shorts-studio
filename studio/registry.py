"""Only reviewed assets may eventually be enabled here."""
from pathlib import Path
import os
from importlib.util import find_spec

DATA = Path(os.environ.get("SHORTS_DATA_DIR") or Path.home() / ".shorts-studio").expanduser().resolve()
CHARACTERS = {
    name: DATA / "assets" / "characters" / f"{name}.blend"
    for name in ("mira", "tavi", "mira_adult", "tavi_adult")
}
SET = DATA / "assets" / "environments" / "rain_stop.blend"
NOTE = DATA / "assets" / "props" / "folded_note.blend"
MODEL = DATA / "models" / "kitten-0.8-int8"
VOICES = {"en_mira": "expr-voice-2-f", "en_tavi": "expr-voice-2-m",
          "hi_mira": "hi+f3", "hi_tavi": "hi+m3"}
VOICES.update({f"en_{sex}{i}": f"expr-voice-{i}-{sex}" for sex in "fm" for i in range(2, 6)})
VOICES.update({"hi_f3": "hi+f3", "hi_m3": "hi+m3"})


def voice_status(voice: str) -> str:
    if not find_spec("espeakng_loader"):
        return "missing"
    if voice.startswith("en_") and not (
        find_spec("onnxruntime") and find_spec("numpy") and
        all((MODEL / name).is_file() for name in ("kitten_tts_nano_v0_8.onnx", "voices.npz"))
    ):
        return "missing"
    return "available"


def character_status(path: Path) -> str:
    """Check uncompressed 4.5 x64 file boundaries. Rig QA is done in Blender."""
    try:
        with path.open("rb") as stream:
            if stream.read(12) != b"BLENDER-v405":
                return "unverified"
            stream.seek(-24, os.SEEK_END)
            return "available" if stream.read(4) == b"ENDB" else "unverified"
    except FileNotFoundError:
        return "missing"
    except OSError:
        return "unverified"


SET_STATUS = character_status(SET)
NOTE_STATUS = character_status(NOTE)
REGISTRY = {
    "set": {"rain_stop": SET_STATUS},
    "character": {name: character_status(path) for name, path in CHARACTERS.items()},
    "action": dict.fromkeys(("idle", "nod", "wave", "look_up", "look_left", "look_right",
                             "gesture"), "available") | {"present_note": NOTE_STATUS},
    "expression": dict.fromkeys(("neutral", "worried", "smile", "curious"), "available"),
    "camera": dict.fromkeys(("wide", "two_shot", "close_left", "close_right"), SET_STATUS),
    "prop": {"folded_note": NOTE_STATUS},
    "voice": {voice: voice_status(voice) for voice in VOICES},
    "sfx": {"rain": "missing"},
}


def reference(kind: str):
    def check(value: str) -> str:
        if value not in REGISTRY[kind]:
            raise ValueError(f"unsupported {kind}, choose from {', '.join(REGISTRY[kind])}")
        return value
    return check
