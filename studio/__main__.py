import argparse
import json
import sys
from pathlib import Path
from pydantic import ValidationError

from .registry import DATA, REGISTRY
from .schema import Package


def distinct(pairs: list[tuple]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def load(name: str) -> Package:
    path = Path(name)
    if path.anchor or ".." in path.parts or path.suffix != ".json" or ":" in name:
        raise ValueError("path must be a relative .json file without traversal or drive")
    roots = [Path.cwd().resolve(), DATA]
    for root in roots:
        candidate = (root / path).resolve()
        if candidate.is_relative_to(root) and candidate.is_file():
            return Package.model_validate(json.loads(candidate.read_text(encoding="utf-8-sig"),
                                                     object_pairs_hook=distinct))
    raise ValueError("file missing or outside working/data directory")


def main() -> int:
    if len(sys.argv)>1:
        command = sys.argv[1]
        layered = command in ('import','brief','schema','preview','render','-h','--help')
        if command in ('validate','inspect') and len(sys.argv)>2:
            source = Path(sys.argv[2])
            layered = source.suffix.lower() != '.json' and not str(source).startswith('-')
            if source.suffix.lower()=='.json' and '..' not in source.parts and source.is_file():
                try:
                    raw = json.loads(source.read_text(encoding='utf-8-sig'))
                    layered = isinstance(raw,dict) and raw.get('schema_version')=='2.0'
                except (ValueError,OSError):
                    pass
        if layered:
            from .production import main as run_story
            return run_story(sys.argv[1:])
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["validate", "inspect"])
    parser.add_argument("package")
    args = parser.parse_args()
    try:
        plan = load(args.package)
    except ValidationError as exc:
        for error in exc.errors():
            location = ".".join(map(str, error["loc"])) or "$"
            print(location, error["msg"], file=sys.stderr)
        return 2
    except (OSError, ValueError, RecursionError, RuntimeError) as exc:
        print(f"package: {exc}", file=sys.stderr)
        return 2

    ep = plan.episode
    print(f"Valid {plan.schema_version} | {plan.series_id} #{ep.number} {ep.title} | {ep.language} | {ep.target_seconds}s")
    if args.command == "inspect":
        print(f"Data root {DATA} | subtitles {plan.subtitles}")
        for member in plan.cast:
            print(member.id, member.asset_id, member.voice_id)
        start = 0
        for shot in plan.shots:
            end = start + shot.target_seconds
            print(f"{start:02}-{end:02}s {shot.id}", shot.environment_id, shot.camera_id, *shot.sfx)
            for actor in shot.actors:
                print(" ", actor.position, actor.character_id, actor.action_id, actor.expression)
            for line in shot.dialogue:
                print(" ", line.id, line.speaker, line.text)
            start = end
        print(f"{start:02}-{ep.target_seconds:02}s end card", plan.ending.line, plan.ending.cta)
    for kind, key in sorted(plan.dependencies()):
        print(REGISTRY[kind][key], kind, key)
    print("Render blocked. Planning only.")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main())
