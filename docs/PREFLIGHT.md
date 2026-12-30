# Workstation preflight | 2026-12-30

## CPU preflight passed | 2026-12-30

Portable builds verified against publisher SHA-256 lists. User PATH includes D:\Tools\blender-4.5.18-windows-x64 and D:\Tools\ffmpeg-9.1-essentials_build\bin (FFmpeg and ffprobe 9.1). Reused existing Gyan 7z. Downloaded [Blender ZIP](https://download.blender.org/release/Blender4.5/blender-4.5.18-windows-x64.zip). Studio resolved SHORTS_DATA_DIR to D:\ShortsStudio.

One factory cube frame, CPU Cycles, 270x480, two samples. Visually checked. Sampling finished at 0.23 s, render call including save 1.384 s, total Blender process 19.316 s. FFprobe decoded 12 H.264 frames in 1.000 s of repeated still video. All commands exited 0. No production throughput inferred.

```powershell
Set-Location D:\ShortsStudio\renders\preflight
$expr="import bpy,time; s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.device='CPU'; s.cycles.samples=2; s.cycles.use_denoising=False; s.render.resolution_x=270; s.render.resolution_y=480; s.render.resolution_percentage=100; s.camera.data.lens=30; s.render.image_settings.file_format='PNG'; s.render.filepath='D:/ShortsStudio/renders/preflight/cube.png'; t=time.perf_counter(); bpy.ops.render.render(write_still=True); print('Render_seconds',time.perf_counter()-t)"
$timer=[Diagnostics.Stopwatch]::StartNew()
blender -b --factory-startup --offline-mode --python-exit-code 1 --python-expr $expr
$timer.Stop()
$timer.Elapsed.TotalSeconds
if($LASTEXITCODE){throw 'render'}
ffmpeg -v error -n -loop 1 -framerate 12 -i cube.png -t 1 -c:v libx264 -pix_fmt yuv420p cube.mp4
if($LASTEXITCODE){throw 'encode'}
ffprobe -v error -count_frames -show_entries stream=codec_name,width,height,duration,nb_read_frames cube.mp4
```

**Initial check before setup (superseded).** Windows 11 Pro, Core i5-8265U (4 cores, 8 threads), 8 GiB RAM installed, 0.85 GiB free at sampling. Intel UHD 620, driver 31.0.101.2137. DxDiag reported 128 MB dedicated and 3,985 MB shared. Shared memory competes with RAM. Free space in GiB was C 4.09, D 107.51, E 2.63. Prefer D for working files.

- Windows CIM, DxDiag, Get-Command and local file checks found no usable Blender or ffprobe. No background render, elapsed time or media file. Portable locations were not exhaustively verified.
- FFmpeg 6.1.1 Essentials was found only under another project's node_modules, outside PATH. One second of synthetic color and silence encoded successfully to a null sink. No MP4 or playback verified. Four Python tests passed in 8.590 s. No paid API or subscription required.
- Free candidates, not installed: [Blender 4.5.18 LTS Windows x64 ZIP](https://mirror.blender.org/release/Blender4.5/) (~380 MiB, GPL) and [Gyan FFmpeg 9.1 Essentials ZIP](https://www.gyan.dev/ffmpeg/builds/) (113 MB, GPLv3, includes ffprobe, [listed by FFmpeg](https://ffmpeg.org/download.html)).
- Dedicated memory is below [Blender's listed 2 GB](https://www.blender.org/download/requirements/). Close heavy apps. Test one 270x480 Cycles CPU frame at 2 samples first. Try 540x960 at 12 fps and 4-8 samples for drafts. Benchmark 1080x1920 at 24 fps and 16-32 samples before final production. One shot at a time, no volumetrics. These settings are unverified.

## Test commands (PowerShell)

```powershell
$ff = 'C:\Projects\Portfolio\review\node_modules\ffmpeg-static\ffmpeg.exe'
& $ff -version | Select-Object -First 1
& $ff -v error -f lavfi -i color=c=blue:s=270x480:r=12:d=1 -f lavfi -i anullsrc=r=48000:cl=stereo -t 1 -c:v libx264 -pix_fmt yuv420p -c:a aac -f null NUL
"Encode exit $LASTEXITCODE"
.\.venv\Scripts\python -m unittest discover -s tests -v
```

