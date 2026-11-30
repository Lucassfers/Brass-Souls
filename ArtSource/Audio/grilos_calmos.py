# Uso: python grilos_calmos.py <entrada.wav> <saida.wav>
# Versão calma do loop de grilos: amacia os pulsos agudos do cricrilar (compressão só acima de 3 kHz),
# tira um pouco do brilho, mantendo o loop sem emenda (processa 3 cópias e fica com a do meio).
import sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfiltfilt, sosfilt

x, sr = sf.read(sys.argv[1], always_2d=True)
n = len(x)
t = np.concatenate([x, x, x])

sos_lo = butter(4, 3000, 'low', fs=sr, output='sos')
lo = sosfiltfilt(sos_lo, t, axis=0)
hi = t - lo                                   # divisão complementar: lo + hi = original

# compressor da banda aguda: envelope com ataque 5 ms / soltura 200 ms, razão 3:1 acima do nível médio
env = np.abs(hi).max(axis=1)
a, r = np.exp(-1 / (0.005 * sr)), np.exp(-1 / (0.2 * sr))
e = np.empty_like(env); v = 0.0
for i, s in enumerate(env):
    v = a * v + (1 - a) * s if s > v else r * v + (1 - r) * s
    e[i] = v
thr = np.median(e)
gain = np.where(e > thr, (thr / np.maximum(e, 1e-9)) ** (1 - 1 / 3), 1.0)
hi = hi * gain[:, None] * 10 ** (-3 / 20)     # e -3 dB de brilho

y = (lo + hi)[n:2 * n]
# o nível final fica no volumeAmbiente da BibliotecaDeSons
sf.write(sys.argv[2], y.astype(np.float32), sr, subtype='PCM_16')
print("ok", sys.argv[2], "pico", 20 * np.log10(np.abs(y).max()))
