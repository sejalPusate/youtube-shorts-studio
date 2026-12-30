"""Conform the approved Folded Promise episode and a Phase 5 take to 10 fps."""
import argparse
import hashlib
import json
from pathlib import Path

from .__main__ import load
from .lipsync import RATE, save_pcm
from .voice import read_pcm

SCRIPT = 'projects/rain-letters/ep01/script.json'


def conform(sync: Path, out: Path):
    plan = load(SCRIPT)
    if ([s.target_seconds for s in plan.shots] != [5,5,5,6] or
        plan.ending.duration_seconds != 3 or plan.episode.target_seconds != 24):
        raise ValueError('This edit requires the approved 24-second cut')
    for actor in plan.cast:
        actor.asset_id = actor.id + '_adult'
    plan.ending.cta = 'Subscribe for Part 2'
    take = json.loads((sync/'timeline.json').read_text(encoding='utf8'))
    lines = {row['line']:row for row in take['lines']}
    manifest = json.loads((Path(take['take'])/'manifest.json').read_text(encoding='utf8'))
    source = {row['line']:row for row in manifest}
    track = bytearray(24 * RATE * 2)
    start = 0
    cuts = []
    for shot in plan.shots:
        cuts.append([start*10+1,shot.camera_id])
        for line in shot.dialogue:
            row, audio = lines[line.id], source[line.id]
            path = Path(take['take'])/f'{line.id}.wav'
            rate, channels, pcm = read_pcm(path)
            if (rate != RATE or channels != 1 or row['speaker'] != line.speaker or
                audio['text'] != line.text or audio['language'] != 'en' or
                row['sha256'] != hashlib.sha256(path.read_bytes()).hexdigest()):
                raise ValueError(f'{line.id}: script, cues or original audio mismatch')
            row['start'] = start + {'l1':.55, 'l2':.82}[line.id]
            if row['start']+len(pcm)/(2*RATE) > start+shot.target_seconds:
                raise ValueError('Line exceeds shot')
            pos = round(row['start']*RATE)*2
            track[pos:pos+len(pcm)] = pcm
            voiced = [cue for cue in row['cues'] if cue['value'] != 'X']
            row['caption'] = [round(row['start']+voiced[0]['start']-.05,2),
                              round(row['start']+voiced[-1]['end']+.28,2),line.text]
        start += shot.target_seconds
    out.mkdir(parents=True,exist_ok=True)
    save_pcm(out/'speech.wav',track)
    data = dict(package=plan.model_dump(),cuts=cuts,lines=list(lines.values()),sync=str(sync))
    (out/'edit.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    return data


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sync',type=Path)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    for row in conform(args.sync,args.output)['lines']:
        print(row['speaker'],row['start'],row['caption'])

