"""Local story revisions and rights-declared media."""
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import NamedTemporaryFile

from pydantic import TypeAdapter
from .registry import DATA
from .schema import Id
from .story import Story
from .voice import read_pcm
from .lipsync import FFMPEG


def digest(obj) -> str:
    return sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile('w', encoding='utf8', dir=path.parent, delete=False) as tmp:
        json.dump(obj,tmp,ensure_ascii=False,indent=2)
    os.replace(tmp.name,path)


def safe_child(root: Path, *names: str) -> Path:
    path = root.joinpath(*names)
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError(f'Path outside {root}')
    return path


def directory(series: str, lang: str) -> Path:
    TypeAdapter(Id).validate_python(series)
    if lang not in ('en','hi'):
        raise ValueError('Expected en or hi')
    return safe_child(DATA,'projects',series,lang)


def assets(story: Story, base: Path):
    files = {}
    for key, item in story.media.items():
        suffix = '.png' if item.kind=='illustration' else '.wav'
        path = safe_child(base,'assets',key+suffix)
        if not path.is_file() or path.stat().st_size>50_000_000:
            raise ValueError(f'{key}: missing or >50 MB: {path}')
        if suffix=='.wav':
            read_pcm(path)
        else:
            with path.open('rb') as stream:
                header = stream.read(24)
            if len(header)!=24 or header[:16]!=bytes.fromhex('89504e470d0a1a0a0000000d49484452') or not all(
                0<int.from_bytes(header[i:i+4],'big')<=4096 for i in (16,20)
            ):
                raise ValueError(f'{key}: expected PNG up to 4096 pixels per side')
            decoded = subprocess.run([FFMPEG,'-nostdin','-v','error','-xerror','-f','png_pipe',
                                      '-i',str(path),'-frames:v','1','-f','null','-'],timeout=20)
            if decoded.returncode:
                raise ValueError(f'{key}: cannot decode PNG {path}')
        files[key] = {'path':str(path),'sha256':sha256(path.read_bytes()).hexdigest()}
    return files


def install(story: Story, base: Path) -> Path:
    files = assets(story,base)
    root = directory(story.series_id,story.language)
    pointer = root/'current.json'
    if pointer.exists():
        previous,_,_ = current(story.series_id,story.language)
        for key,old in previous.cast.items():
            new = story.cast.get(key)
            if not new or new.model_dump(exclude={'outfits'})!=old.model_dump(exclude={'outfits'}):
                raise ValueError(f'{key}: identity changed. Retain the cast or use a new series_id')
    obj = story.model_dump()
    hashes = {k:v['sha256'] for k,v in files.items()}
    rev = digest([obj,hashes])
    folder = safe_child(root,'revisions',rev)
    (folder/'assets').mkdir(parents=True,exist_ok=True)
    for entry in files.values():
        path = Path(entry['path'])
        target = folder/'assets'/path.name
        if path.resolve()!=target.resolve():
            shutil.copyfile(path,target)
    write_json(folder/'story.json',obj)
    write_json(pointer,{'revision':rev})
    return folder


def current(series: str, language: str):
    root = directory(series,language)
    rev = json.loads((root/'current.json').read_text())['revision']
    folder = safe_child(root,'revisions',rev)
    stored = json.loads((folder/'story.json').read_text(encoding='utf8'))
    story = Story.model_validate(stored)
    media = assets(story,folder)
    if (story.series_id!=series or story.language!=language or
        rev!=digest([stored,{k:v['sha256'] for k,v in media.items()}])):
        raise ValueError('Imported files changed. Validate and import the source again')
    return story,root,media
