"""Local FFmpeg shot encoder and independently verifiable MP4 exports."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import textwrap

from .library import digest, write_json
from .lipsync import FFMPEG

ROOT = Path(__file__).resolve().parents[1]
PROBE = str(Path(FFMPEG).with_name('ffprobe.exe'))
PYTHON = os.environ.get('LAYERS_PYTHON',str(Path(sys.base_prefix)/'python.exe'))
FF = [FFMPEG,'-loglevel','error','-nostdin','-y']
PRESETS = {'draft':(1,10),'final':(4,24)}


def preflight():
    for exe in (FFMPEG,PROBE,PYTHON):
        if not shutil.which(exe):
            raise ValueError(f'Missing local executable: {exe}')
    subprocess.run([PYTHON,'-c','import cv2,numpy'],check=True)


def check(path, scale, fps, frames, audio=True):
    info = json.loads(subprocess.check_output([PROBE,'-v','error','-show_streams',
                                               '-of','json',str(path)]))
    streams = info['streams']
    video = streams[0]
    if (video['width']!=270*scale or video['height']!=480*scale or
        int(video['nb_frames'])!=frames or video['avg_frame_rate']!=f'{fps}/1' or
        video['codec_name']!='h264' or abs(float(video['duration'])-frames/fps)>.002):
        raise ValueError(f'Unexpected video stream: {path}')
    if audio and (len(streams)!=2 or streams[1]['codec_name']!='aac'
                  or abs(float(streams[1]['duration'])-frames/fps)>.05):
        raise ValueError(f'Unexpected audio stream: {path}')


def clock(seconds):
    n = round(seconds*100)
    return f'{n//360000}:{n//6000%60:02}:{n//100%60:02}.{n%100:02}'


def captions(lang, lines, card=None):
    font = 'Nirmala UI' if lang=='hi' else 'Segoe UI'
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 270
PlayResY: 480
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,{font},21,&H00FFFFFF,&H00FFFFFF,&H0020130B,&H7020130B,-1,0,0,0,100,100,0,0,1,1.65,1,2,18,18,72,1
Style: Card,{font},24,&H00EAFAFF,&H00FFFFFF,&H0020130B,&H5020130B,-1,0,0,0,100,100,0,0,1,1,0,5,18,18,25,1
Style: CTA,{font},19,&H008ECFFF,&H00FFFFFF,&H0020130B,&H5020130B,-1,0,0,0,100,100,0,0,1,1,0,5,18,18,25,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = []
    def add(start,end,style,value):
        events.append(f'Dialogue: 0,{clock(start)},{clock(end)},{style},,0,0,0,,{value}\n')
    if card:
        add(0,card.seconds,'Card',r'{\pos(135,191)}'+card.line)
        if card.cta:
            add(.25,card.seconds,'CTA',r'{\pos(135,325)}'+card.cta)
    for line in lines:
        cues = [c for c in line['cues'] if c['value']!='X']
        if not cues:
            raise ValueError(f"{line['line']}: correction removed all speech")
        start = line['start']+max(0,cues[0]['start']-.12)
        end = line['start']+min(line['duration'],cues[-1]['end']+.2)
        chunks = textwrap.wrap(line['text'],width=35,break_long_words=False,break_on_hyphens=False)
        if any(len(c)>42 for c in chunks):
            raise ValueError(f"{line['line']}: shorten long caption word")
        total = sum(map(len,chunks))
        cursor = start
        for part in chunks:
            stop = cursor+(end-start)*len(part)/total
            add(cursor,stop,'Caption',part)
            cursor = stop
    return header+''.join(events)


def video(cache,job,subtitle,card=False):
    scale,fps,count = job['scale'],job['fps'],job['frames']
    width,height = 270*scale,480*scale
    key = digest([job,subtitle])
    target = cache/(key+'.mp4')
    if target.exists():
        try:
            check(target,scale,fps,count,False)
            print('  resumed cached shot',key[:10],flush=True)
            return target
        except (ValueError,KeyError,IndexError,subprocess.CalledProcessError):
            pass
    with TemporaryDirectory(dir=cache) as folder:
        work = Path(folder)
        write_json(work/'job.json',job)
        (work/'text.ass').write_text(subtitle,encoding='utf8')
        temp = work/'video.mp4'
        size = f'{width}x{height}'
        encoder = ['-vf','ass=text.ass:shaping=complex,format=yuv420p','-an','-c:v','libx264',
                   '-preset','veryfast','-crf','16','-threads','2','-bf','0','-video_track_timescale',
                   '24000',str(temp)]
        if card:
            subprocess.run(FF+['-f','lavfi','-i',f'color=0x102235:s={size}:r={fps}',
                               '-frames:v',str(count)]+encoder,cwd=work,check=True)
        else:
            with subprocess.Popen([PYTHON,'-m','engine.layers.worker',str(work/'job.json')],
                                  cwd=ROOT,stdout=subprocess.PIPE) as worker:
                try:
                    subprocess.run(FF+['-f','rawvideo','-pix_fmt','bgr24','-s',size,
                                       '-r',str(fps),'-i','pipe:0']+encoder,cwd=work,
                                   stdin=worker.stdout,check=True)
                finally:
                    worker.stdout.close()
                if worker.wait()!=0:
                    raise RuntimeError(f"Layer worker failed on {job['shot']['id']}")
        check(temp,scale,fps,count,False)
        temp.replace(target)
    return target


def assemble(destination,clips,speech,ambience,scale,fps,count):
    from .lipsync import save_pcm
    destination.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory(dir=destination.parent) as folder:
        work = Path(folder)
        save_pcm(work/'dialogue.wav',speech)
        # Only internal paths from the content-addressed cache enter the list.
        entries = [p.as_posix().replace("'","'\\''") for p in clips]
        (work/'clips.txt').write_text(''.join(f"file '{p}'\n" for p in entries),encoding='utf8')
        cmd = FF+['-f','concat','-safe','0','-i','clips.txt','-i','dialogue.wav']
        if ambience:
            cmd += ['-stream_loop','-1','-i',ambience,'-filter_complex',
                    '[2:a]volume=0.1[bed];[1:a][bed]amix=inputs=2:duration=first:normalize=0,alimiter=latency=1[a]',
                    '-map','0:v','-map','[a]']
        else:
            cmd += ['-map','0:v','-map','1:a']
        temp = work/'export.mp4'
        subprocess.run(cmd+['-c:v','copy','-c:a','aac','-b:a','96k','-movflags','+faststart',
                            str(temp)],cwd=work,check=True)
        check(temp,scale,fps,count)
        temp.replace(destination)
