"""Gera um clique curto para a apresentação das letras da história."""

import argparse
from pathlib import Path

import numpy as np
from scipy import signal
import soundfile as sf


SAMPLE_RATE = 44100
DURATION = 0.06

BANDS = ((60, 250), (250, 500), (500, 2000), (2000, 6000), (6000, 12000))
TARGET_DB = np.array([-6., -9., -6., -6., -10.])
MAX_ATTEMPTS = 10
TOLERANCE_DB = 4.0


def medir(audio):
    """FFT sem janela: energia por banda e pico/mediana de amplitude, excluindo DC."""
    spectrum = np.abs(np.fft.rfft(audio))
    frequencies = np.fft.rfftfreq(len(audio), 1 / SAMPLE_RATE)
    energy = np.array([
        np.sum(spectrum[(frequencies >= low) & (frequencies < high)] ** 2)
        for low, high in BANDS
    ])
    relative = 10 * np.log10(np.maximum(energy, 1e-30) / energy.max())
    audible = spectrum[1:]
    tonality = 20 * np.log10(audible.max() / max(np.median(audible), 1e-15))
    return relative, tonality


def pcm16(audio):
    # Arredondar explicitamente permite avaliar exatamente o PCM que será salvo.
    return np.rint(audio * 32768).clip(-32768, 32767).astype(np.int16)


def gerar_tique():
    rng = np.random.default_rng(1903)
    count = round(SAMPLE_RATE * DURATION)
    time = np.arange(count) / SAMPLE_RATE
    # Ataque de 9 ms e decaimento curto, sem cauda ressonante.
    envelope = np.minimum(time / 0.009, 1) ** 2
    envelope *= np.exp(-np.maximum(time - 0.009, 0) / 0.007)
    offset = round(0.032 * SAMPLE_RATE)
    return_time = time[:count - offset]
    return_envelope = (return_time / 0.002) * np.exp(1 - return_time / 0.002)

    layers = []
    for index, (low, high) in enumerate(BANDS):
        # Filtros largos (Q <= 1.42), excitados por ruído independente.
        if index == 0:
            sos = signal.butter(2, 400, fs=SAMPLE_RATE, output="sos")
        else:
            center = np.sqrt(low * high)
            q = center / (high - low)
            b, a = signal.iirpeak(center, q, fs=SAMPLE_RATE)
            sos = signal.tf2sos(b, a)
        noise = signal.sosfilt(sos, rng.standard_normal(count))
        layer = noise * envelope
        if index == 0:
            # Toc de plástico/madeira: ruído grave com decaimento de 8 ms.
            layer *= np.exp(-np.maximum(time - 0.009, 0) / 0.008)
        else:
            return_noise = signal.sosfilt(sos, rng.standard_normal(count - offset))
            layer[offset:] += 0.10 * return_noise * return_envelope
        layers.append(layer / np.sqrt(np.mean(layer ** 2)))

    layers = np.array(layers)
    fade = np.ones(count)
    fade_count = round(0.005 * SAMPLE_RATE)
    fade[-fade_count:] = np.linspace(1, 0, fade_count)
    correction = np.sin(np.pi * np.arange(count) / (count - 1)) ** 2 * fade
    # A banda mais forte é 0 dB por definição; preservar as proporções dos alvos.
    target = TARGET_DB - TARGET_DB.max()
    gains = 10 ** (target / 20)
    print("Alvos normalizados pela banda mais forte: 0, -3, 0, 0, -4 dB")
    for attempt in range(1, MAX_ATTEMPTS + 1):
        audio = (gains @ layers) * fade
        audio -= correction * (audio.sum() / correction.sum())
        audio *= 10 ** (-23 / 20) / np.max(np.abs(audio))
        samples = pcm16(audio)
        relative, tonality = medir(samples.astype(np.float64) / 32768)
        print(f"Tentativa {attempt}/{MAX_ATTEMPTS}:")
        for (low, high), measured, desired in zip(BANDS, relative, target):
            print(f"  {low}-{high} Hz: {measured:+.2f} dB (alvo {desired:+.2f} dB)")
        print(f"  Tonalidade (pico/mediana): {tonality:.2f} dB")
        if np.all(np.abs(relative - target) <= TOLERANCE_DB) and tonality <= 35:
            return samples
        # Ajusta ganhos de amplitude a partir dos erros de energia em dB.
        gains *= 10 ** (np.clip(target - relative, -8, 8) / 20)
        gains /= gains.max()
    raise RuntimeError("As metas espectrais não convergiram em 10 tentativas; WAV preservado.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("saida", type=Path, help="Caminho do arquivo WAV de saída")
    args = parser.parse_args()
    audio = gerar_tique()
    args.saida.parent.mkdir(parents=True, exist_ok=True)
    sf.write(args.saida, audio, SAMPLE_RATE, subtype="PCM_16")

    audio, sample_rate = sf.read(args.saida)
    spectrum = np.abs(np.fft.rfft(audio))
    frequencies = np.fft.rfftfreq(len(audio), 1 / sample_rate)
    centroid = np.dot(frequencies, spectrum) / spectrum.sum()
    peak = 20 * np.log10(np.max(np.abs(audio)))
    print(f"Duração: {len(audio) / sample_rate:.3f} s")
    print(f"Pico: {peak:.2f} dBFS")
    print(f"Formato: mono, {sample_rate} Hz, PCM de 16 bits")
    print(f"Ataque: 9 ms; instante do pico: {np.argmax(np.abs(audio)) / sample_rate * 1000:.2f} ms")
    print(f"Centróide espectral: {centroid:.0f} Hz")


if __name__ == "__main__":
    main()
