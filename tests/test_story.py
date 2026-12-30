"""Production contracts and short local media probes. No episode renders."""
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from pydantic import ValidationError

from studio import export, library
from studio.lipsync import RATE, save_pcm
from studio.production import load_story, produce, select
from studio.story import Story
from studio.track import schedule
from studio.visemes import sample

SOURCE = Path('projects/borrowed-light')
LOCAL = shutil.which(export.FFMPEG) and shutil.which(export.PROBE)


class StoryTests(unittest.TestCase):
    def setUp(self):
        self.story = load_story(SOURCE/'story.json')
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        data = patch.object(library, 'DATA', self.folder)
        data.start()
        self.addCleanup(data.stop)

    def test_bilingual_arc_and_standalone(self):
        hi = load_story(SOURCE/'story.hi.json')
        self.assertEqual(hi.language, 'hi')
        self.assertEqual([p.model_dump(exclude={'voice'}) for p in hi.cast.values()],
                         [p.model_dump(exclude={'voice'}) for p in self.story.cast.values()])
        data = self.story.model_dump()
        data['episodes'] = [data['episodes'][-1]]
        data['episodes'][0].update(number=1, opens=[], resolves=[])
        self.assertEqual(len(Story.model_validate(data).episodes), 1)

    def test_invalid_staging_story_and_permissions(self):
        for path, value in [
            ('series_id','../bad'), ('series_id','con'), ('episodes.1.starts_with',{'a':'wrong'}),
            ('episodes.2.resolves',[]), ('episodes.2.ending.type','cliffhanger'),
            ('episodes.0.ending.line','  '), ('cast.isha.voice','hi_f3'), ('cast.isha.age',-1),
            ('locations.tower.props',['boat']), ('locations.tower.weather','rain'),
            ('episodes.0.shots.0.actors.0.outfit','missing'),
            ('episodes.0.shots.0.actors.0.action','touch_mirror'),
            ('episodes.0.shots.0.dialogue.0.speaker','nalin'),
            ('episodes.0.shots.0.dialogue.0.text',r'{\pos(0,0)}'),
            ('episodes.0.shots.0.dialogue.0.text','रुको'), ('episodes.0.shots.1.id','blackout'),
            ('episodes.0.shots.0.scene','attic'), ('episodes.0.shots.0.camera','two_shot'),
            ('episodes.0.shots.0.dialogue.0.recording','no_file'),
            ('media',{'track':dict(kind='ambience',source='unknown',license='unknown',authorized=False)})
        ]:
            with self.subTest(path=path, value=value):
                obj = self.story.model_dump()
                node = obj
                *parts,key = path.split('.')
                for part in parts:
                    node = node[int(part) if part.isdigit() else part]
                node[key] = value
                with self.assertRaises(ValidationError):
                    Story.model_validate(obj)

    def test_duplicate_keys(self):
        path = self.folder/'bad.json'
        path.write_text('{"id":1,"id":2}')
        with self.assertRaisesRegex(ValueError,'duplicate'):
            load_story(path)

    def test_identity_locked_wardrobe_editable(self):
        original = library.install(self.story, self.folder)
        self.story.cast['isha'].outfits['storm'].fabric = '8a3355'
        newer = library.install(self.story, self.folder)
        self.assertNotEqual(original, newer)
        self.assertTrue((original/'story.json').exists())
        self.story.cast['isha'].hair = 'bun'
        with self.assertRaisesRegex(ValueError,'identity changed'):
            library.install(self.story, self.folder)
        current,_,_ = library.current('borrowed-light','en')
        self.assertEqual(current.cast['isha'].hair,'bob')
        with self.assertRaises(ValueError):
            library.current('../bad','hi')

    def test_missing_media_and_integrity(self):
        obj = self.story.model_dump()
        obj['media']['wind'] = dict(kind='ambience',source='unit test',license='original',authorized=True)
        obj['episodes'][0]['ambience'] = 'wind'
        story = Story.model_validate(obj)
        with self.assertRaisesRegex(ValueError, 'missing'):
            library.install(story,self.folder)
        (self.folder/'assets').mkdir()
        save_pcm(self.folder/'assets/wind.wav', b'\x05\x00'*RATE)
        rev = library.install(story,self.folder)
        save_pcm(rev/'assets/wind.wav', b'\x09\x00'*RATE)
        with self.assertRaisesRegex(ValueError,'changed'):
            library.current(story.series_id,story.language)

    def test_selection_and_preview_boundary(self):
        self.assertEqual([len(s) for _,s in select(self.story,None,None,True)],[2,2,2])
        self.assertEqual([len(s) for _,s in select(self.story,None,None)],[10,8,8])
        _,chosen = next(select(self.story,1,'doubt,signal',True))
        self.assertEqual([s.id for s in chosen],['signal','doubt'])
        for ep,shots in [(4,None),(1,'bad'),(1,'doubt,doubt'),(None,'wait'),(1,'')]:
            with self.assertRaises(ValueError):
                list(select(self.story,ep,shots,True))

    @patch('studio.track.line_audio')
    def test_speech_frames_captions_and_overrun(self, audio):
        shot = self.story.episodes[0].shots[0]
        shot.dialogue[0].pause = .25
        audio.return_value = (bytes(2*RATE),dict(raw=[dict(start=.1,end=.95,value='D')],
                                                   source='test',sha256='example'))
        for fps in [10,24]:
            count,lines,pcm = schedule(self.story,shot,self.folder,{},fps)
            self.assertEqual(len(pcm),count*2*RATE//fps)
            self.assertTrue(any(sample(lines,'isha',.7)))
            self.assertFalse(any(sample(lines,'nalin',.7)))
            self.assertIn('0:00:00.25,0:00:01.25',export.captions('en',lines))
        shot.seconds = 1
        with self.assertRaisesRegex(ValueError,'1.250s'):
            schedule(self.story,shot,self.folder,{},24)

    @unittest.skipUnless(LOCAL,'requires FFmpeg and ffprobe')
    def test_illustration_import(self):
        obj = self.story.model_dump()
        obj['media']['sky'] = dict(kind='illustration',source='generated test',license='original',authorized=True)
        obj['locations']['tower'] = dict(setting='illustration',time='day',image='sky')
        story = Story.model_validate(obj)
        (self.folder/'assets').mkdir()
        path = self.folder/'assets/sky.png'
        subprocess.run(export.FF+['-f','lavfi','-i','color=0x6199cc:s=100x160',
                                 '-frames:v','1',str(path)],check=True)
        rev = library.install(story,self.folder)
        self.assertEqual((rev/'assets/sky.png').read_bytes(),path.read_bytes())
        if shutil.which(export.PYTHON) and subprocess.run(
                [export.PYTHON,'-c','import cv2,numpy'],capture_output=True).returncode==0:
            # Exercise a third character, a different hairstyle and a custom plate.
            actor = obj['cast']['isha'].copy()
            actor.update(name='Dev',hair='crop',accessories=['glasses'])
            obj['cast']['dev'] = actor
            shot = obj['episodes'][0]['shots'][0]
            shot.update(seconds=1,dialogue=[],transition='fade',camera='medium')
            shot['actors'][0].update(character='dev',action='wave')
            obj['locations']['tower']['weather'] = 'snow'
            library.install(Story.model_validate(obj),self.folder)
            loaded,root,media = library.current('borrowed-light','en')
            produce(loaded,root,media,1,'blackout','draft',True)
            [preview] = (root/'ep01/previews').glob('*.mp4')
            export.check(preview,1,10,10)
            self.assertFalse((root/'ep01/exports').exists())
        path.write_bytes(b'invalid')
        with self.assertRaisesRegex(ValueError,'PNG'):
            library.assets(story,self.folder)

    @unittest.skipUnless(LOCAL,'requires FFmpeg and ffprobe')
    def test_card_cache_and_audio_join(self):
        card = self.story.episodes[0].ending
        job = dict(scale=1,fps=10,frames=30)
        subtitles = export.captions('en',[],card)
        clip = export.video(self.folder,job,subtitles,card=True)
        with patch.object(subprocess,'run',wraps=subprocess.run) as run:
            self.assertEqual(export.video(self.folder,job,subtitles,card=True),clip)
            self.assertEqual(run.call_count,1)  # ffprobe only
        bed = self.folder/'bed.wav'
        save_pcm(bed, b'\x05\x00'*RATE)
        out = self.folder/'joined.mp4'
        export.assemble(out,[clip,clip],bytes(12*RATE),str(bed),1,10,60)
        export.check(out,1,10,60)
