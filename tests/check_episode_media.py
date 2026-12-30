"""Inspect the finished episode and compare AAC timing to the isolated PCM lines."""
import json
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np

out = Path(sys.argv[1])
bin_dir = Path(sys.argv[2])
mp4 = out/'The-Folded-Promise.mp4'
info = json.loads(subprocess.check_output([
    bin_dir/'ffprobe.exe','-v','error','-count_frames','-show_streams','-show_format',
    '-of','json',mp4]))
video, audio = info['streams']
print('Duration',info['format']['duration'],'bytes',mp4.stat().st_size)
assert float(info['format']['duration']) == 24
assert all(float(s['start_time'])==0 and float(s['duration'])==24 for s in (video,audio))
assert (video['width'],video['height'],video['nb_read_frames'],video['avg_frame_rate'],
        video['codec_name']) == (270,480,'240','10/1','h264')
assert (audio['codec_name'],audio['channels'],audio['sample_rate']) == ('aac',2,'24000')
rate = 24000
decoded = np.frombuffer(subprocess.check_output([
    bin_dir/'ffmpeg.exe','-v','error','-i',mp4,'-ac','1','-f','f32le','pipe:1']),'<f4')
assert len(decoded)>=24*rate and np.max(np.abs(decoded)) < 1
edit = json.loads((out/'edit.json').read_text())
take = Path(json.loads((Path(edit['sync'])/'timeline.json').read_text())['take'])
for line in edit['lines']:
    with wave.open(str(take/(line['line']+'.wav')),'rb') as src:
        ref = np.frombuffer(src.readframes(src.getnframes()),'<i2').astype(float)/32768
    start = round(line['start']*rate)
    window = rate//4
    test = decoded[start-window:start+len(ref)+window]
    n = 1 << (len(ref)+len(test)).bit_length()
    corr = np.fft.irfft(np.fft.rfft(test,n)*np.fft.rfft(ref[::-1],n),n)
    offset = int(corr.argmax())-len(ref)+1
    delay = (offset-window)/rate
    similarity = np.corrcoef(ref,test[offset:offset+len(ref)])[0,1]
    print(line['speaker'], 'audio delay ms',delay*1000,'correlation',round(similarity,4))
    assert abs(delay)<.05 and similarity>.95
    energies = np.mean(ref[:len(ref)//2400*2400].reshape(-1,2400)**2,axis=1)
    active = np.flatnonzero(energies>1e-4)/10+line['start']
    assert line['caption'][0]<=active.min()+.1 and line['caption'][1]>=active.max()
print('PASS 240 frames, synchronized English lines and captions')

