"""Validate the supported close-up and reuse the exact Phase 6 audio and mouth cues."""
import json
from pathlib import Path
import sys
import wave

from studio.schema import Package


def prepare(source: Path, dest: Path):
    edit = json.loads((source/'edit.json').read_text(encoding='utf8'))
    plan = Package.model_validate(edit['package'])
    shot = plan.shots[1]
    cast = {c.id:c.asset_id for c in plan.cast}
    if (cast != {'mira':'mira_adult','tavi':'tavi_adult'} or shot.environment_id!='rain_stop'
            or shot.camera_id!='close_left' or plan.shots[0].target_seconds!=5
            or len(shot.dialogue)!=1 or shot.dialogue[0].speaker!='mira'
            or shot.actors[0].action_id!='look_up' or shot.actors[0].expression!='curious'):
        raise ValueError('Proof supports the Phase 6 rainy bus-stop close-up only')
    line = next(l for l in edit['lines'] if l['line']==shot.dialogue[0].id)
    if line['speaker']!='mira' or line['caption'][2]!=shot.dialogue[0].text:
        raise ValueError('Cue or speaker mismatch')
    dest.mkdir(parents=True,exist_ok=True)
    (dest/'l1.txt').write_text(line['caption'][2],encoding='utf8')
    (dest/'cue.json').write_text(json.dumps({'lines':[line]},indent=2))
    with wave.open(str(source/'mix.wav'),'rb') as audio:
        rate = audio.getframerate()
        audio.setpos(round(5.5*rate))
        samples = audio.readframes(3*rate)
        with wave.open(str(dest/'excerpt.wav'),'wb') as excerpt:
            excerpt.setparams(audio.getparams())
            excerpt.writeframes(samples)


if __name__ == '__main__':
    prepare(*map(Path,sys.argv[1:]))

