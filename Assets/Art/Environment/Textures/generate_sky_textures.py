"""Gera os mapas tileáveis do céu estilizado do Brass Souls.

Uso: python Assets/Art/Environment/Textures/generate_sky_textures.py
Requer Python 3 com numpy e Pillow. Edite este script, nunca os PNGs.
As noises são dados lineares; na Unity, importe sem sRGB e com Repeat.
"""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).parent / "Sky"
SIZE = 512
SEED = 7319


def normalize(values):
    """Normaliza o contraste completo para 0..1."""
    return (values - values.min()) / max(float(np.ptp(values)), 1e-8)


def value_noise(cells, rng):
    """Interpola uma grade periódica com curva quintic (continuidade nas emendas)."""
    grid = rng.random((cells, cells)).astype(np.float32)
    axis = np.arange(SIZE, dtype=np.float32) * cells / SIZE
    index = np.floor(axis).astype(np.int32)
    fraction = axis - index
    weight = fraction ** 3 * (fraction * (fraction * 6 - 15) + 10)
    left, right = index % cells, (index + 1) % cells
    top = grid[left[:, None], left[None, :]] * (1 - weight[None, :])
    top += grid[left[:, None], right[None, :]] * weight[None, :]
    bottom = grid[right[:, None], left[None, :]] * (1 - weight[None, :])
    bottom += grid[right[:, None], right[None, :]] * weight[None, :]
    return top * (1 - weight[:, None]) + bottom * weight[:, None]


def fbm(cells, octaves, persistence, seed):
    """fBm de value noise; cada oitava tem período inteiro de uma textura."""
    rng = np.random.default_rng(seed)
    noise = np.zeros((SIZE, SIZE), np.float32)
    for octave in range(octaves):
        noise += value_noise(cells * 2 ** octave, rng) * persistence ** octave
    return normalize(noise)


def cellular(cells, seed):
    """Worley invertido periódico, com um ponto sorteado por célula."""
    rng = np.random.default_rng(seed)
    px, py = rng.random((2, cells, cells)).astype(np.float32)
    y, x = np.mgrid[:SIZE, :SIZE].astype(np.float32) * cells / SIZE
    cx, cy = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    nearest = np.full((SIZE, SIZE), np.inf, np.float32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ix, iy = (cx + dx) % cells, (cy + dy) % cells
            distance = (x - cx - dx - px[iy, ix]) ** 2
            distance += (y - cy - dy - py[iy, ix]) ** 2
            nearest = np.minimum(nearest, distance)
    noise = normalize(1 - np.sqrt(nearest))
    # Suavização periódica: roll preserva a continuidade também nas bordas.
    for _ in range(5):
        noise = (noise * 4 + np.roll(noise, 1, 0) + np.roll(noise, -1, 0)
                 + np.roll(noise, 1, 1) + np.roll(noise, -1, 1)) / 8
    return normalize(noise)


def save(name, values):
    image = Image.fromarray(np.round(np.clip(values, 0, 1) * 255).astype(np.uint8))
    image.save(OUT / f"{name}.png")
    print(f"  {name}.png ({image.width} x {image.height})")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    print("Gerando texturas em", OUT)
    save("Sky_BaseNoise", fbm(16, 4, 0.5, SEED))
    # Menos células e menos detalhe fino: silhuetas largas e arredondadas.
    save("Sky_CloudNoise", fbm(8, 5, 0.32, SEED + 1))
    save("Sky_SecNoise", cellular(12, SEED + 2))
    rng = np.random.default_rng(SEED + 3)
    stars = np.zeros((1024, 1024), np.float32)
    for _ in range(1500):
        x, y = rng.integers(0, 1024, 2)
        side = int(rng.choice([1, 2], p=[0.8, 0.2]))
        brightness = rng.uniform(0.35, 1)
        rows = (y + np.arange(side)) % 1024
        cols = (x + np.arange(side)) % 1024
        stars[np.ix_(rows, cols)] = brightness
    save("Sky_Stars", stars)


if __name__ == "__main__":
    main()
