from typing import Annotated, Literal, Self
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationError, model_validator

from .registry import reference


def portable(value: str) -> str:
    if value in {"con", "nul", "prn", "aux"} or (
        value.startswith(("com", "lpt")) and value[3:] in "123456789" and len(value) == 4
    ):
        raise ValueError("reserved Windows device name")
    return value


Id = Annotated[str, Field(pattern=r"^[a-z][a-z0-9_-]{0,63}$"), AfterValidator(portable)]
Text = Annotated[str, Field(min_length=1, pattern=r"\S")]
Seconds = Annotated[int, Field(gt=0)]


class Model(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class Episode(Model):
    number: int = Field(gt=0)
    title: Text
    language: Literal["en", "hi"]
    target_seconds: Seconds


class Character(Model):
    id: Id
    asset_id: Annotated[Id, AfterValidator(reference("character"))]
    voice_id: Annotated[Id, AfterValidator(reference("voice"))]


class Actor(Model):
    character_id: Id
    position: Literal["left", "right"]
    action_id: Annotated[Id, AfterValidator(reference("action"))]
    expression: Annotated[Id, AfterValidator(reference("expression"))]


class Line(Model):
    id: Id
    speaker: Id
    text: Text


class Shot(Model):
    id: Id
    environment_id: Annotated[Id, AfterValidator(reference("set"))]
    target_seconds: Seconds
    camera_id: Annotated[Id, AfterValidator(reference("camera"))]
    actors: list[Actor] = Field(min_length=1)
    dialogue: list[Line]
    sfx: list[Annotated[Id, AfterValidator(reference("sfx"))]] = Field(default_factory=list)


class Ending(Model):
    type: Literal["cliffhanger", "resolution"]
    line: Text
    cta: Text
    duration_seconds: Seconds


class Package(Model):
    schema_version: Literal["1.0"]
    series_id: Id
    episode: Episode
    subtitles: bool
    cast: list[Character] = Field(min_length=1)
    shots: list[Shot] = Field(min_length=1)
    ending: Ending

    @model_validator(mode="after")
    def relationships(self) -> Self:
        errors = []
        ids: set[str] = set()

        def reject(path: tuple, value: object, reason: str) -> None:
            errors.append(dict(type="value_error", loc=path, input=value,
                               ctx={"error": ValueError(reason)}))

        def unique(path: tuple, value: str, seen: set[str]) -> None:
            if value in seen:
                reject(path, value, f"duplicate {value}")
            seen.add(value)

        for i, member in enumerate(self.cast):
            unique(("cast", i, "id"), member.id, ids)
            if not member.voice_id.startswith(self.episode.language + "_"):
                reject(("cast", i, "voice_id"), member.voice_id,
                       f"choose a {self.episode.language}_ voice")
        cast = ids.copy()
        for i, shot in enumerate(self.shots):
            path = ("shots", i)
            unique((*path, "id"), shot.id, ids)
            actors, positions = set(), set()
            for j, actor in enumerate(shot.actors):
                key = (*path, "actors", j)
                unique((*key, "character_id"), actor.character_id, actors)
                unique((*key, "position"), actor.position, positions)
                if actor.character_id not in cast:
                    reject((*key, "character_id"), actor.character_id, f"choose from {sorted(cast)}")
            if shot.camera_id.startswith("close_") and shot.camera_id[6:] not in positions:
                reject((*path, "camera_id"), shot.camera_id, "close-up needs an actor on that side")
            if shot.camera_id == "two_shot" and len(actors) != 2:
                reject((*path, "camera_id"), shot.camera_id, "two_shot needs two actors")
            for j, line in enumerate(shot.dialogue):
                key = (*path, "dialogue", j)
                unique((*key, "id"), line.id, ids)
                if line.speaker not in actors:
                    reject((*key, "speaker"), line.speaker, f"choose from {sorted(actors)}")
        total = sum(s.target_seconds for s in self.shots) + self.ending.duration_seconds
        if self.episode.target_seconds != total:
            reject(("episode", "target_seconds"), self.episode.target_seconds,
                   f"shots plus end card total {total} seconds")
        if errors:
            raise ValidationError.from_exception_data(type(self).__name__, errors)
        return self

    def dependencies(self) -> set[tuple[str, str]]:
        refs = set()
        for member in self.cast:
            refs.update([("character", member.asset_id), ("voice", member.voice_id)])
        for shot in self.shots:
            refs.update([("set", shot.environment_id), ("camera", shot.camera_id)])
            refs.update(("sfx", sound) for sound in shot.sfx)
            for actor in shot.actors:
                refs.update([("action", actor.action_id), ("expression", actor.expression)])
                if actor.action_id == "present_note":
                    refs.add(("prop", "folded_note"))
        return refs
