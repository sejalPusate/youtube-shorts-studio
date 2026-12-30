# YouTube Shorts Studio — Local-First Implementation Plan

**Owner:** Sejal Pusate  
**Goal:** Produce original, episodic, English or Hindi animated Shorts (about one minute each) using reusable stylized 3D figurines, expressive dialogue, cinematic environments and satisfying story resolutions, with no required additional paid subscriptions or external API calls.

## 1. What you are building

A private production tool that runs on your own Windows computer. It is not initially a public SaaS product. It should let you create a story project, turn an approved screenplay into scenes, select recurring characters and environments, generate dialogue audio, animate and lip-sync characters, preview shots, and export a finished vertical MP4.

The visual direction is an original miniature world: soft, rounded toy-like humanoid figures, readable faces, subtly textured materials, warm or moody lighting, shallow depth of field and expressive but achievable movements. The references are aesthetic direction, not assets or scripts to replicate.

**You do not need to deploy it.** The local frontend accesses a local backend on your own computer; Blender and FFmpeg run locally. You can keep the code in a private Git repository and back up story projects and asset libraries separately. You only need deployment if you later want to access it remotely, share it with other creators or commercialize it as a hosted product.

## 2. What “give it a script and create a video” means

There are three input modes; build them in this order.

| Mode | Input | What happens | Extra API costs |
|---|---|---|---|
| A: Guided production (MVP) | Approved structured script (JSON) or manual scene entries | Deterministic scene assembly, voice generation, lip-sync, camera cuts, captions and render | None |
| B: Script/pointers with ChatGPT assistance | Story idea, bullet points or text script | ChatGPT in the existing subscription produces a validated scene package; you paste/import it into the studio; the studio renders it | None within existing plan limits |
| C: Optional local AI planner | Unstructured text or a few story pointers | A locally running language model drafts story beats, dialogue and machine-readable scene directions; you approve the plan then render | No paid API, but model downloads and adequate RAM/GPU may be needed |

ChatGPT Plus/Codex does **not** automatically become an API inside your own application. Do not automate the ChatGPT website or put your account credentials into the studio. Start with Mode B as the practical everyday workflow. Mode C is an enhancement, not a prerequisite for making videos.

**Realistic automation boundary:** when a story requests an action, character, location, outfit or prop not in the available library, the studio must flag it and offer supported alternatives. Do not silently invent executable animations. A render engine cannot guarantee natural performance for unlimited arbitrary prose. The visual and emotional quality must be reviewed before publishing.

## 3. Recommended architecture

- Frontend: Next.js + TypeScript, local-only interface suitable for your existing skills.
- Backend: Python + FastAPI, using Pydantic models for validated scene packages.
- Database: SQLite for metadata, projects, story continuity and job state; media remain on disk.
- Animation: Blender (Python scripts run in Blender's bundled Python; avoid assuming the main app's Python imports `bpy`). Scene, rig, materials, cameras, lighting and animation created from an asset library.
- Speech: local offline TTS provider adapter. Select and test separately licensed English and Hindi voice models; allow imported original WAV recordings. Do not assume all models are usable commercially or that their quality is equivalent.
- Lip-sync: Rhubarb Lip Sync or a validated equivalent; map timed mouth shapes/visemes to the actual character rig and use a phonetic workflow for Hindi if supported. Fallback to amplitude-based mouth motion with clearly labelled reduced accuracy. Keep adjustable timings and manual overrides.
- Audio/video: FFmpeg and ffprobe for composition, captions, audio mixing, trimming, output checks and final H.264/AAC MP4.
- Jobs: a simple durable local worker with a SQLite-backed queue and one render at a time initially. No Redis or cloud queue required. Record progress, cancel, retries and logs.
- Optional local model: add only after measuring the user's machine and proving the deterministic pipeline. A local model runtime is not the same as Codex and must run on your hardware.
- Runtime: local, loopback (`127.0.0.1`), accessible from a normal browser. No authentication, payment, cloud storage or public deployment required for a single trusted local user. Never bind to all network interfaces by default.

```text
Story pointers / screenplay
         |
   ChatGPT manual scene plan OR local planner (optional)
         |
   JSON schema + capability validation + human approval
         |
   Audio synthesis/import -> actual dialogue timings -> visemes
         |
   Asset registry + shot compiler -> Blender shot files
         |
   Draft preview -> corrections -> high-quality shot renders
         |
   FFmpeg assembly + subtitles + audio + end card
         |
   QC report -> 1080x1920 MP4 -> manual upload to YouTube
```

### Cost model and boundaries

| Component | Intended additional software charge | Constraint |
|---|---:|---|
| ChatGPT/Codex during development and planning | ₹0 within existing Plus allowance | Shared limits; no subscription API access |
| Blender, FFmpeg, SQLite, web framework | ₹0 | Hardware, disk, electricity, installation |
| Local speech/animation models | ₹0 for appropriately licensed, freely downloadable selections | Verify exact model licenses, language, quality, resource use and availability |
| Original visual assets | ₹0 if made in Blender or generated within allowance | Asset creation time and quality reviews |
| Original music or licensed audio | ₹0 if appropriately sourced within allowance or supplied/created by you | Check rights; avoid copying film music or creator assets |
| Hosting | ₹0 | Runs locally; your computer must be on |

No promised unlimited generation, instant processing, professional feature-film animation or guaranteed monetization. Initial tool/model downloads may require internet; the core pipeline should not make remote requests at runtime.

## 4. First milestone: do not start with a giant dashboard

Build one **20–30 second proof of concept** end-to-end before a full UI. This is a technical acceptance test, not the final channel's first episode.

Scene: a girl and a boy meet at a small rainy bus stop. Original miniature-style figurines, one warm shelter lamp, puddles, rain, expressive eyes and 3–4 camera shots. The girl says, “You came back.” The boy says, “I promised I would.” She smiles, pauses, and he produces a small folded paper note. Fade out on a reveal. Use original names/assets and an appropriately licensed local speech model or imported audio. Optional original ambience or silence.

The proof must include genuinely animated 3D geometry (not a slideshow): blinking, talking with timed mouth motion, at least one body/head gesture per character, an object interaction or clearly supported gesture, atmospheric movement, camera cuts and readable subtitles. Produce a 9:16 draft and inspect actual frames. Only after quality is acceptable should you invest in the complete studio.

## 5. Feature and delivery roadmap

Estimates are effort ranges, not guarantees (assuming you work part-time and have no assets yet). Advance through quality gates, not a fixed calendar. An ambitious first release could take several weeks, especially if 3D rigging is new.

| Phase | Deliverable | Acceptance gate |
|---|---|---|
| 0 — Preflight | Workstation capability report, tool versions, installation checklist, sample local render | Blender and FFmpeg execute; available speech model reviewed; record RAM/GPU/storage and draft render time |
| 1 — Render foundation | Python CLI, project folders, schema, asset and action registries, minimal scene runner | Valid scene package creates a short vertical MP4; bad packages return helpful errors |
| 2 — Character system | Two original rigged figurines and expression/viseme shapes, reusable motions | Characters remain visually consistent across angles and can blink, turn, gesture and visibly articulate dialogue |
| 3 — Speech and timing | Audio import, offline voice adapter, language settings, viseme timeline, captions | Test both Hindi and English (or explicitly disable unsupported provider until configured); audio and subtitles align; character moves only during its own lines |
| 4 — First cinematic demo | Rainy scene, camera cuts, lighting, atmosphere, final MP4 | 20–30 seconds reviewed by Sejal; inspect timing, visual style, expressions, lip-sync, and audio quality before adding features |
| 5 — Local backend | SQLite, projects, local worker, durable jobs, preview/edit/render endpoints | Jobs persist across restart, progress/cancellation/retry work; partial outputs never marked complete |
| 6 — Studio interface | Series dashboard, script editor/import, shot list, asset assignment, preview, export | Complete first demo from the UI without a terminal after prerequisites are configured |
| 7 — Episodic production | Series bible, recurring cast, episode order, continuity checks, English/Hindi versions | Produce three connected 45–60 second episodes with physically consistent assets and a satisfying ending; each export is independent |
| 8 — Optional local planner | Hardware-gated local text-to-scene draft generation | Natural-language prompt to validated editable plan; unsupported actions are flagged; no hidden remote API calls |
| 9 — Hardening and release | Tests, backup/restore, Windows launch scripts, README, licensing ledger | Reproducible on your PC; demo and full episode open correctly; manual upload only |

## 6. Local project layout

```text
yt-shorts-studio/
  apps/web/                    Next.js editor and job progress
  apps/api/                    FastAPI API, schemas, worker, SQLite migrations
  engine/
    blender/                   rig, scene construction, animation, shot render scripts
    audio/                     TTS adapters, import, dialogue timing, lip-sync
    video/                     FFmpeg assembly, subtitles, QC
    planner/                   deterministic importer; optional local AI adapter
  assets/
    characters/                original .blend rigs, expression sets, metadata
    environments/              reusable sets, props and lighting presets
    animations/                motion clips and action constraints
    audio/                     only original/authorized music and SFX
    licenses/                  license receipts, model identifiers, allowed uses
  projects/<series-id>/<episode-id>/
    script.json                approved story/scene package
    edit.json                  editorial overrides and review status
    audio/                     generated or imported dialogue
    previews/                  low-res shot outputs
    renders/                   shot image sequences and draft video
    exports/                   final MP4, captions, QC report
  tests/                       schema, compiler, media and workflow tests
  scripts/                     setup/start/check/package scripts (.ps1)
  docs/                         architecture, workflow, known limitations
```

Media and SQLite data should be git-ignored, with small intentionally shareable sample fixtures tracked. Store real project data under a configurable local data directory. Save the local app's backups independently of Git. Pin versions only after checking compatibility.

## 7. Canonical scene package (illustrative)

Keep the schema machine-readable and versioned. Character/scene/action names below are *example IDs*; register these assets before accepting a render. Duration here illustrates a short draft, not the entire episode. Use one shot timeline with unique IDs; final spoken timings are computed from generated/imported audio, then checked against target durations.

```json
{
  "schema_version": "1.0",
  "series_id": "the-return-ticket",
  "episode": {"number": 1, "title": "The Return Ticket", "language": "en", "target_seconds": 24},
  "cast": [{"id":"maya","asset_id":"maya_v1","voice_id":"en_maya"},{"id":"arjun","asset_id":"arjun_v1","voice_id":"en_arjun"}],
  "shots": [
    {"id":"s01","environment_id":"bus_stop_rain_v1","target_seconds":5,"camera_id":"wide_establish","actors":[{"character_id":"maya","action_id":"idle_wait","expression":"worried"},{"character_id":"arjun","action_id":"idle_stand","expression":"neutral"}],"dialogue":[]},
    {"id":"s02","environment_id":"bus_stop_rain_v1","target_seconds":6,"camera_id":"maya_close","actors":[{"character_id":"maya","action_id":"look_up","expression":"surprised"}],"dialogue":[{"speaker":"maya","text":"You came back."}]},
    {"id":"s03","environment_id":"bus_stop_rain_v1","target_seconds":7,"camera_id":"arjun_close","actors":[{"character_id":"arjun","action_id":"nod","expression":"gentle_smile"}],"dialogue":[{"speaker":"arjun","text":"I promised I would."}]},
    {"id":"s04","environment_id":"bus_stop_rain_v1","target_seconds":6,"camera_id":"two_shot","actors":[{"character_id":"maya","action_id":"idle_stand","expression":"smile"},{"character_id":"arjun","action_id":"present_note","expression":"smile"}],"dialogue":[]}
  ],
  "ending": {"type":"cliffhanger","line":"What was written on the note?","cta":"Subscribe for Part 2"}
}
```

An actual schema must explicitly define camera anchors, blocking positions, world units, permitted expressions, dialogue line IDs, duration rules, language, end card placement, subtitle settings, and optional SFX. Any ending text display must fit the episode budget. Do not make arbitrary prose executable. Return validation errors with field paths and allowed IDs.

## 8. Reusable assets and capabilities

MVP character library: two original adult figures, one body proportion system, consistent materials, rig hierarchy, pose controls, eye states, shape keys for a neutral mouth and speech shapes, and optional accessory slots. Add more characters only after the first two work well.

MVP actions: idle, listen, blink, nod, look_left/right/up, gentle smile, worried, surprised, sad, wave, sit, stand, simple walk cycle and one controlled prop gesture. Complex hand interactions, hugs and physical contact are later milestones and should have dedicated tested clips and collision/blocking constraints.

MVP scenes: rain bus stop and one room with configurable palette. Next add a café, street, bedroom and office. Each set defines standard camera anchors, actor positions, lighting presets and supported props. Reuse the environments rather than generating an unrigged image for each shot.

For all materials, models, textures, voices, fonts, music, SFX and sound libraries, maintain provenance and commercial-use status. Mark unclear content as restricted until reviewed. No creator footage, recognizable proprietary character assets, copyrighted film soundtrack reconstruction or unlicensed repurposed music.

## 9. Studio screens and actual workflow

1. **Projects:** Create series, set title/genre/tone, language, episode count and cast. Dashboard shows real episode status.
2. **Story / Script:** Paste screenplay or import JSON; editable structured scenes and dialogue; validate. Show unsupported actions and missing assets.
3. **Cast / Sets:** Select available original figurines, voice provider, expression and environment. View previews and asset license state.
4. **Shot Editor:** Reorder shots; choose camera, gesture, expression, timing, actor placement and captions. Audio preview and lip-sync timing override.
5. **Render:** Select draft or final quality, estimate from measured benchmarks, see progress and logs; cancel and retry failed stages. Preview actual media.
6. **Export:** Export MP4 and optional SRT/VTT, QC report and title/description draft. Save to disk and provide a clear path. Publish manually to YouTube.

No decorative dashboard metrics, fake “AI generating” operations, payment screens, login, analytics dashboards or public hosting in MVP.

## 10. Rendering targets and quality assurance

- Draft: 540×960, 12–15 fps initially, one short shot while iterating; test expressive motion at intended final fps too.
- Final: 1080×1920, 24 or 30 fps, H.264 video and AAC audio in MP4, sensible audio peaks and consistent levels, 45–60 second target for the episode. Render shots as frame sequences so failures can resume and reassembly can be repeated without re-rendering everything.
- Subtitle placement: avoid bottom and right-side platform overlays; check actual phone-size preview. Hindi text should shape correctly and use a suitable licensed Devanagari font; do not break characters or assume a Latin font supports Hindi. Offer Roman Hindi if preferred, but do not silently change language.
- Audio: derive timing from actual synthesized/imported audio. Viseme keyframes must not be random. Add pause/reaction beats. If dialogue exceeds the scene target, flag it or extend/re-time after approval; don't truncate speech.
- Inspect sample frames and the finished video with audio. Check character identity, visible mouth shapes, eye positions, lighting, clipping, camera aim, prop attachment and continuity; automated metadata validation is necessary but not sufficient.
- Validate with ffprobe: dimensions, streams, duration, framerate, codec and non-empty output. Use tests for invalid schema, missing assets, unavailable voice, word wrapping, failed renders, cancellation, resume, supported language, voice assignment and no accidental remote requests.
- Export episode manifest for reproducibility: schema version, asset versions, renderer/tool versions, voice settings and approved script; no secrets.

## 11. Story and publishing process

Write a complete original 3–5 episode arc before splitting it. Part 1 earns attention, Part 2 complicates stakes, Part 3+ reveals or resolves; use cliffhangers honestly, with an actual rewarding finale. Use a short hook, natural dialogue, visual beats and a brief next-part CTA. Do not add empty filler just to hit 60 seconds. Aim for an episode that has a meaningful beat even when watched out of order.

For Hindi and English versions, keep the same story and visual design but localize idioms and timing. Reuse the animation only when the timing still fits; regenerate speech/visemes, adjust shot lengths and captions separately. Changing a voice track alone does not guarantee lip-sync. Consider one primary language first, then test localized content based on audience response.

Review original rights, required YouTube disclosure where applicable, subtitles, audio and the ending before manually publishing. The goal is a quality storytelling channel, not a repetitive mass-production system. Monetization remains subject to YouTube's eligibility and review policies.

## 12. Definition of done for the complete MVP

- [ ] Local setup documented, no mandatory paid services, no external calls required during core rendering.
- [ ] Two original reusable 3D figures, working face rig, actual movement, one attractive cinematic set and camera presets.
- [ ] Original English demo with approved audio and visibly timed lip-sync; Hindi audio/captions and timing verified, or the limitation documented until configured.
- [ ] A structured JSON episode accepted and rendered by CLI, then UI.
- [ ] Preview, edit, validation errors, durable render queue, cancel/retry and output path work.
- [ ] One reviewed 20–30s proof and one reviewed 45–60s full episode; expand to 3 connected episodes after this gate.
- [ ] An exported MP4 that opens, is truly 9:16, contains usable audio, readable captions, original/licensed assets and a checked QC report.
- [ ] Project backups, license records, setup guide, tests, known limitations and a repeatable daily workflow.

**Next action:** use the companion prompt pack, one prompt at a time. Start at workstation preflight; do not ask Codex to build the entire product in one message.
