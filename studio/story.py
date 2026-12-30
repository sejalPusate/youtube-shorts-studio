"""Version 2 illustrated screenplays. One cast and location library per story."""
import re
from typing import Annotated, Literal, Self

from pydantic import Field, StringConstraints, model_validator
from .schema import Model, Id, Text
from .registry import VOICES

Color = Annotated[str, Field(pattern='^[0-9a-fA-F]{6}$')]
Caption = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=86,
                                           pattern=r'^[^{}\\\x00-\x1f]+$')]
Scale = Annotated[float, Field(ge=.8, le=1.2)]


class Media(Model):
    kind: Literal['illustration', 'recording', 'ambience']
    source: Text
    license: Text
    authorized: bool

    @model_validator(mode='after')
    def permission(self) -> Self:
        if not self.authorized:
            raise ValueError('Media needs explicit usage rights')
        return self


class Outfit(Model):
    style: Literal['coat','knit','uniform']
    fabric: Color
    accent: Color
    scarf: bool = False


class Identity(Model):
    name: Text
    age: int = Field(ge=18, le=95)
    face: Literal['oval','angular']
    skin: Color
    hair: Literal['curls','bob','swept','crop','bun']
    hair_color: Color
    eyes: Color = '835138'
    eye_scale: Scale = 1.
    face_width: Scale = 1.
    shoulders: Scale = 1.
    height: Scale = 1.
    accessories: list[Literal['glasses','earrings','beard','freckles']] = Field(default_factory=list)
    voice: Id = Field(json_schema_extra={'enum':sorted(VOICES)})
    speed: float = Field(default=1.,ge=.65,le=1.5)
    outfits: dict[Id,Outfit] = Field(min_length=1)


class Scene(Model):
    setting: Literal['room','coast','illustration']
    sound: Literal['silence','surf','clock'] = 'silence'
    time: Literal['day','dusk','night']
    weather: Literal['clear','rain','snow'] = 'clear'
    light: Literal['warm','cool','neutral'] = 'neutral'
    props: list[Literal['clock','books','lamp','beacon','boat','moon']] = Field(default_factory=list)
    image: Id | None = None

    @model_validator(mode='after')
    def compatible(self) -> Self:
        allowed = {'room': {'clock','books','lamp'}, 'coast': {'beacon','boat','moon'},
                   'illustration': set()}[self.setting]
        if set(self.props)-allowed or len(set(self.props))!=len(self.props):
            raise ValueError(f'Use distinct {self.setting} props from {sorted(allowed)}')
        if self.sound=='clock' and 'clock' not in self.props:
            raise ValueError('The ticking sound requires the clock prop')
        if (self.setting=='illustration') != bool(self.image):
            raise ValueError('Only illustration scenes require an image ID')
        if self.setting=='room' and self.weather!='clear':
            raise ValueError('Indoor weather is unsupported. Use clear')
        return self


class Pose(Model):
    character: Id
    outfit: Id
    expression: Literal['neutral','smile','worried','surprised','sad','determined']
    action: Literal['idle','look_up','nod','wave','hand_to_heart','shake_head'] = 'idle'
    facing: Literal['left','right']


class Dialogue(Model):
    id: Id
    speaker: Id
    text: Caption
    pause: float = Field(default=.22,ge=0,le=5)
    recording: Id | None = None
    offset_ms: int = Field(default=0,ge=-500,le=500)


class Shot(Model):
    id: Id
    scene: Id
    camera: Literal['portrait','medium','two_shot','establish']
    move: Literal['push','pull','pan','still'] = 'push'
    transition: Literal['cut','fade'] = 'cut'
    seconds: float = Field(ge=1,le=30)
    actors: list[Pose] = Field(max_length=2)
    dialogue: list[Dialogue] = Field(default_factory=list,max_length=10)

    @model_validator(mode='after')
    def stage(self) -> Self:
        ids = [a.character for a in self.actors]
        count = {'portrait':1,'medium':1,'two_shot':2,'establish':0}[self.camera]
        if len(set(ids))!=count or len(ids)!=count:
            raise ValueError(f'{self.camera} requires {count} distinct actors')
        for line in self.dialogue:
            if line.speaker not in ids or not line.text.strip():
                raise ValueError(f'{line.id}: supply text and a visible speaker from {ids}')
        return self


class Ending(Model):
    type: Literal['cliffhanger','resolution']
    line: Caption
    cta: Caption | None = None
    seconds: float = Field(ge=2, le=8, default=3.)


class Episode(Model):
    number: int = Field(ge=1,le=999)
    title: Text
    starts_with: dict[Id,Text]
    ends_with: dict[Id,Text]
    opens: list[Id] = Field(default_factory=list)
    resolves: list[Id] = Field(default_factory=list)
    shots: list[Shot] = Field(min_length=1,max_length=60)
    ambience: Id | None = None
    ending: Ending


class Story(Model):
    schema_version: Literal['2.0']
    series_id: Id
    title: Text
    language: Literal['en','hi']
    premise: Text
    cast: dict[Id,Identity] = Field(min_length=1)
    locations: dict[Id,Scene] = Field(min_length=1)
    media: dict[Id,Media] = Field(default_factory=dict)
    episodes: list[Episode] = Field(min_length=1,max_length=99)

    @model_validator(mode='after')
    def continuity(self) -> Self:
        def media(key,kind):
            if key and (key not in self.media or self.media[key].kind!=kind):
                raise ValueError(f'Missing {kind} declaration for {key}')
        voices = sorted(v for v in VOICES if v.startswith(self.language+'_'))
        for key,actor in self.cast.items():
            if actor.voice not in voices:
                raise ValueError(f'cast.{key}.voice: choose from {voices}')
        for loc in self.locations.values():
            media(loc.image,'illustration')
        pending = set()
        for n,ep in enumerate(self.episodes,1):
            if len(self.episodes)>1 and (not ep.starts_with or not ep.ends_with):
                raise ValueError(f'Episode {n}: provide continuity facts for this arc')
            if ep.number!=n or (n>1 and ep.starts_with != self.episodes[n-2].ends_with):
                raise ValueError(f'Episode {n}: check numbering and carry forward previous ends_with exactly')
            if (len(set(ep.opens))!=len(ep.opens) or len(set(ep.resolves))!=len(ep.resolves)
                    or set(ep.resolves)-pending or set(ep.opens)&(pending|set(ep.resolves))):
                raise ValueError(f'Episode {n}: unknown resolution or repeated open question')
            pending.difference_update(ep.resolves)
            pending.update(ep.opens)
            last = n==len(self.episodes)
            if last and (pending or ep.ending.type!='resolution'):
                raise ValueError(f'Final episode must resolve all questions: {sorted(pending)}')
            if not last and ep.ending.type=='cliffhanger' and not pending:
                raise ValueError(f'Episode {n} cliffhanger needs an open thread')
            media(ep.ambience,'ambience')
            seen = set()
            for shot in ep.shots:
                prefix = f'episodes.{n-1}.{shot.id}'
                if shot.scene not in self.locations:
                    raise ValueError(f'{prefix}: unknown scene {shot.scene}')
                for pose in shot.actors:
                    if pose.character not in self.cast or pose.outfit not in self.cast[pose.character].outfits:
                        raise ValueError(f'{prefix}: missing character/outfit {pose.character}/{pose.outfit}')
                for key in [shot.id,*(l.id for l in shot.dialogue)]:
                    if key in seen:
                        raise ValueError(f'{prefix}: duplicate shot or line ID {key}')
                    seen.add(key)
                for line in shot.dialogue:
                    media(line.recording,'recording')
                    if self.language=='en' and not line.recording and re.search('[\u0900-\u097f]',line.text):
                        raise ValueError(f'{prefix}.{line.id}: use Hindi speech for Devanagari')
        return self
