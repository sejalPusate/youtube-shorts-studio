"""Original non-musical rain, shelter taps, street wash and paper foley."""
import sys
from pathlib import Path
import wave
import numpy as np
from .voice import read_pcm


def mix(out: Path):
    rate,channels,pcm = read_pcm(out/'speech.wav')
    speech = np.frombuffer(pcm,dtype='<i2').astype(float)/32768
    if (rate,channels,len(speech)) != (24000,1,576000):
        raise ValueError('Expected a 24s mono dialogue stem')
    rng = np.random.default_rng(1408)
    t = np.arange(len(speech))/rate
    freq = np.fft.rfftfreq(len(t),1/rate)

    def noise(low,high):
        spectrum = np.fft.rfft(rng.standard_normal(len(t)))
        spectrum *= (1-np.exp(-(freq/low)**2))*np.exp(-(freq/high)**2)
        signal = np.fft.irfft(spectrum)
        return signal / signal.std()

    def pulse(at,width):
        return np.exp(-((t-at)/width)**2)

    # Correlated distant street noise and two passing vehicles on the wet road.
    road = noise(42,175)*.006
    wash = noise(180,1350)
    bed = noise(230,3300)*.012 + road
    wind = .96+.11*np.sin(1.32*t)+.09*np.sin(2.43*t)
    duck = 1-.45*(pulse(7,1.7)+pulse(12.2,1.55))
    fade = np.clip(t/.38,0,1)*np.clip((24-t)/1.25,0,1)
    stereo = []
    for side in (-1,1):
        rain = bed + noise(1700,6500)*.005 + noise(340,2100)*.006
        # Damped tiny impacts on the shelter and street.
        for _ in range(1350):
            i = rng.integers(0,len(t)-1200)
            u = t[:1200]
            pitch = rng.uniform(360,2700)
            tap = np.sin(2*np.pi*pitch*u*(1+u*5)) * np.exp(-u*rng.uniform(95,310))
            rain[i:i+1200] += rng.uniform(.009,.058)*tap
        traffic = (wash*.014+road*1.5)*(pulse(2.4+.55*side,1.8)+.7*pulse(15-.47*side,1.6))
        paper = noise(690,4700)*(.016*pulse(16.65,.09)+.012*pulse(17.13,.19))
        ambience = (rain*wind+traffic+paper)*duck*fade
        stereo.append(ambience + speech*1.19)
    audio = np.column_stack(stereo)
    peak = np.max(np.abs(audio))
    if peak >= .97:
        raise ValueError(f'Mix needs more headroom: {peak}')
    with wave.open(str(out/'mix.wav'),'wb') as dest:
        dest.setparams((2,2,rate,0,'NONE','NONE'))
        dest.writeframes(np.rint(audio*32767).astype('<i2').tobytes())
    print(f'24s stereo mix, peak {20*np.log10(peak):.1f} dBFS')


if __name__ == '__main__':
    mix(Path(sys.argv[1]))

