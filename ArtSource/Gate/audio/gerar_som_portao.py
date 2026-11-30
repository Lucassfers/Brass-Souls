# Uso: python gerar_som_portao.py <saida.wav>
# Fonte base: "opening and closing of a squeaky door" de launemax, Freesound 250034, CC0 (fs-250034.ogg, prévia HQ).
# Monta o som do Portão da Colheita a partir de gravações reais do projeto, casado com AnguloDaAbertura (4,5 s).
import os, sys, numpy as np, soundfile as sf
from scipy.signal import resample, butter, sosfilt

S = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../Assets/").replace("\\", "/") + "Libraries/Soundbits_freeSFX_2025/Sounds/"
SR = 44100
OUT = sys.argv[1]
TOTAL = 6.0
mix = np.zeros((int(TOTAL * SR), 2))

def load(name, a, b):
    x, sr = sf.read(S + name, always_2d=True)
    return x[int(a * sr):int(b * sr)]

def vari(x, rate):  # varispeed: rate < 1 = mais grave e mais lento
    return resample(x, int(len(x) / rate), axis=0)

def fade(x, fi, fo):
    n = len(x); e = np.ones(n)
    i, o = int(fi * SR), int(fo * SR)
    if i: e[:i] = np.linspace(0, 1, i)
    if o: e[-o:] *= np.linspace(1, 0, o)
    return x * e[:, None]

def lp(x, hz):
    return sosfilt(butter(4, hz, 'low', fs=SR, output='sos'), x, axis=0)

def put(x, t, db):
    i = int(t * SR); x = x[:len(mix) - i]
    mix[i:i + len(x)] += x * 10 ** (db / 20)

FS = os.path.dirname(os.path.abspath(__file__)) + "/"
def loadfs(name, a, b):
    x, sr = sf.read(FS + name, always_2d=True)
    x = x[int(a * sr):int(b * sr)]
    if x.shape[1] == 1: x = np.repeat(x, 2, axis=1)
    return resample(x, int(len(x) * SR / sr), axis=0) if sr != SR else x

# base: porta pesada de porão rangendo devagar (launemax, Freesound 250034, CC0), um pouco mais grave
base = loadfs("fs-250034.ogg", 1.5, 6.4)
base = base / np.max(np.abs(base))
base = fade(lp(vari(base, 0.78), 3500), 0.1, 1.2)
put(base[:int(4.6 * SR)], 0.35, -2)
# 1,6-2,5 s: esforço lento, ferro forçado por baixo (tapa o respiro da gravação base)
put(fade(lp(vari(load("ucns_metal_creak_08.wav", 0.01, 1.64), 0.8), 2500), 0.25, 0.4), 1.55, -9)
# 1,0 s: a ferrugem escorrega
put(fade(lp(vari(load("crs-e53_handling_crs-e53-door_ext_06.wav", 0.0, 0.5), 0.8), 3000), 0, 0.15), 0.99, -4)
# 2,95 s: o tranco
put(fade(lp(vari(load("cs-d_wood_crash_designed_037.wav", 0.0, 0.3), 0.85), 4000), 0, 0.12), 2.92, 0)
# corpo grave por baixo do embalo
put(fade(lp(vari(load("cs-d_wood_crash_designed_037.wav", 0.3, 4.0), 0.8), 250), 0.3, 1.0), 3.0, -12)

# reverberação curta de túnel de pedra: ecos densos amortecidos
wet = np.zeros_like(mix)
for k, (d, g) in enumerate([(0.043, .35), (0.071, .3), (0.109, .25), (0.157, .2), (0.211, .15), (0.29, .1)]):
    i = int(d * SR); wet[i:] += lp(mix, 3000)[:-i] * g
mix = mix + wet * 0.6
mix = fade(mix, 0, 0.4)
mix *= 10 ** (-3 / 20) / np.max(np.abs(mix))  # pico em -3 dBFS
sf.write(OUT, mix.astype(np.float32), SR, subtype='PCM_16')
print("ok", OUT)
