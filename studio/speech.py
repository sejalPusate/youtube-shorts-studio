"""Single-process CPU synthesis. No network calls or implicit downloads."""
import ctypes as c
from functools import lru_cache
from hashlib import sha256
import re
from threading import Lock

from .registry import MODEL, VOICES

LOCK = Lock()
CALLBACK = c.CFUNCTYPE(c.c_int, c.c_void_p, c.c_int, c.c_void_p)
# KittenML Nano 0.8 vocabulary, indexed in model order.
SYMBOLS = ('$;:,.!?¡¿—…"«»"" ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz'
           "ɑɐɒæɓʙβɔɕçɗɖðʤəɘɚɛɜɝɞɟʄɡɠɢʛɦɧħɥʜɨɪʝɭɬɫɮʟɱɯɰŋɳɲɴøɵɸθœɶʘɹɺɾɻʀʁɽʂʃʈʧʉʊʋⱱʌɣɤʍχʎʏʑʐʒʔʡʕʢǀǁǂǃˈˌːˑʼʴʰʱʲʷˠˤ˞↓↑→↗↘'̩'ᵻ")
IDS = {char: i for i, char in enumerate(SYMBOLS)}


@lru_cache
def engine():
    import espeakng_loader as loader
    dll = c.CDLL(loader.get_library_path())
    dll.espeak_Initialize.argtypes = [c.c_int, c.c_int, c.c_char_p, c.c_int]
    rate = dll.espeak_Initialize(2, 0, loader.get_data_path().encode(), 0x8000)
    if rate <= 0:
        raise RuntimeError('eSpeak NG data unavailable')
    dll.espeak_TextToPhonemes.restype = c.c_char_p
    dll.espeak_SetSynthCallback.restype = None
    return dll, rate


def hindi(dll, text, speed):
    pcm = bytearray()

    @CALLBACK
    def collect(samples, count, events):
        if samples and count:
            pcm.extend(c.string_at(samples, count * 2))
        return 0

    raw = text.encode('utf8')
    dll.espeak_SetSynthCallback(collect)
    try:
        if dll.espeak_SetParameter(1, round(148 * speed), 0):
            raise RuntimeError('eSpeak NG rate error')
        if dll.espeak_Synth(raw, c.c_size_t(len(raw)+1), 0, 1, 0, 1, None, None):
            raise RuntimeError('Hindi synthesis failed')
    finally:
        dll.espeak_SetSynthCallback(None)
    return bytes(pcm)


@lru_cache
def kitten():
    import numpy as np
    import onnxruntime as ort
    for filename, digest in [
        ('kitten_tts_nano_v0_8.onnx','f7b0afcbee92870b32b8e0276d855b954dc25470c9f051b376ac7eee537c76fc'),
        ('voices.npz','8aa7cee235abb0739cb51e6559685f65a4dacd95568833d05699b1633f519b3f')
    ]:
        if sha256((MODEL / filename).read_bytes()).hexdigest() != digest:
            raise ValueError(f'Incorrect Kitten 0.8 model file: {filename}')
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(str(MODEL / 'kitten_tts_nano_v0_8.onnx'), opts,
                                   providers=['CPUExecutionProvider'])
    return session, np.load(MODEL / 'voices.npz', allow_pickle=False)


def english(dll, text, voice, speed):
    import numpy as np
    session, voices = kitten()
    pieces = []
    for part in re.split(r'([.,!?;:])', text):
        if not part.strip():
            continue
        if part in '.,!?;:':
            pieces.append(part)
            continue
        ptr = c.c_char_p(part.strip().encode())
        while ptr.value:
            ipa = dll.espeak_TextToPhonemes(c.byref(ptr), 1, 2)
            if not ipa:
                raise ValueError('Could not phonemize English line')
            pieces.extend(re.findall(r'\w+|[^\w\s]', ipa.decode()))
    tokens = [0, *(IDS[x] for x in ' '.join(pieces) if x in IDS), 10, 0]
    if not 3 < len(tokens) <= 400:
        raise ValueError('Use a shorter spoken phrase with readable English text')
    style = voices[voice]
    index = min(len(text), len(style)-1)
    samples = session.run(None, {'input_ids': np.array([tokens], dtype=np.int64),
                                 'style': style[index:index+1],
                                 'speed': np.array([speed*.8], dtype=np.float32)})[0].ravel()
    if not np.isfinite(samples).all():
        raise ValueError('Invalid audio samples')
    return (np.clip(samples,-1,1)*32767).astype('<i2').tobytes()


def synthesize(text: str, voice: str, speed: float) -> tuple[int, bytes]:
    if voice not in VOICES or not .65 <= speed <= 1.5:
        raise ValueError('Select a registered voice and speed between 0.65 and 1.5')
    if not text.strip() or '\x00' in text or len(text)>250:
        raise ValueError('Use 1–250 characters per dialogue line')
    hi = voice.startswith('hi_')
    if not hi and re.search('[\u0900-\u097f]', text):
        raise ValueError('Use Hindi voices for Devanagari')
    with LOCK:
        dll, rate = engine()
        selected = VOICES[voice]
        if dll.espeak_SetVoiceByName(selected.encode() if hi else b'en-us'):
            raise ValueError(f'Voice unavailable: {voice}')
        if hi:
            return rate, hindi(dll, text, speed)
        return 24000, english(dll, text, selected, speed)

