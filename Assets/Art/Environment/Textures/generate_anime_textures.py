"""Anime ground studies, 8 m tiles at 64 px/m (512 square).

Run with the same Python/numpy/Pillow environment as generate_environment_textures.py.
Periodic broad paint washes, three nearby colors, sparse hand-painted details.
Only the eight Anime A/B PNG outputs are written.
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


def generate_soil(seed, variant):
    """Layer periodic painted patches and small, raised stones over packed earth."""
    rng = np.random.default_rng(seed + 100)
    y, x = np.mgrid[:SIZE, :SIZE]
    shift = 5 if variant == "B" else 0
    palette = np.asarray([[138, 100, 66], [176, 136, 92], [206, 170, 120]], dtype=np.float32) + shift
    pixels = np.broadcast_to(palette[1], (SIZE, SIZE, 3)).copy()
    height = np.zeros((SIZE, SIZE), dtype=np.float32)

    def ellipse(cx, cy, rx, ry):
        dx = (x - cx + SIZE/2) % SIZE - SIZE/2
        dy = (y - cy + SIZE/2) % SIZE - SIZE/2
        return (dx/rx)**2 + (dy/ry)**2

    def paint(mask, color, opacity=1):
        alpha = (mask * opacity)[..., None]
        pixels[:] = pixels * (1-alpha) + np.asarray(color) * alpha

    # Preserve the random sequence used by the grooves and stones below.
    for _ in range(85):
        rng.uniform(0, SIZE, 2)
        rng.uniform(17, 64)
        rng.uniform(13, 48)

    # Sparse, low-opacity patches with gently irregular periodic contours.
    patch_rng = np.random.default_rng(seed + 200)
    for i in range(8):
        cx, cy = patch_rng.uniform(0, SIZE, 2)
        light = i % 2 == 1
        rx = patch_rng.uniform(48, 88) if light else patch_rng.uniform(38, 76)
        ry = patch_rng.uniform(32, min(rx, 65))
        dx = (x - cx + SIZE/2) % SIZE - SIZE/2
        dy = (y - cy + SIZE/2) % SIZE - SIZE/2
        angle = np.arctan2(dy / ry, dx / rx)
        phase = patch_rng.uniform(0, 2*np.pi, 2)
        contour = 1 + .16*np.sin(3*angle + phase[0]) + .09*np.sin(5*angle + phase[1])
        distance = np.sqrt((dx/rx)**2 + (dy/ry)**2) / contour
        # Three flat levels with narrow transitions retain a painted edge.
        mask = (.35*(1-smoothstep(.88, 1.02, distance)) +
                .35*(1-smoothstep(.65, .79, distance)) +
                .30*(1-smoothstep(.39, .53, distance)))
        paint(mask, palette[2 if light else 0], patch_rng.uniform(.15, .30))

    # A handful of parallel, understated wheel or footpath marks.
    for _ in range(6):
        cx, cy = rng.uniform(0, SIZE, 2)
        d = ellipse(cx, cy, rng.uniform(18, 42), rng.uniform(1.0, 2.0))
        paint(1-smoothstep(.5, 1.1, d), palette[0], .16)

    # Clusters are part of the total count, with each stone sized in centimetres.
    count = 29 if variant == "B" else 38
    positions = []
    for i in range(count):
        if i and i % 6 in (1, 2):
            cx, cy = (np.asarray(positions[-1]) + rng.uniform(-11, 11, 2)) % SIZE
        else:
            cx, cy = rng.uniform(0, SIZE, 2)
        positions.append((cx, cy))
        rx, ry = rng.uniform(1.4, 4.8), rng.uniform(1.3, 4.0)
        shadow = 1-smoothstep(.55, 1.15, ellipse(cx+1.1, cy+1.3, rx*1.2, ry*1.2))
        paint(shadow, [105+shift, 77+shift, 54+shift], .55)
        body = 1-smoothstep(.65, 1.10, ellipse(cx, cy, rx, ry))
        paint(body, [190+shift, 176+shift, 151+shift], .95)
        top = 1-smoothstep(.45, 1.05, ellipse(cx-rx*.18, cy-ry*.28, rx*.65, ry*.43))
        paint(top, [218+shift, 206+shift, 181+shift], .8)
        height[:] = np.maximum(height, body * .9)

    dx = (np.roll(height, -1, axis=1)-np.roll(height, 1, axis=1)) * .16
    dy = (np.roll(height, -1, axis=0)-np.roll(height, 1, axis=0)) * .16
    n = np.stack((-dx, -dy, np.ones_like(height)), axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    albedo = np.uint8(np.clip(np.rint(pixels), 0, 255))
    normal = np.uint8(np.clip(np.rint((n*.5+.5)*255), 0, 255))
    name = "Soil_Anime" + ("_B" if variant == "B" else "")
    for label, image in (("Albedo", albedo), ("Normal", normal)):
        seam = max(np.abs(image[:, 0].astype(float)-image[:, -1]).mean(),
                   np.abs(image[0].astype(float)-image[-1]).mean())
        assert image.shape == (METERS*PPM, METERS*PPM, 3)
        assert seam < 3, f"Unexpected {label} seam: {seam}"
        Image.fromarray(image).save(OUT / f"{name}_{label}.png")
        print(f"{name}_{label}: {SIZE}x{SIZE}, 8 m, seam mean {seam:.3f}/255")


def generate(kind, seed, variant="A"):
    if kind == "Soil":
        return generate_soil(seed, variant)
    field = washes(seed)
    grass = kind == "Grass"
    # Match the grass blade roots; soil stays golden rather than orange or grey.
    palettes = {
        ("Grass", "A"): [[88, 160, 52], [112, 182, 59], [150, 200, 72]],
        ("Grass", "B"): [[86, 156, 55], [103, 175, 62], [139, 193, 75]],
        ("Soil", "A"): [[170, 132, 84], [204, 169, 106], [222, 190, 128]],
        ("Soil", "B"): [[177, 141, 90], [211, 178, 115], [228, 198, 136]],
    }
    palette = np.asarray(palettes[kind, variant], dtype=np.float32)
    a = smoothstep(.28, .52, field)[..., None]
    b = smoothstep(.53, .77, field)[..., None]
    pixels = palette[0]*(1-a) + palette[1]*a
    pixels = pixels*(1-b) + palette[2]*b
    rng = np.random.default_rng(seed+100)
    # Sparse, wide, translucent strokes blend into the large smooth washes.
    for i in range(9):
        cx, cy = rng.uniform(0, SIZE, 2)
        rx, ry = rng.uniform(48, 110), rng.uniform(16, 36)
        dab(pixels, cx, cy, rx, ry, palette[2 if i % 3 else 0], .10)
    if not grass:
        # A few warm, softly painted stones per 64 m2, without gritty texture.
        for _ in range(5):
            cx, cy = rng.uniform(0, SIZE, 2)
            rx, ry = rng.uniform(2.5, 4.5, 2)
            dab(pixels, cx, cy+1, rx+2, ry+2, palette[0], .18)
            dab(pixels, cx, cy, rx, ry, [230, 205, 153], .60)
            dab(pixels, cx-.6, cy-.7, rx*.65, ry*.6, [240, 218, 172], .35)
    name = f"{kind}_Anime" + ("_B" if variant == "B" else "")
    albedo = np.uint8(np.clip(np.rint(pixels), 0, 255))
    # Almost flat normals: gentle broad relief, no noisy microstructure.
    dx = (np.roll(field, -1, axis=1)-np.roll(field, 1, axis=1)) * .20
    dy = (np.roll(field, -1, axis=0)-np.roll(field, 1, axis=0)) * .20
    n = np.stack((-dx, -dy, np.ones_like(field)), axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    normal = np.uint8(np.clip(np.rint((n*.5+.5)*255), 0, 255))
    # Opposite edges are adjacent samples of the same periodic field, not clamped borders.
    seam = max(np.abs(albedo[:, 0].astype(float)-albedo[:, -1]).mean(),
               np.abs(albedo[0].astype(float)-albedo[-1]).mean())
    assert albedo.shape == (METERS*PPM, METERS*PPM, 3)
    assert seam < 3, f"Unexpected seam: {seam}"
    normal_seam = max(np.abs(normal[:, 0].astype(float)-normal[:, -1]).mean(),
                      np.abs(normal[0].astype(float)-normal[-1]).mean())
    assert normal_seam < 3, f"Unexpected normal seam: {normal_seam}"
    Image.fromarray(albedo).save(OUT / f"{name}_Albedo.png")
    Image.fromarray(normal).save(OUT / f"{name}_Normal.png")
    print(f"{name}: {SIZE}x{SIZE}, 8 m, seam mean {seam:.3f}/255, "
          f"normal seam {normal_seam:.3f}/255")


if __name__ == "__main__":
    generate("Grass", 174)
    generate("Soil", 381)
    generate("Grass", 927, "B")
    generate("Soil", 613, "B")
