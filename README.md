# Shorts Studio • Phase 1A

Run from the repository root with Windows Python 3.11 (tested on 3.11.2). For a fresh environment use the first two commands once.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python -m studio validate projects/rain-letters/ep01/script.json
.\.venv\Scripts\python -m studio inspect projects/rain-letters/ep01/script.json
```

Both commands read UTF-8 JSON relative to the current directory first, then SHORTS_DATA_DIR (default ~/.shorts-studio). Use e.g. `$env:SHORTS_DATA_DIR = 'D:\Shorts'` for private storage outside Git. Keep real scripts under projects/<series_id>/ep01/script.json there and media under the episode's audio, previews, renders and exports folders. The CLI writes nothing. Only the illustrative project belongs in source control.

Exit 0 means a valid plan. Exit 2 means an input error. Missing registered dependencies are listed even on success. There is no renderer. All registry entries are proposed original assets with no files, no license clearance and commercial use blocked pending review. Record source, author, version, license and permitted uses in assets/licenses before enabling anything. No music included.

## Package 1.0

See [complete example](projects/rain-letters/ep01/script.json), [models](studio/schema.py) and [registry](studio/registry.py). Export structural JSON Schema with `.\.venv\Scripts\python -c "from studio.schema import Package; print(Package.model_json_schema())"` (Python dictionary). Run validate for registry and relationship checks.

- Only declared fields are accepted. IDs start with a lowercase ASCII letter followed by up to 63 lowercase letters, digits, underscores or hyphens. Windows device names are reserved. Cast, shot and line IDs share one unique namespace.
- Supply schema_version "1.0", series_id, episode (positive number, title, language en or hi, target_seconds), subtitles boolean, cast, shots and ending. Cast maps id to asset_id and matching language voice_id.
- Shots run in array order. Each has id, environment_id, camera_id, target_seconds, actors, dialogue and optional sfx ID list (default silence). Actors specify unique character_id from cast, position, action_id and expression. present_note requires folded_note.
- Rain stop uses metres, Z up, origin on shelter floor. Left and right marks are (-0.5,0,0) and (0.5,0,0). Wide and two_shot face centre from negative Y. two_shot requires both marks. close_left and close_right aim at the occupied mark on that side. These are planned anchors only.
- Dialogue is ordered by line id entries in array order, each with speaker present in shot and nonblank text. No speech timestamps until audio and visemes exist. Subtitles follow the episode language.
- All durations are positive whole seconds. Shot sum plus final ending.duration_seconds must equal episode.target_seconds. Ending requires type cliffhanger or resolution, line and cta. No reading-speed or speech-fit checks yet.
