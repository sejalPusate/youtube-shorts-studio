"""Pure cue sampling for the three articulation keys shared by both rigs."""
SHAPES = ('AA','EE','O')
# X is rest, A the closed consonants. Teeth and tongue poses are approximations.
WEIGHTS = {
    'X': (0,0,0), 'A': (0,0,0), 'B': (0,.51,0), 'C': (.45,.5,0),
    'D': (1,0,0), 'E': (.31,0,.66), 'F': (0,0,.86),
    'G': (0,.27,0), 'H': (.34,.33,0),
}


def sample(lines: list, speaker: str, time: float) -> tuple[float,...]:
    """Blend adjacent cues over 80 ms. Never cross a speaker's WAV boundary."""
    for line in lines:
        t = time - line['start']
        if speaker != line['speaker'] or not 0 <= t < line['duration']:
            continue
        weights = [0.,0.,0.]
        for cue in line['cues']:
            width = min(t+.04,cue['end']) - max(t-.04,cue['start'])
            if width > 0:
                for i,value in enumerate(WEIGHTS[cue['value']]):
                    weights[i] += value * width/.08
        return tuple(weights)
    return WEIGHTS['X']

