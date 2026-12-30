# 2026-12-30 • Phase 1A passed

Read PLAN.md. Implemented strict package 1.0, offline registry and CLI. No preflight or render claimed. The Folded Promise is an original planning fixture. All 18 referenced capabilities remain missing. No audio, models or media generated.

## Verification (PowerShell)

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python -m studio validate projects/rain-letters/ep01/script.json
.\.venv\Scripts\python -m studio inspect projects/rain-letters/ep01/script.json
```

Four tests passed in 8.970 seconds including negative subtests. Validate succeeded and listed missing assets. Inspect succeeded with Mira and Tavi, four shots (5+5+5+6 seconds) and a 3-second final card. Both reported rendering blocked.

## Setup record

`python -m venv .venv` succeeded. Initial `.\.venv\Scripts\python -m pip install --disable-pip-version-check --retries 1 pydantic==2.12.5` failed with WinError 10013. Approved retry succeeded.

```powershell
.\.venv\Scripts\python -m pip install --disable-pip-version-check --only-binary=:all: --index-url https://pypi.org/simple pydantic==2.12.5
.\.venv\Scripts\python -m pip freeze | Set-Content -Encoding ascii requirements.txt
```

PyPI wheels, approximate pip sizes and installed license metadata

| Package | Version | Size | License |
|---|---|---|---|
| pydantic | 2.12.5 | 463 kB | MIT |
| pydantic_core | 2.41.5 | 2 MB | MIT |
| annotated-types | 0.9.0 | 13 kB | MIT |
| typing-inspection | 0.4.5 | 14 kB | MIT |
| typing_extensions | 4.16.0 | 45 kB | PSF-2.0 |

Next gate awaits instruction. Verify workstation prerequisites before attempting a real vertical draft with explicitly available, reviewed assets. No render, voice quality, timing or subtitle layout verified.

## 2026-12-30 | Workstation preflight
[Preflight](PREFLIGHT.md) recorded hardware, four passing tests and a successful standalone FFmpeg encode. Phase 2 paused pending Blender and ffprobe availability, a timed CPU render and a verified video export. No installs or media outputs.

## 2026-12-30 | CPU preflight passed
Blender 4.5.18 LTS and FFmpeg/ffprobe 9.1 configured. Cube render with PNG save took 1.384 s. Verified cube.mp4 in D:\ShortsStudio\renders\preflight. Workstation ready for Phase 2. Awaiting instruction.

## 2026-12-30 | Phase 2 passed

Original Mira and Tavi v1. Procedural geometry and materials created in engine/blender/figurines.py with Blender 4.5.18. No external art, audio or third-party asset licensing conditions identified. Uncompressed editable files in D:\ShortsStudio\assets\characters (mira.blend and tavi.blend). Both were reloaded for rendering. studio/registry.py checks 4.5 file boundaries at startup. The sample validates with two available characters. Other scene-level capabilities remain missing, including action and expression adapters.

Rotate Head, Arm.L/R and Brow.L/R, scale Blink.L/R Z from 1 to 0.06, use Mouth shape keys Smile, Worried, AA, EE and O (Basis closed). Rigid parent joints, no skeletal deformation. engine/blender/preview.py demonstrates pose keys. No speech timing.

Cycles CPU, four threads. Portrait took 14.67 s at 720x540. Motion took about 3 s/frame. Inspected portrait.png and all 24 decoded frames in review.png under D:\ShortsStudio\renders\phase2. Corrected Mira's hairline and closed lids. Verified turns, nods, alternating blinks, mouth changes and arm lifts. movement.mp4 is silent H.264, 384x288, 12 fps, 2.000 seconds. Side-by-side framing for review only.

Five tests passed in 4.843 s including tests/test_plan.py registry checks. Final commands below. Omit --rebuild to preserve edited assets. The encoder uses -n to protect existing outputs.

```powershell
$env:SHORTS_DATA_DIR='D:\ShortsStudio'
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python -m studio validate projects/rain-letters/ep01/script.json
& D:\Tools\blender-4.5.18-windows-x64\blender.exe -b --factory-startup --offline-mode --python-exit-code 1 -t 4 --python engine/blender/preview.py -- --rebuild --motion | Select-String 'Error|Traceback|Saved|^Time: |File "' 
$bin='D:\Tools\ffmpeg-9.1-essentials_build\bin'
Set-Location D:\ShortsStudio\renders\phase2
& "$bin\ffmpeg.exe" -v error -n -framerate 12 -start_number 1 -i pose_%04d.png -frames:v 24 -an -c:v libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart movement.mp4
if($LASTEXITCODE){throw 'encode'}
& "$bin\ffprobe.exe" -v error -count_frames -show_entries stream=codec_name,width,height,avg_frame_rate,duration,nb_read_frames movement.mp4
& "$bin\ffmpeg.exe" -v error -n -i movement.mp4 -vf "scale=224:168,tile=4x6" -frames:v 1 review.png
```

Next gate is character review before Phase 3. No speech adapters or lip-sync timing started.

## 2026-12-30 | Phase 3 • Adult variants and rainy shelter

This phase follows the user's visual scope. No speech, lip sync, UI or audio. The existing episode JSON still selects the originals. Use mira_adult and tavi_adult as cast asset_id values to select the new editions. Keep the speaker IDs unchanged. The CLI remains planning-only.

- D:\ShortsStudio\assets\characters contains both new .blend files. The comparison shows Mira, Mira adult, Tavi adult and Tavi. Originals scaled only in the comparison. SHA-256 matched before and after for both original files. Their existing self-referential blink drivers trigger Blender warnings. Adult rigs drive separate child objects and pass blink evaluation without those warnings.
- D:\ShortsStudio\assets\environments\rain_stop.blend includes a bench, bus sign, warm lighting, wet ground, moving rain and four cameras. The visual rain has no associated sound file. D:\ShortsStudio\assets\props\folded_note.blend is the independent sealed paper prop.
- New Blender modules in engine/blender are adult.py (derivation), rain.py (set, note and camera construction), motion.py (reusable keyframes and note attachment) and phase3.py (assembly). All geometry and materials were made locally from original rigs or procedural shapes. No external artwork, audio or third-party asset license conditions identified.
- studio/registry.py maps local asset paths and exposes the motion helpers. These are rigid figurine controls. The letter is parented to the arm for this pose, without finger simulation or a handoff. The rehearsal uses adult framing at x = ±0.4 m. No general scene compiler was added.

### Verification

Six tests passed in 4.859 s including tests/test_plan.py. CLI sample validation passed with only voices and rain sound missing. tests/blender_phase3.py opened the four actors, set, note and rehearsal and checked mouth keys, poses, adult blinks, camera cuts, falling rain and prop movement. Reassembly with --verify passed. The final comparison took 22.55 seconds. The vertical test used Blender 4.5.18 Cycles CPU with four threads, five samples and two bounces.

### Commands from project root

The recorded --replace-adults option overwrites the derived rigs. Omit it when retaining edits. --scene replaces generated rehearsal and frame outputs. FFmpeg -n preserves existing video and review files. Run each Blender invocation separately.

```powershell
$env:SHORTS_DATA_DIR='D:\ShortsStudio'
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python -m studio validate projects/rain-letters/ep01/script.json
& D:\Tools\blender-4.5.18-windows-x64\blender.exe -b --factory-startup --offline-mode --python-exit-code 1 -t 4 --python engine/blender/phase3.py -- --actors --replace-adults | Select-String 'Error|Traceback|Saved|^Time: |File "' 
& D:\Tools\blender-4.5.18-windows-x64\blender.exe -b --factory-startup --offline-mode --python-exit-code 1 -t 4 --python engine/blender/phase3.py -- --scene | Select-String 'Error|Traceback|Saved|^Time: |File "' 
& D:\Tools\blender-4.5.18-windows-x64\blender.exe -b --factory-startup --offline-mode --python-exit-code 1 -t 4 --python engine/blender/phase3.py -- --scene --verify | Select-String 'PASS|Detected|Error|Traceback|Saved|^Time: |File "' 
& D:\Tools\blender-4.5.18-windows-x64\blender.exe -b --factory-startup --offline-mode --python-exit-code 1 -t 4 --python tests/blender_phase3.py | Select-String 'Read blend|Detected|PASS|Error|Traceback|Saved|^Time: |File "' 
$bin='D:\Tools\ffmpeg-9.1-essentials_build\bin'
Set-Location D:\ShortsStudio\renders\phase3
& "$bin\ffmpeg.exe" -v error -n -framerate 10 -start_number 1 -i shot_%04d.png -frames:v 30 -an -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart rain-stop.mp4
if($LASTEXITCODE){throw 'encode'}
& "$bin\ffprobe.exe" -v error -count_frames -show_entries stream=codec_name,width,height,avg_frame_rate,duration,nb_read_frames rain-stop.mp4
& "$bin\ffmpeg.exe" -v error -n -i rain-stop.mp4 -vf "scale=144:256,tile=6x5" -frames:v 1 review.png
```

Outputs in D:\ShortsStudio\renders\phase3 include comparison.png, rehearsal.blend, shot_0001.png through shot_0030.png, rain-stop.mp4 and review.png. FFprobe verified H.264 at 270x480, 10 fps, 30 decoded frames, 3.000 s. Inspected the final comparison, contact sheet and note reveal. The CPU draft took roughly 6 s/frame. Rain uses repeating geometry with a limited animation range. Hair and hands are stylized rigid shapes. Next gate is visual review of adult designs, acting and staging. No further phase started.

## 2026-12-30 | Phase 4 • Offline dialogue

Added studio/speech.py (serial CPU adapters), studio/voice.py (WAV and take manifests), voice availability in studio/registry.py, requirements-voice.txt, tests/test_voice.py, tests/test_plan.py and projects/rain-letters/ep01/script.hi.json. The Hindi fixture is a manual adaptation of the two original lines. No changes to English script, renderer, UI or animation.

### Audio review

D:\ShortsStudio\projects\rain-letters\ep01\audio

| Take | Mira l1.wav | Tavi l2.wav |
|---|---|---|
| en/take-tmpqd_ntk3t | Bella, 3.050 s | Jasper, 2.650 s |
| hi/take-tmp6mfspeej | hi+f3, 0.901 s | hi+m3, 1.330 s |

Listened to each file. English is natural-sounding on these short lines. Hindi is intelligible but robotic, for drafts only. Use authorized recordings for more natural Hindi delivery. Manifest seconds include pauses and are measured from PCM frames, not word or lip timings. Checked hashes, lengths and peaks, no full-scale samples. Both lines fit their respective 5-second shots. Each run creates a separate take. No fallback across languages. Only en and hi supported.

### Runtime and rights

- No credentials, network calls or paid API at generation. Windows x64, Python 3.11.2. English uses two CPU threads and one cached session. [KittenML Nano 0.8 INT8](https://huggingface.co/KittenML/kitten-tts-nano-0.8-int8/tree/84781d74e29ee25217551556398b42f80593a813) is [Apache-2.0](https://www.apache.org/licenses/LICENSE-2.0), commercial model use permitted. Pinned ONNX 24,369,971 bytes and voices.npz 3,278,902 bytes in D:\ShortsStudio\models\kitten-0.8-int8. Publisher SHA-256 values checked at load. Input mapping follows [KittenML reference](https://github.com/KittenML/KittenTTS/blob/main/kittenml/kittentts_legacy/onnx_model.py).
- [eSpeak NG](https://github.com/espeak-ng/espeak-ng) 1.52.0 GPLv3 engine for English phonemes and Hindi formant synthesis. [GPLv3 section 2](https://www.gnu.org/licenses/gpl-3.0.en.html#section2) permits commercial execution. Ordinary output from original dialogue is not automatically GPL-covered. Review obligations before redistributing software. [Loader](https://github.com/thewh1teagle/espeakng-loader) MIT, separate from the engine. PyPI Windows wheels espeakng-loader 0.2.4 (9.4 MB), ONNX Runtime 1.23.2 (MIT, 13.5 MB), NumPy 2.2.6 (BSD, 12.9 MB), transitive versions pinned separately.
- No independent speaker publicity releases verified. Imported audio remains restricted until owner clearance. Excluded Hindi Piper [Priyamvada](https://huggingface.co/rhasspy/piper-voices/blob/main/hi/hi_IN/priyamvada/medium/MODEL_CARD) and [Pratham](https://huggingface.co/rhasspy/piper-voices/blob/main/hi/hi_IN/pratham/medium/MODEL_CARD) because their dataset cards specify noncommercial terms.

### Commands and results

Tested from the project root. Ten tests passed in 23.792 s, no skips. pip check passed. Both packages validated. Only rain SFX remains missing. The full episode renderer is still outside this CLI.

```powershell
.\.venv\Scripts\python -m pip install --disable-pip-version-check --only-binary=:all: --index-url https://pypi.org/simple espeakng-loader==0.2.4 onnxruntime==1.23.2 numpy==2.2.6
$dir='D:\ShortsStudio\models\kitten-0.8-int8'
New-Item -ItemType Directory -Force $dir | Out-Null
foreach($file in 'kitten_tts_nano_v0_8.onnx','voices.npz'){
curl.exe -fsSL --retry 2 "https://huggingface.co/KittenML/kitten-tts-nano-0.8-int8/resolve/84781d74e29ee25217551556398b42f80593a813/$file" -o "$dir\$file"
Get-FileHash "$dir\$file" | Format-List Hash}

$env:SHORTS_DATA_DIR='D:\ShortsStudio'
.\.venv\Scripts\python -m studio.voice projects/rain-letters/ep01/script.json
.\.venv\Scripts\python -m studio.voice projects/rain-letters/ep01/script.hi.json
$env:SHORTS_DATA_DIR='D:\ShortsStudio'
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python -m studio validate projects/rain-letters/ep01/script.json
.\.venv\Scripts\python -m studio validate projects/rain-letters/ep01/script.hi.json
.\.venv\Scripts\python -m pip check
.\.venv\Scripts\python -c "import wave,hashlib,json,array,pathlib; root=pathlib.Path('D:/ShortsStudio/projects/rain-letters/ep01/audio')
for m in root.glob('*/take-*/manifest.json'):
 for row in json.loads(m.read_text(encoding='utf8')):
  p=m.parent/row['file']; w=wave.open(str(p)); a=array.array('h',w.readframes(w.getnframes())); assert hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'] and len(a)/w.getframerate()==row['seconds']; print(row['voice'],row['seconds'],min(a),max(a),sum(abs(x)>=32767 for x in a))"
```

For fresh setup use requirements.txt plus requirements-voice.txt. The model download is a separate one-time step. For an existing setup run just the studio.voice commands. Repeat --voice ACTOR=VOICE to override the script within the same language. Example flags for an English take are `--voice mira=en_mira --voice tavi=en_tavi --speed 0.95`. TTS accepts 0.65–1.5 speed and short plain text up to 250 characters. For authorized WAV replacement use `--wav "l1=D:\Recordings\Mira.wav"`. 16-bit PCM, mono or stereo, 8–96 kHz, at most 120 s, preserved at original speed. Over-budget takes are rejected without truncation.

Next gate is user review of delivery and Hindi recording choice. No lip sync or video work started.

## 2026-12-30 | Phase 5 • Offline lip sync

Added studio/lipsync.py for Phase 4 manifests, studio/visemes.py for cue sampling, engine/blender/dialogue.py for the two-person Blender test and tests/test_lipsync.py. All six original .blend SHA-256 values matched after rendering. No new speech models or services.

[Official portable Rhubarb Lip Sync 1.14.0](https://github.com/DanielSWolf/rhubarb-lip-sync/releases/tag/v1.14.0) installed under D:\Tools. Windows ZIP 87,374,842 bytes. Publisher release metadata provided no digest. Local SHA-256 62FA416A8D5E382A3828EE4BEF358CE520D0B4CABDEAEA75A7AC266D098D1FE3. [MIT and bundled notices](https://github.com/DanielSWolf/rhubarb-lip-sync/blob/v1.14.0/LICENSE.md) permit commercial use. Audio source terms still apply. RHUBARB_EXE and FFMPEG_EXE override local Windows paths.

- D:\ShortsStudio\renders\phase5\en-tmpclfo9uk7 contains timeline.json, dialogue.wav, dialogue.blend, frame sequence and dialogue.mp4. PocketSphinx with the script detected 26 cues. Mira starts at 0 s and Tavi at 3.210 s. Both source PCM streams preserved, 160 ms between lines, 140 ms final padding. Blender evaluated both mouth tracks across 72 frames. Mira had 20 frames of articulation, Tavi 19. No listener speech keys active.
- hi-tmprn17wx2k in the same parent contains the Hindi timeline and normalized WAV. Phonetic mode yielded 25 approximate cues. Verified both rigs across 29 frames without a Hindi video. No language-specific Hindi recognition claimed.
- The existing AA, EE and O keys approximate the nine Rhubarb states. A and X close the mouth. G and H lack dedicated teeth and tongue geometry. The 80 ms blend window and 12 fps sampling soften short sounds. Head movement, brows and blinking are separate acting controls. This camera test expects Mira then Tavi. The cue compiler uses dialogue order, not the full 24-second episode timeline.

### Timing adjustments

Use --edits edits.json on the studio.lipsync command. Example `{"l1":{"offset_ms":-40},"l2":{"offset_ms":25}}` advances Mira 40 ms and delays Tavi 25 ms without changing audio. For finer edits copy the full raw cue array for one line from timeline.json into `{"l1":{"cues":[...]}}` and change start/end in seconds relative to that WAV. Use ordered, nonoverlapping cues. Shifts are clamped to the line. A fresh output folder is printed each run. Substitute it in the Blender and FFmpeg commands below. Use --verify on Blender to test keys without rendering.

### Verification commands

13 tests passed in 31.652 seconds. The first fixture encoded escaped characters instead of two-byte samples and was corrected. Rhubarb quiet mode required an explicit JSON file. The working commands follow, each run from the repo root in a separate PowerShell invocation.

```powershell
$env:SHORTS_DATA_DIR='D:\ShortsStudio'
.\.venv\Scripts\python -m studio.lipsync D:\ShortsStudio\projects\rain-letters\ep01\audio\en\take-tmpqd_ntk3t --seconds 6
.\.venv\Scripts\python -m studio.lipsync D:\ShortsStudio\projects\rain-letters\ep01\audio\hi\take-tmp6mfspeej
$env:SHORTS_DATA_DIR='D:\ShortsStudio'
.\.venv\Scripts\python -m unittest discover -s tests -v
& D:\Tools\blender-4.5.18-windows-x64\blender.exe -b --factory-startup --offline-mode --python-exit-code 1 -t 4 --python engine/blender/dialogue.py -- D:\ShortsStudio\renders\phase5\hi-tmprn17wx2k --verify | Select-String 'PASS|Error|Traceback|Saved|^Time: |File "' 
& D:\Tools\blender-4.5.18-windows-x64\blender.exe -b --factory-startup --offline-mode --python-exit-code 1 -t 4 --python engine/blender/dialogue.py -- D:\ShortsStudio\renders\phase5\en-tmpclfo9uk7 | Select-String 'PASS|Error|Traceback|Saved|^Time: |File "' 
$bin='D:\Tools\ffmpeg-9.1-essentials_build\bin'
Set-Location D:\ShortsStudio\renders\phase5\en-tmpclfo9uk7
& "$bin\ffmpeg.exe" -v error -n -framerate 12 -start_number 1 -i frame_%04d.png -i dialogue.wav -map 0:v -map 1:a -c:v libx264 -crf 16 -pix_fmt yuv420p -c:a aac -b:a 96k -movflags +faststart dialogue.mp4
if($LASTEXITCODE){throw 'mux failed'}
& "$bin\ffprobe.exe" -v error -count_frames -show_entries stream=codec_name,width,height,avg_frame_rate,duration,nb_read_frames,start_time,sample_rate dialogue.mp4
& "$bin\ffmpeg.exe" -v error -n -i dialogue.mp4 -vf "crop=144:160:36:80,scale=108:120,tile=9x8" -frames:v 1 mouths.png
```

Verified the single English MP4 with ffprobe. H.264 216×384, 12 fps, 72 decoded frames and AAC 24 kHz, both from 0.000 to 6.000 seconds. Listened to the decoded audio and inspected the 72 frame crops in mouths.png. Mira and Tavi alternate, with closed mouths during the pause. Rhubarb also cues some breath sounds. Review those before final production. The .blend contains animation only. The MP4 includes audio. Next gate is user review of timing and expressions.

## 2026-12-30 | Phase 6 • The Folded Promise

Episode 1 English review cut in D:\ShortsStudio\projects\rain-letters\ep01\phase6. Open The-Folded-Promise.mp4 for the finished episode. episode.blend contains 21 seconds of animation. Titles, captions, final three-second hold and the mix are added in FFmpeg. edit.json records the selected cast, timing and cue sources. The original package remains unchanged.

### Production

- Generated a fresh Kitten Nano 0.8 INT8 English take (en/take-tmp61c9m2ee) through studio.voice and processed the two lines with local Rhubarb 1.14.0 (en-tmpcpc3qcwe). See Phase 4 and 5 for terms. studio/episode.py conforms only this script layout. Actor IDs still match the original cast. Only the asset choices and requested CTA change in the production copy.
- engine/blender/episode.py animates the adult rigs with the original rain_stop set, motion and viseme helpers. Wide 0–5 s, Mira 5–10 s, Tavi 10–15 s, both 15–19.1 s, close insert 19.1–21 s, cliffhanger 21–24 s. Cue assertions passed at all 210 animated frames. Cycles CPU, 4 threads, 3 samples. The resume loop skips completed PNGs. Use a new output folder if changing the edit.
- Dialogue WAVs start at 5.55 and 10.82 s, including breath and leading silence. Captions cover 5.93–8.10 and 11.18–13.26 s, based on the cue ranges. studio/episode_mix.py synthesizes original rain, roof taps, passing road noise and a paper rustle locally with a fixed noise seed. No music, downloaded recordings or external audio services. This mix is episode-specific. The separate generic rain SFX registry entry is still missing.
- studio/finish_episode.py uses installed Windows Georgia Bold and Segoe UI Bold for rasterized text. No font files redistributed. FFmpeg 9.1 H.264 and stereo AAC. One silent blink or a short consonant may fall between 10 fps samples. This is a low-resolution review copy.

### Commands run from the project root

```powershell
$env:SHORTS_DATA_DIR='D:\ShortsStudio'
$py='.\.venv\Scripts\python'
$out='D:\ShortsStudio\projects\rain-letters\ep01\phase6'
$bin='D:\Tools\ffmpeg-9.1-essentials_build\bin'
$take= & $py -m studio.voice projects/rain-letters/ep01/script.json
$take
if($LASTEXITCODE){throw 'voice failed'}
& $py -m studio.lipsync $take[-1]
& $py -m studio.episode D:\ShortsStudio\renders\phase5\en-tmpcpc3qcwe $out
& D:\Tools\blender-4.5.18-windows-x64\blender.exe -b --factory-startup --offline-mode --python-exit-code 1 -t 4 --python engine/blender/episode.py -- $out | Select-String 'PASS|DONE|Error|Traceback|File "'
& $py -m studio.episode_mix $out
& $py -m studio.finish_episode $out --check
$env:SHORTS_DATA_DIR='D:\ShortsStudio'
.\.venv\Scripts\python -m unittest discover -s tests -v
& $py -m studio.finish_episode $out
& $py tests/check_episode_media.py $out $bin
Set-Location $out
& "$bin\ffmpeg.exe" -v error -y -i The-Folded-Promise.mp4 -vf "scale=72:128,tile=10x8" -frames:v 3 review%d.png
& "$bin\ffmpeg.exe" -v error -y -i The-Folded-Promise.mp4 -vf "select='eq(n,67)+eq(n,123)+eq(n,185)+eq(n,204)+eq(n,221)',tile=5x1" -frames:v 1 highlights.png
Get-ChildItem D:\ShortsStudio\assets\*\*.blend | Get-FileHash | Format-List Hash
```

The generated take and sync directories vary per run. Replace the sync argument with the printed folder on a new run. tests/test_episode.py adds cut and changed-audio regression checks. 15 tests passed in 45.538 seconds.

tests/check_episode_media.py verified 240 frames, 270×480 at 10 fps, and exactly 24.000 seconds on both streams starting at zero. The final MP4 is 2,145,021 bytes. Matching decoded AAC against each source recording yielded zero measured offset at the intended start positions (correlations 0.9930 Mira and 0.9946 Tavi). This measures audio placement, not phoneme accuracy. I listened to the full decoded track and inspected all 240 decoded thumbnails and five full-size selected frames. Captions were legible, the note remained attached during the lift, and the close-up led into the requested cliffhanger. No changes to source asset hashes. Stopped for episode review.
