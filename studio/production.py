"""The default production path is the layered renderer. Legacy commands are independent."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from .export import assemble, captions, preflight, video, PRESETS, ROOT
from .library import assets, current, digest, install, safe_child, write_json
from .lipsync import RATE
from .registry import voice_status
from .story import Story
from .track import schedule


def version():
    files = [*sorted((ROOT/'engine/layers').glob('*.py')),ROOT/'studio/visemes.py',ROOT/'studio/export.py']
    return sha256(b''.join(p.read_bytes() for p in files)).hexdigest()


def select(story: Story, episode: int | None, shots: str | None, preview: bool = False):
    episodes = [ep for ep in story.episodes if episode is None or ep.number==episode]
    if not episodes:
        raise ValueError(f'Episode {episode} does not exist')
    if shots and len(episodes)!=1:
        raise ValueError('Select one episode with --episode for shot selection')
    for ep in episodes:
        wanted = shots.split(',') if shots is not None else []
        selected = [s for s in ep.shots if not wanted or s.id in wanted]
        if wanted and len(selected)!=len(wanted):
            raise ValueError(f'Choose unique IDs from {[s.id for s in ep.shots]}')
        yield ep,selected[:2] if preview and not wanted else selected


def produce(story: Story, root: Path, media: dict, episode: int | None, shots: str | None,
            preset: str, preview: bool) -> None:
    preflight()
    scale,fps = PRESETS[preset]
    cache = safe_child(root,'cache','layers')
    cache.mkdir(parents=True,exist_ok=True)
    build = version()
    for ep,selection in select(story,episode,shots,preview):
        folder = safe_child(root,f'ep{ep.number:02}','previews' if preview else 'exports')
        track,clips,records = bytearray(),[],[]
        total = 0
        for i,shot in enumerate(selection,1):
            print(f'Episode {ep.number} | {i}/{len(selection)} {shot.id}',flush=True)
            count,lines,pcm = schedule(story,shot,root,media,fps)
            loc = story.locations[shot.scene].model_dump()
            bg = media.get(loc['image'],{})
            plate = cache/(digest([build,loc,bg,scale])+'.png')
            job = dict(build=build,scale=scale,fps=fps,frames=count,shot=shot.model_dump(),
                       location=loc,plate=str(plate),image=bg.get('path'),lines=lines,
                       cast={p.character:story.cast[p.character].model_dump() for p in shot.actors})
            clips.append(video(cache,job,captions(story.language,lines)))
            records.append(dict(shot=shot.id, start_frame=total, frames=count,
                                cache=clips[-1].stem, lines=lines))
            total += count
            track.extend(pcm)
        if not preview:
            count = round(ep.ending.seconds*fps)
            job = dict(build=build,scale=scale,fps=fps,frames=count,ending=ep.ending.model_dump())
            clips.append(video(cache,job,captions(story.language,[],ep.ending),card=True))
            track.extend(bytes(count*2*RATE//fps))
            total += count
        bed = media.get(ep.ambience,{})
        sources = {key:{**info,**story.media[key].model_dump()} for key,info in media.items()}
        manifest = dict(story=digest(story.model_dump()),episode=ep.number,preset=preset,
                        frames=total,fps=fps,shots=records,preview=preview,media=sources,
                        renderer='layers',build=build,audio=sha256(track).hexdigest())
        target = folder/f'{story.series_id}-{preset}-{digest(manifest)[:12]}.mp4'
        assemble(target,clips,track,bed.get('path'),scale,fps,total)
        write_json(target.with_suffix('.json'),manifest)
        print(f'Verified {total} frames at {fps} fps | {target}',flush=True)


def load_story(file: str | Path) -> Story:
    from .__main__ import distinct
    path = Path(file)
    if path.suffix.lower()!='.json' or '..' in path.parts:
        raise ValueError('Use a JSON filename without traversal')
    return Story.model_validate(json.loads(path.read_text(encoding='utf-8-sig'),object_pairs_hook=distinct))


def describe(story: Story):
    for ep in story.episodes:
        print(f'{story.series_id} {story.language} | {ep.number}. {ep.title} | '
              f'{sum(s.seconds for s in ep.shots)+ep.ending.seconds:g}s | '
              f'{", ".join(s.id for s in ep.shots)}')
    for actor in story.cast.values():
        if voice_status(actor.voice)!='available':
            print(f'Warning: {actor.name} requires {actor.voice} or imported recordings')


def check_timing(story: Story, root: Path, media: dict, episode: int) -> None:
    _,selected = next(select(story,episode,None))
    for shot in selected:
        # Test the shorter quantized duration. If the audio fits it, both presets fit.
        fps = min((p[1] for p in PRESETS.values()), key=lambda f: round(shot.seconds*f)/f)
        _,lines,_ = schedule(story,shot,root,media,fps,timing_only=True)
        captions(story.language,lines)
        used = lines[-1]['start']+lines[-1]['duration'] if lines else 0
        print(f'{shot.id} | {used:.3f}s speech with pauses in {shot.seconds:g}s')


def main(argv):
    parser = argparse.ArgumentParser(prog='python -m studio',
        description='Local 2.5D story production. Version 1 plans still support validate and inspect.')
    commands = parser.add_subparsers(dest='command',required=True)
    for name in ('import','validate','inspect','preview','render'):
        sub = commands.add_parser(name)
        sub.add_argument('source',help='story JSON for import or a local series ID')
        if name!='import':
            sub.add_argument('--lang',choices=['en','hi'],default='en',help='For installed IDs only')
        if name=='validate':
            sub.add_argument('--timing',type=int,metavar='EPISODE',
                             help='Check an imported episode with actual audio at both frame rates')
        if name in ('preview','render'):
            target = sub.add_mutually_exclusive_group()
            target.add_argument('--episode',type=int)
            target.add_argument('--all',action='store_true')
            sub.add_argument('--preset',choices=PRESETS,default='draft' if name=='preview' else 'final')
            if name=='preview':
                sub.add_argument('--shots',help='Comma-separated IDs, default first two shots per episode')
    commands.add_parser('schema')
    commands.add_parser('brief').add_argument('source',help='idea or pointers in a UTF-8 text file')
    args = parser.parse_args(argv)
    try:
        if args.command=='schema':
            print(json.dumps(Story.model_json_schema(),indent=2))
        elif args.command=='brief':
            print('Write one original JSON screenplay following the supplied schema. '
                  'Start with an immediate conflict. Keep lines short and leave time for reactions. '
                  'Use consistent keys and wardrobe. Carry forward continuity facts, resolve every '
                  'open question by the final resolution and use only listed actions. Number from 1. '
                  'Match voice prefixes to language. Use no external media or invented permissions. '
                  'Use 0 actors for establish, 1 for medium/portrait, 2 for two_shot. Speakers must '
                  'be visible. Each episode needs unique line and shot IDs. Rooms allow clock, books, '
                  'lamp and clear weather. Coasts allow moon, boat and beacon. No Markdown.\n'
                  +Path(args.source).read_text(encoding='utf-8-sig'))
            print(json.dumps(Story.model_json_schema()))
        elif args.command in ('import','validate','inspect') and args.source.lower().endswith('.json'):
            if getattr(args,'timing',None) is not None:
                raise ValueError('Import first, then validate SERIES_ID --timing EPISODE')
            story = load_story(args.source)
            base = Path(args.source).resolve().parent
            if args.command=='import':
                print('Imported',install(story,base))
            else:
                assets(story,base)
            describe(story)
        else:
            if args.command=='import':
                raise ValueError('Import requires a structured story.json file')
            story,root,media = current(args.source,args.lang)
            if args.command in ('validate','inspect'):
                describe(story)
                if getattr(args,'timing',None) is not None:
                    check_timing(story,root,media,args.timing)
            else:
                episode = None if args.all else (1 if args.episode is None else args.episode)
                produce(story,root,media,episode,getattr(args,'shots',None),args.preset,args.command=='preview')
        return 0
    except KeyboardInterrupt:
        print('Stopped. Run the same command to resume from completed shots.')
        return 130
    except (KeyError,ValueError,OSError,RuntimeError,ImportError,subprocess.SubprocessError) as exc:
        parser.error(str(exc))
