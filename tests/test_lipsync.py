import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from studio.lipsync import compile_take, correct, save_pcm
from studio.visemes import sample, WEIGHTS
from studio.voice import read_pcm


class CueTests(unittest.TestCase):
    def setUp(self):
        self.cues = [dict(start=0,end=.2,value='X'), dict(start=.2,end=.4,value='D'),
                     dict(start=.4,end=.6,value='F'), dict(start=.6,end=.9,value='A')]

    def test_shapes_and_interpolation(self):
        self.assertEqual(set(WEIGHTS), set('ABCDEFGHX'))
        line = dict(speaker='mira', start=1, duration=.9, cues=self.cues)
        for time in (0, .95, 1.1, 1.7, 2):
            self.assertFalse(any(sample([line],'mira',time)))
        self.assertFalse(any(sample([line],'tavi',1.3)))
        self.assertAlmostEqual(sample([line],'mira',1.3)[0],1)
        aa,ee,o = sample([line],'mira',1.4)
        self.assertAlmostEqual(aa,.5)
        self.assertAlmostEqual(o,.43)
        self.assertEqual(ee,0)

    def test_manual_boundaries(self):
        shifted = correct(self.cues,{'offset_ms':-50},.9)
        self.assertAlmostEqual(shifted[1]['start'],.15)
        self.assertEqual(shifted[0]['start'],0)
        self.assertEqual(self.cues[1]['start'],.2)
        self.assertEqual(correct(self.cues,{'cues':self.cues[1:2]},.9),self.cues[1:2])
        for edit in [{'offset_ms':True},{'offset_ms':999},{'speed':1},
                     {'cues':self.cues[::-1]},{'cues':[]},
                     {'cues':[dict(start=.2,end=.3,value='Z')]}]:
            with self.assertRaises(ValueError):
                correct(self.cues,edit,.9)

    def test_assembly_and_rejections(self):
        with tempfile.TemporaryDirectory() as tmp, patch('studio.lipsync.DATA',Path(tmp)):
            take = Path(tmp)
            pcm = bytes((4,0))*24000
            rows = []
            for name in ['mira','tavi']:
                path = take/(name+'.wav')
                save_pcm(path,pcm)
                rows.append(dict(line=name,file=path.name,language='en',speaker=name,
                                 sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
            manifest = take/'manifest.json'
            manifest.write_text(json.dumps(rows))
            with patch('studio.lipsync.analyze',return_value=(pcm,self.cues)):
                out = compile_take(take,{'tavi':{'offset_ms':20}},3)
                self.assertEqual(read_pcm(out/'dialogue.wav')[2],pcm+bytes(7680)+pcm+bytes(40320))
                lines = json.loads((out/'timeline.json').read_text())['lines']
                self.assertAlmostEqual(lines[1]['start'],1.16)
                self.assertAlmostEqual(lines[1]['cues'][1]['start'],.22)
                with self.assertRaisesRegex(ValueError,'exceeds'):
                    compile_take(take,{},2)
            with self.assertRaises(ValueError):
                compile_take(take,{'typo':{}})
            (take/'mira.wav').write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError,'changed'):
                compile_take(take,{})
            rows[0]['line'] = '../escape'
            manifest.write_text(json.dumps(rows))
            with self.assertRaises(ValueError):
                compile_take(take,{})

