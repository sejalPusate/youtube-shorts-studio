# Shorts Studio

The default renderer is a local, CPU-based 2.5D compositor. It turns an approved version 2.0 screenplay into vertical MP4s with speech, animated portraits, backgrounds, cuts, captions and an end card. The original Blender projects, tools, version 1 planner and layered proof remain available.

## Start with the example

Run in PowerShell from the repository root on the configured workstation. [Borrowed Light](projects/borrowed-light/story.json) follows lighthouse engineer Isha and her retired father Nalin. The [Hindi edition](projects/borrowed-light/story.hi.json) uses the same character designs and shot IDs. The three episodes run 45, 45 and 48 seconds at the planned frame rates.

~~~powershell
$env:SHORTS_DATA_DIR='D:\ShortsStudio'
$py='.\.venv\Scripts\python'
& $py -m studio validate projects/borrowed-light/story.json
& $py -m studio import projects/borrowed-light/story.json
& $py -m studio inspect borrowed-light
& $py -m studio preview borrowed-light --episode 1 --shots blackout --preset final
& $py -m studio preview borrowed-light --episode 1 --shots shore,signal,doubt
& $py -m studio import projects/borrowed-light/story.hi.json
& $py -m studio preview borrowed-light --lang hi --shots blackout
~~~

* **Validate** checks structure, references, continuity, rights declarations and media. A missing voice profile produces a warning. To measure speech before rendering, run `& $py -m studio validate borrowed-light --timing 1`. This creates or reuses actual WAVs and Rhubarb cues for episode 1, checks the tighter frame budget of the two presets and writes no video.
* **Import** snapshots a screenplay and copies declared local assets. Edit the source and reimport. Each series and language has its own current revision. Reusing an actor ID locks the identity, including its voice and speed. Outfits can change. Use a new series ID to recast.
* **Preview** defaults to the first two shots of episode 1 without the end card. `--all` previews each episode. `--shots` takes unique IDs within one episode and uses screenplay order. The draft preset is 270×480 at 10 fps. Use it to check staging and acting before the more expensive 1080×1920, 24 fps final preset.
* **Render** is a separate, explicit command. Run only after review. It includes the ending and optional CTA. The series command produces one MP4 per episode. The language defaults to English for an imported ID. Add `--lang hi` for Hindi.

~~~powershell
# After approval, choose the scope and quality you want.
& $py -m studio render borrowed-light --episode 1 --preset final
& $py -m studio render borrowed-light --all --preset draft
~~~

Look under `D:\ShortsStudio\projects\<series>\<language>\epNN\previews` or `exports`. Each MP4 has a JSON sidecar with frame starts, cues relative to each shot, audio provenance and build hashes. The language folder also contains `revisions` and `cache`. Keep those private. The renderer streams frames directly into FFmpeg using a separate worker. Ctrl+C stops the job. Repeat the same command to reuse completed shots, backgrounds and analyzed lines. The interrupted shot starts over. A new edit can invalidate affected shots. Cache storage grows over time. Run one job at a time.

## Write your own story

Use a UTF-8 text file for an idea, pointers or prose. `& $py -m studio brief idea.txt` prints a writing prompt with the schema. You can write the JSON yourself or manually supply the prompt and an example to ChatGPT. Review the returned JSON, remove Markdown fences, save as `story.json`, validate, import and preview. No account connection, automatic story service or API is involved. `& $py -m studio schema` prints the machine-readable schema. The [models](studio/story.py) also enforce cross-field rules.

| Part | Supported choices and checks |
| --- | --- |
| Story | Use `schema_version` "2.0", a unique `series_id`, title, premise, `en` or `hi`, shared cast and locations, and one or more episodes. Use lowercase portable IDs. Unknown fields and duplicate JSON keys fail. |
| Continuity | Number episodes from 1. In a series copy the previous `ends_with` fact map into `starts_with`. Track question IDs with `opens` and `resolves`. A cliffhanger needs an open question. A standalone story or series finale must use `resolution` with no pending questions. Human review still determines whether the story makes sense. |
| Character | Ages 18–95 with age bands, oval or angular face, skin, hair and eye RGB hex colors without #, eye size, face width, shoulders and height. Choose bob, curls, crop, bun or swept hair. Add glasses, earrings, freckles or beard. Each named outfit selects knit, coat or uniform with fabric, accent and optional scarf. |
| Performance | Select outfit and left/right facing per shot. Actions are `idle`, `look_up`, `nod`, `wave`, `hand_to_heart` or `shake_head`. Expressions are neutral, smile, worried, surprised, sad or determined. Breathing and blinks are automatic. Only a visible speaker articulates. |
| Setting | A room supports books, lamp and clock. The coast supports boat, beacon and moon. Illustration uses an imported PNG as a single background. Choose day, dusk or night, neutral, warm or cool lighting, and clear, rain or snow outdoors. Sound choices are silence, surf or clock with the clock prop. |
| Shot | `establish` takes no actors, `medium` and `portrait` take one, `two_shot` takes two in left-to-right order. Choose push, pull, pan or still, plus cut or fade-in. Shots last 1–30 seconds, rounded to frames. The end card lasts 2–8 seconds. Keep its text short. |
| Dialogue | Give each shot and line a unique ID within the episode. Use short lines up to 86 characters. `pause` is seconds before a line. Remaining time holds the reaction. Overruns stop the render. Adjust the wording, pause or shot length. `offset_ms` shifts recognition cues by up to 500 ms. Captions follow voiced intervals with approximate splits for long lines. |
| Voice | English Kitten Nano profiles `en_f2` through `en_f5` and `en_m2` through `en_m5`. Hindi eSpeak NG profiles `hi_f3` and `hi_m3` sound synthetic, with approximate phonetic lip sync. Speed ranges from 0.65 to 1.5. An imported line recording bypasses TTS. |

Scenes are composed from supported layers. Full-body walking, interacting hands, arbitrary object manipulation, free camera paths and automatic drawing from prose are outside this set. Unrecognized actions fail validation. A line mentioning an object cannot create that object. Plan close-ups and reaction cuts accordingly.

### Bring your own media

Declare each file in `media`. Example for a backdrop you created yourself, after confirming the rights.

~~~json
"media": {
  "loft": {"kind":"illustration","source":"Original loft painting by me","license":"Owned, commercial use permitted","authorized":true}
}
~~~

Put `assets/loft.png` beside the source screenplay and use `{"setting":"illustration","image":"loft","time":"day"}` in the location library. PNGs are center-cropped to cover the wide plate. Use portrait or square art up to 4096 pixels per side. Use `recording` as the media kind for a dialogue line's `recording` ID or `ambience` for an episode's looping low-volume `ambience` ID. These use `assets/<id>.wav`, non-silent 16-bit PCM, mono or stereo, 8–96 kHz, up to 120 seconds. Each file must be at most 50 MB. Record the real source, license and commercial-use restrictions. Authorization is your declaration. The software cannot verify ownership. The example uses procedural clock and surf effects and contains no music.

## Local requirements

Tested with Windows Python 3.11.2. The CLI environment uses [requirements.txt](requirements.txt) and [requirements-voice.txt](requirements-voice.txt). The OpenCV worker uses a **separate** Python with [requirements-layers.txt](requirements-layers.txt) because these environments use different NumPy versions. It defaults to the base Python executable of the CLI environment. Set `LAYERS_PYTHON` to override it. No installation or download occurs in the CLI.

This workstation already has FFmpeg Essentials 9.1 with libass and ffprobe together, Rhubarb 1.14.0, Segoe UI and Nirmala UI. Set `FFMPEG_EXE` and `RHUBARB_EXE` for other paths. Keep the verified English model files under `$env:SHORTS_DATA_DIR\models\kitten-0.8-int8`. See [preflight](docs/PREFLIGHT.md) and [progress](docs/PROGRESS.md) for tool paths, model sources, licensing notes and verified commands. The configured data root is D:\ShortsStudio. Without the environment setting the legacy fallback is the user's .shorts-studio folder.

~~~powershell
& $py -m unittest discover -s tests -v
~~~

## Existing 3D workflow

Keep using the original Blender and Phase 6 commands in [progress](docs/PROGRESS.md). The v1 planning commands below read relative JSON from the workspace or the data root and list dependency status. The new renderer takes v2 screenplays. Legacy files remain unchanged.

~~~powershell
& $py -m studio validate projects/rain-letters/ep01/script.json
& $py -m studio inspect projects/rain-letters/ep01/script.json
~~~

## Package 1.0

See [complete example](projects/rain-letters/ep01/script.json), [models](studio/schema.py) and [registry](studio/registry.py). Export structural JSON Schema with `.\.venv\Scripts\python -c "from studio.schema import Package; print(Package.model_json_schema())"` (Python dictionary). Run validate for registry and relationship checks.

- Only declared fields are accepted. IDs start with a lowercase ASCII letter followed by up to 63 lowercase letters, digits, underscores or hyphens. Windows device names are reserved. Cast, shot and line IDs share one unique namespace.
- Supply schema_version "1.0", series_id, episode (positive number, title, language en or hi, target_seconds), subtitles boolean, cast, shots and ending. Cast maps id to asset_id and matching language voice_id.
- Shots run in array order. Each has id, environment_id, camera_id, target_seconds, actors, dialogue and optional sfx ID list (default silence). Actors specify unique character_id from cast, position, action_id and expression. present_note requires folded_note.
- Rain stop uses metres, Z up, origin on shelter floor. Left and right marks are (-0.5,0,0) and (0.5,0,0). Wide and two_shot face centre from negative Y. two_shot requires both marks. close_left and close_right aim at the occupied mark on that side. These are planned anchors only.
- Dialogue is ordered by line id entries in array order, each with speaker present in shot and nonblank text. No speech timestamps until audio and visemes exist. Subtitles follow the episode language.
- All durations are positive whole seconds. Shot sum plus final ending.duration_seconds must equal episode.target_seconds. Ending requires type cliffhanger or resolution, line and cta. No reading-speed or speech-fit checks yet.
