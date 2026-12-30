"""Compile a Phase 4 take to a local PCM track and Rhubarb cues."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import wave

from pydantic import TypeAdapter
from .registry import DATA
from .schema import Id
from .voice import read_pcm

RATE = 24000
RHUBARB = os.getenv('RHUBARB_EXE', 'D:/Tools/Rhubarb-Lip-Sync-1.14.0-Windows/rhubarb.exe')
FFMPEG = os.getenv('FFMPEG_EXE', 'D:/Tools/ffmpeg-9.1-essentials_build/bin/ffmpeg.exe')
RECOGNIZERS = {'en':'pocketSphinx', 'hi':'phonetic'}


def save_pcm(path: Path, pcm: bytes):
    with wave.open(str(path),'wb') as out:
        out.setparams((1,2,RATE,0,'NONE','NONE'))
        out.writeframes(pcm)


def analyze(src: Path, row: dict, work: Path) -> tuple[bytes, list]:
    if hashlib.sha256(src.read_bytes()).hexdigest() != row['sha256']:
        raise ValueError(f'{src.name}: WAV changed since generation')
    rate, channels, pcm = read_pcm(src)
    wav = work / 'line.wav'
    if (rate,channels) != (RATE,1):
        pcm = subprocess.run([FFMPEG,'-v','error','-i',str(src),'-ar',str(RATE),
                              '-ac','1','-f','s16le','pipe:1'],check=True,
                             capture_output=True,timeout=60).stdout
    save_pcm(wav,pcm)
    lang = row['language']
    args = [RHUBARB,'-f','json','-r',RECOGNIZERS[lang],'--threads','2','--quiet']
    if lang == 'en':
        text = work/'line.txt'
        text.write_text(row['text'],encoding='utf8')
        args.extend(['-d',str(text)])
    output = work / (row['line']+'.json')
    subprocess.run([*args,'-o',str(output),str(wav)],check=True,timeout=180)
    return pcm, json.loads(output.read_text(encoding='utf-8-sig'))['mouthCues']


def correct(cues: list, edit: dict, duration: float) -> list:
    if not isinstance(edit,dict) or edit.keys()-{'offset_ms','cues'}:
        raise ValueError('Use offset_ms or cues per line')
    offset = edit.get('offset_ms',0)
    if type(offset) is not int or abs(offset)>duration*1000:
        raise ValueError('offset_ms must be an integer within the line')
    result = []
    previous = 0
    for c in edit.get('cues',cues):
        start,end,shape = c['start'],c['end'],c['value']
        if (type(start) not in (int,float) or type(end) not in (int,float)
                or not previous <= start < end <= duration+.011
                or shape not in set('ABCDEFGHX')):
            raise ValueError(f'Invalid or overlapping Rhubarb cue {c}')
        previous = end
        a,b = max(0,start+offset/1000),min(duration,end+offset/1000)
        if a < b:
            result.append(dict(start=a,end=b,value=shape))
    if not result:
        raise ValueError('No usable mouth cues')
    return result


def compile_take(take: Path, edits: dict, seconds: float | None = None) -> Path:
    rows = json.loads((take/'manifest.json').read_text(encoding='utf8'))
    ids = [TypeAdapter(Id).validate_python(r['line']) for r in rows]
    if not ids or len(ids)!=len(set(ids)) or not isinstance(edits,dict) or edits.keys()-set(ids):
        raise ValueError('Expected unique line IDs and edits keyed by existing line ID')
    for row in rows:
        TypeAdapter(Id).validate_python(row['speaker'])
        if row['language'] not in RECOGNIZERS:
            raise ValueError('Expected language en or hi')
    if seconds is not None and not 0 < seconds <= 600:
        raise ValueError('Duration must be positive and at most 600s')
    parent = DATA/'renders'/'phase5'
    parent.mkdir(parents=True,exist_ok=True)
    pcm = bytearray()
    lines = []
    with tempfile.TemporaryDirectory(dir=parent) as folder:
        work = Path(folder)
        for row in rows:
            name = row['line']
            src = take / (name+'.wav')
            if src.resolve().parent != take.resolve() or row['file'] != src.name:
                raise ValueError('Expected a local WAV named for the line')
            samples,raw = analyze(src,row,work)
            if lines:
                pcm.extend(bytes(int(.16*RATE)*2))
            start = len(pcm)/(2*RATE)
            duration = len(samples)/(2*RATE)
            pcm.extend(samples)
            cues = correct(raw,edits.get(name,{}),duration)
            lines.append(dict(line=name,speaker=row['speaker'],start=start,duration=duration,
                              recognizer=RECOGNIZERS[row['language']],sha256=row['sha256'],
                              raw=raw,cues=cues))
        if seconds is not None:
            padding = round(seconds*RATE)*2-len(pcm)
            if padding < 0:
                raise ValueError('Dialogue exceeds duration; audio was not truncated')
            pcm.extend(bytes(padding))
        output = work/'sync'
        output.mkdir()
        save_pcm(output/'dialogue.wav',pcm)
        timeline = dict(take=str(take),seconds=len(pcm)/(2*RATE),lines=lines)
        (output/'timeline.json').write_text(json.dumps(timeline,indent=2),encoding='utf8')
        dest = parent/(rows[0]['language']+'-'+work.name)
        output.rename(dest)
        return dest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('take',type=Path)
    parser.add_argument('--edits',type=Path)
    parser.add_argument('--seconds',type=float)
    args = parser.parse_args()
    try:
        corrections = json.loads(args.edits.read_text(encoding='utf-8-sig')) if args.edits else {}
        print(compile_take(args.take,corrections,args.seconds))
    except (KeyError,TypeError,ValueError,OSError,subprocess.SubprocessError) as exc:
        parser.error(str(exc))

