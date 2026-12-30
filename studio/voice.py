"""Offline line audio. Use python -m studio.voice --help."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile
import wave

from .__main__ import load
from .registry import DATA, VOICES
from .schema import Package
from .speech import synthesize


def read_pcm(path: Path) -> tuple[int, int, bytes]:
    try:
        with wave.open(str(path), 'rb') as src:
            rate, channels, frames = src.getframerate(), src.getnchannels(), src.getnframes()
            if (src.getsampwidth()!=2 or channels not in (1,2) or
                    not 8000 <= rate <= 96000 or not 0 < frames <= 120*rate):
                raise ValueError(f'{path}: expected 16-bit PCM mono/stereo, 8–96 kHz, up to 120s')
            pcm = src.readframes(frames)
            if len(pcm) != frames*channels*2 or not any(pcm):
                raise ValueError(f'{path}: truncated or silent audio')
            return rate, channels, pcm
    except (EOFError, wave.Error) as exc:
        raise ValueError(f'{path}: invalid PCM WAV') from exc


def generate(plan: Package, root: Path, voices: dict[str,str], imports: dict[str,Path],
             speed: float) -> Path:
    lang = plan.episode.language
    cast = {c.id:c.voice_id for c in plan.cast}
    if not .65 <= speed <= 1.5:
        raise ValueError('Speed must be 0.65 to 1.5')
    for actor, voice in voices.items():
        if actor not in cast or voice not in VOICES or not voice.startswith(lang+'_'):
            raise ValueError(f'Invalid {lang} assignment: {actor}={voice}')
        cast[actor] = voice
    line_ids = {l.id for shot in plan.shots for l in shot.dialogue}
    if not line_ids or imports.keys()-line_ids:
        raise ValueError(f'Check dialogue line IDs: {sorted(line_ids)}')
    parent = root/'projects'/plan.series_id/f'ep{plan.episode.number:02}'/'audio'/lang
    if not parent.resolve().is_relative_to(root.resolve()):
        raise ValueError('Unsafe audio destination')
    parent.mkdir(parents=True, exist_ok=True)
    # Each completed take is immutable to the CLI. Publish only after validation.
    with tempfile.TemporaryDirectory(dir=parent) as work:
        take = Path(work)/'take'
        take.mkdir()
        records = []
        for shot in plan.shots:
            elapsed = 0
            for line in shot.dialogue:
                voice = cast[line.speaker]
                path = take/(line.id+'.wav')
                if line.id in imports:
                    source = imports[line.id].resolve(strict=True)
                    rate, channels, pcm = read_pcm(source)
                    meta = dict(engine='import', source=source.name, rights='restricted pending owner review')
                else:
                    rate, pcm = synthesize(line.text,voice,speed)
                    channels = 1
                    meta = dict(engine='Kitten Nano 0.8 INT8' if lang=='en' else 'eSpeak NG 1.52.0',
                                voice=voice, profile=VOICES[voice], speed=speed,
                                rights='Apache-2.0 model' if lang=='en' else 'GPL-3.0 engine, synthetic voice')
                with wave.open(str(path),'wb') as dst:
                    dst.setparams((channels,2,rate,0,'NONE','NONE'))
                    dst.writeframes(pcm)
                rate, channels, pcm = read_pcm(path)
                frames = len(pcm)//(channels*2)
                duration = frames/rate
                elapsed += duration
                records.append(dict(shot=shot.id, line=line.id, speaker=line.speaker,
                                    language=lang, text=line.text, file=path.name,
                                    sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                    frames=frames, sample_rate=rate, channels=channels,
                                    seconds=duration, **meta))
                print(f'{shot.id}/{line.id} {line.speaker} {duration:.3f}s')
            if elapsed > shot.target_seconds:
                raise ValueError(f'{shot.id}: audio {elapsed:.3f}s exceeds {shot.target_seconds}s, adjust timing')
        (take/'manifest.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
        dest = parent/('take-'+Path(work).name)
        take.rename(dest)
        return dest


def assignments(values: list[str]) -> dict[str,str]:
    result = {}
    for value in values:
        key, _, item = value.partition('=')
        if not item or key in result:
            raise ValueError(f'Expected a unique ID=value: {value}')
        result[key] = item
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('package')
    parser.add_argument('--voice',action='append',default=[],metavar='ACTOR=VOICE')
    parser.add_argument('--wav',action='append',default=[],metavar='LINE=FILE',
                        help='Authorized 16-bit PCM WAV, preserved at original speed')
    parser.add_argument('--speed',type=float,default=1,help='TTS only, 0.65 to 1.5')
    args = parser.parse_args()
    try:
        imports = {key:Path(value) for key,value in assignments(args.wav).items()}
        print(generate(load(args.package), DATA, assignments(args.voice), imports, args.speed))
    except (ValueError, RuntimeError, ImportError, OSError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
