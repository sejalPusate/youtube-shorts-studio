"""Regression checks for the constrained episode edit."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from studio.__main__ import load
from studio.episode import conform, SCRIPT, RATE
from studio.lipsync import save_pcm
from studio.voice import read_pcm
from studio.visemes import sample


class EpisodeTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.output = self.folder/'out'
        rows = []
        for shot in load(SCRIPT).shots:
            for line in shot.dialogue:
                path = self.folder/(line.id+'.wav')
                save_pcm(path,bytes((15,0))*RATE)
                rows.append(dict(line=line.id, speaker=line.speaker, text=line.text,
                                 duration=1, language='en',start=0,
                                 sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                 cues=[dict(start=.2,end=.75,value='D')]))
        (self.folder/'manifest.json').write_text(json.dumps(rows))
        (self.folder/'timeline.json').write_text(json.dumps(dict(take=str(self.folder),lines=rows)))

    def test_cut(self):
        data = conform(self.folder,self.output)
        self.assertEqual(data['cuts'],[[1,'wide'],[51,'close_left'],[101,'close_right'],[151,'two_shot']])
        self.assertEqual([c['asset_id'] for c in data['package']['cast']],['mira_adult','tavi_adult'])
        self.assertEqual(data['package']['ending']['cta'],'Subscribe for Part 2')
        rate,channels,pcm = read_pcm(self.output/'speech.wav')
        self.assertEqual(len(pcm),24*rate*channels*2)
        for line,other in zip(data['lines'],['tavi','mira']):
            time = line['start']+.4
            self.assertTrue(any(pcm[round(time*rate)*2:round(time*rate)*2+2]))
            self.assertTrue(line['caption'][0] < time < line['caption'][1])
            self.assertFalse(any(sample(data['lines'],other,time)))
            self.assertTrue(any(sample(data['lines'],line['speaker'],time)))
        self.assertFalse(any(pcm[15*rate*2:]))

    def test_reject_changed_recording(self):
        save_pcm(self.folder/'l1.wav',bytes((17,0))*RATE)
        with self.assertRaisesRegex(ValueError,'mismatch'):
            conform(self.folder,self.output)

