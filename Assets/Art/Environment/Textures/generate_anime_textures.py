"""Anime ground studies, 8 m tiles at 64 px/m (512 square).

Run with the same Python/numpy/Pillow environment as generate_environment_textures.py.
Periodic broad paint washes, three nearby colors, sparse hand-painted details.
Only the four Anime PNG outputs are written; the existing generator is untouched.
"""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent
SIZE = 512
METERS = 8
PPM = 64


def smoothstep(lo, hi, value):
    t = np.clip((value - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)


def washes(seed):
    """Only 1-2 cycles per 8 m: broad, smooth, seamless 3-8 m marks."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[:SIZE, :SIZE] / SIZE * (2 * np.pi)
    field = np.zeros((SIZE, SIZE), dtype=np.float32)
    for kx, ky, weight in [(1, 0, 1), (0, 1, .8), (1, 1, .55), (2, 0, .25), (0, 2, .22)]:
        field += weight * np.sin(kx*x + ky*y + rng.uniform(0, 2*np.pi))
    return np.clip(.5 + field / 6, 0, 1)


def dab(canvas, cx, cy, rx, ry, color, opacity=.8):
    """Soft elliptical brush mark; toroidal coordinates wrap details at tile edges."""
    y, x = np.mgrid[:SIZE, :SIZE]
    dx = (x - cx + SIZE/2) % SIZE - SIZE/2
    dy = (y - cy + SIZE/2) % SIZE - SIZE/2
    d = (dx/rx)**2 + (dy/ry)**2
    alpha = (1-smoothstep(.25, 1, d)) * opacity
    canvas[:] = canvas * (1-alpha[..., None]) + np.asarray(color) * alpha[..., None]


def generate(kind, seed):
    field = washes(seed)
    grass = kind == "Grass"
    # Subdued variations in value keep the 3D grass and tree silhouettes readable.
    palette = np.array([[86, 123, 52], [98, 135, 59], [111, 146, 68]] if grass else
                       [[123, 94, 67], [134, 105, 77], [145, 116, 88]], dtype=np.float32)
    a = smoothstep(.28, .52, field)[..., None]
    b = smoothstep(.53, .77, field)[..., None]
    pixels = palette[0]*(1-a) + palette[1]*a
    pixels = pixels*(1-b) + palette[2]*b
    rng = np.random.default_rng(seed+100)
    if grass:
        # Six tiny flowers per 64 m2; no all-over stippling or faceted camouflage.
        for _ in range(6):
            cx, cy = rng.uniform(0, SIZE, 2)
            dab(pixels, cx+1, cy+2, 2.5, 4, [75, 120, 51], .6)
            for dx, dy in [(-1.5, 0), (1.5, 0), (0, -1.5), (0, 1.5)]:
                dab(pixels, cx+dx, cy+dy, 1.5, 1.6, [213, 215, 153], .72)
            dab(pixels, cx, cy, 1.0, 1.0, [226, 181, 74], .75)
    else:
        for _ in range(12):
            cx, cy = rng.uniform(0, SIZE, 2)
            rx, ry = rng.uniform(1.5, 3.5, 2)
            dab(pixels, cx, cy+1, rx+1, ry+1, [112, 91, 72], .35)
            dab(pixels, cx, cy, rx, ry, [155, 143, 119], .65)
            dab(pixels, cx-.6, cy-.7, rx*.65, ry*.6, [174, 161, 134], .45)
    albedo = np.uint8(np.clip(np.rint(pixels), 0, 255))
    Image.fromarray(albedo).save(OUT / f"{kind}_Anime_Albedo.png")
    # Almost flat normals: gentle broad relief, no noisy microstructure.
    dx = (np.roll(field, -1, axis=1)-np.roll(field, 1, axis=1)) * .20
    dy = (np.roll(field, -1, axis=0)-np.roll(field, 1, axis=0)) * .20
    n = np.stack((-dx, -dy, np.ones_like(field)), axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    normal = np.uint8(np.clip(np.rint((n*.5+.5)*255), 0, 255))
    Image.fromarray(normal).save(OUT / f"{kind}_Anime_Normal.png")
    # Opposite edges are adjacent samples of the same periodic field, not clamped borders.
    seam = max(np.abs(albedo[:, 0].astype(float)-albedo[:, -1]).mean(),
               np.abs(albedo[0].astype(float)-albedo[-1]).mean())
    assert albedo.shape == (METERS*PPM, METERS*PPM, 3)
    assert seam < 3, f"Unexpected seam: {seam}"
    print(f"{kind}: {SIZE}x{SIZE}, 8 m, seam mean {seam:.3f}/255")


if __name__ == "__main__":
    generate("Grass", 174)
    generate("Soil", 381)
