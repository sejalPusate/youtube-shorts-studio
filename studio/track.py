"""Synthesize and recognize each unique line once. Cue times stay relative to a shot."""
import hashlib
import json
from pathlib import Path
import tempfile
import wave

from .library import digest, write_json
from .lipsync import RATE, analyze, correct, save_pcm
from .registry import VOICES
from .speech import synthesize
from .voice import read_pcm


def line_audio(root, language, actor, line, media):
    recording = media.get(line.recording)
    profile = VOICES[actor.voice]
    key = digest(['voice-1',language,profile,actor.speed,line.text,
                  [line.recording, recording['sha256']] if recording else None])
    folder = root/'cache'/'speech'/key
    meta, wav = folder/'cues.json',folder/'line.wav'
    if meta.exists() and wav.exists():
        try:
            info = json.loads(meta.read_text())
        except ValueError:
            info = {}
        if isinstance(info,dict) and info.get('raw') and 'source' in info and (
                info.get('sha256')==hashlib.sha256(wav.read_bytes()).hexdigest()):
            print('  reuse audio',line.id,flush=True)
            return read_pcm(wav)[2],info
    folder.mkdir(parents=True,exist_ok=True)
    print('  voice + Rhubarb',line.id,flush=True)
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        work = Path(temp)
        if recording:
            source = Path(recording['path'])
        else:
            rate, pcm = synthesize(line.text,actor.voice,actor.speed)
            source = work/'source.wav'
            with wave.open(str(source),'wb') as handle:
                handle.setparams((1,2,rate,0,'NONE','NONE'))
                handle.writeframes(pcm)
        row = dict(sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                   language=language,line='result',text=line.text)
        pcm, cues = analyze(source,row,work)
        if not any(pcm) or not any(c['value']!='X' for c in cues):
            raise ValueError(f'{line.id}: no recognizable speech. Check WAV or pronunciation')
        save_pcm(work/'normalized.wav',pcm)
        (work/'normalized.wav').replace(wav)
        info = dict(sha256=hashlib.sha256(wav.read_bytes()).hexdigest(),raw=cues,
                    source=line.recording or profile, speed=None if recording else actor.speed)
        write_json(meta,info)
        return pcm,info


def soundscape(audio: bytearray, sound: str) -> bytes:
    """Optional locally synthesized effects, with short ramps at cuts."""
    if sound=='silence':
        return bytes(audio)
    import numpy as np
    pcm = np.frombuffer(audio,dtype='<i2').astype('f')
    t = np.arange(len(pcm))/RATE
    if sound=='clock':
        local = t % .5
        bed = np.sin(2*np.pi*(630+150*(t%1 < .5))*local)*np.exp(-local*95)*670
    else:
        noise = np.random.default_rng(19).standard_normal(len(t))
        sea = np.convolve(noise,np.ones(31)/31,'same')
        bed = (sea*1880+noise*67)*(.87+.35*np.sin(t*2.7))
    ramp = np.clip(np.minimum(t,t[-1]-t)/.2,0,1)
    return np.clip(pcm+bed*ramp,-32767,32767).astype('<i2').tobytes()


def schedule(story, shot, root: Path, media: dict, fps: int, *, timing_only=False):
    audio = bytearray()
    lines = []
    for line in shot.dialogue:
        try:
            samples,info = line_audio(root,story.language,story.cast[line.speaker],line,media)
        except (ValueError, OSError, RuntimeError) as exc:
            raise ValueError(f'{shot.id}/{line.id}: {exc}') from exc
        audio.extend(bytes(2*round(RATE*line.pause)))
        start = len(audio)/(2*RATE)
        duration = len(samples)/(2*RATE)
        cues = correct(info['raw'],{'offset_ms':line.offset_ms},duration)
        lines.append(dict(line=line.id, speaker=line.speaker, text=line.text, start=start,
                          duration=duration, cues=cues,source=info['source'],sha256=info['sha256']))
        audio.extend(samples)
    count = round(shot.seconds*fps)
    padding = 2*(count*RATE//fps)-len(audio)
    if padding<0:
        raise ValueError(f'{shot.id}: speech and pauses need {len(audio)/(2*RATE):.3f}s. '
                         f'Increase seconds from {shot.seconds} or adjust the voice speed')
    if timing_only:
        return count,lines,b''
    audio.extend(bytes(padding))
    return count,lines,soundscape(audio,story.locations[shot.scene].sound)
