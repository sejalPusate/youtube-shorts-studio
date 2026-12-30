import json
from pathlib import Path
import tempfile
import unittest
import wave

from studio.__main__ import load
from studio.registry import REGISTRY
from studio.voice import generate, read_pcm, assignments
from studio.speech import synthesize


class VoiceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = load('projects/rain-letters/ep01/script.json')

    def test_import_and_timing(self):
        path = self.root/'take.wav'
        with wave.open(str(path),'wb') as output:
            output.setparams((2,2,8000,0,'NONE','NONE'))
            output.writeframes(b'\x11\x00'*8000)
        picks = {'l1':path, 'l2':path}
        out = generate(self.plan,self.root,{},picks,1.3)
        row = json.loads((out/'manifest.json').read_text())[0]
        self.assertEqual(row['seconds'],.5)
        self.assertEqual(row['engine'],'import')
        self.assertEqual(read_pcm(out/'l1.wav'),read_pcm(path))
        self.assertNotEqual(out,generate(self.plan,self.root,{},picks,1))

    def test_import_rejections(self):
        path = self.root/'take.wav'
        path.write_bytes(b'broken')
        with self.assertRaises(ValueError):
            read_pcm(path)
        with wave.open(str(path),'wb') as output:
            output.setparams((1,2,8000,0,'NONE','NONE'))
            output.writeframes(b'\x01\x00'*48000)
        with self.assertRaisesRegex(ValueError,'exceeds'):
            generate(self.plan,self.root,{},dict(l1=path,l2=path),1)
        self.assertFalse(list(self.root.rglob('manifest.json')))

    def test_invalid_options(self):
        for voices,imports,speed in [({'mira':'hi_mira'},{},1),({'new':'en_tavi'},{},1),
                                     ({},{'l0':self.root},1),({},{},.1),({},{},float('nan'))]:
            with self.assertRaises(ValueError):
                generate(self.plan,self.root,voices,imports,speed)
        with self.assertRaises(ValueError):
            assignments(['mira=en_mira','mira=en_tavi'])
        with self.assertRaises(ValueError):
            synthesize('test','fr_mira',1)

    @unittest.skipUnless(all(v=='available' for v in REGISTRY['voice'].values()),'local voices missing')
    def test_local_profiles(self):
        for lang, text in [('hi','मैंने वादा किया था।'),('en','You came back.')]:
            rate,slow = synthesize(text,lang+'_mira',.85)
            _,fast = synthesize(text,lang+'_mira',1.2)
            _,other = synthesize(text,lang+'_tavi',.85)
            self.assertTrue(any(fast) and any(other))
            self.assertNotEqual(slow,other)
            self.assertGreater(len(slow),len(fast))
            self.assertIn(rate,(22050,24000))
        out = generate(self.plan,self.root,{'mira':'en_tavi'},{},1)
        row = json.loads((out/'manifest.json').read_text())[0]
        self.assertEqual(row['profile'],'expr-voice-2-m')

