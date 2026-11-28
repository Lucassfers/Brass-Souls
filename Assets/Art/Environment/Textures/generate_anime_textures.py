"""Terreno pintado com Pincel; tiles de 8 m, 512 px, guiados pelo esboco original.

Somente os quatro pares Anime sao escritos. Y' usa Rec.709 sobre sRGB.
As referencias abaixo sao as medias dos PNG anteriores a esta conversao,
fixas para a regeneracao nao acumular mudancas de cor.
"""
from pathlib import Path
import sys
import random
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'ArtSource' / 'Pincel'))
from pincel import Canvas, family, scatter, recolor

OUT = Path(__file__).resolve().parent
SIZE, METERS, PPM = 512, 8, 64
LUMA = np.array((.2126, .7152, .0722))
REFERENCE = {
    'Grass_Anime': (114.001537, 179.865158, 60.031776),
    'Grass_Anime_B': (106.071342, 173.682484, 62.870155),
    'Soil_Anime': (176.115669, 136.329826, 92.413883),
    'Soil_Anime_B': (181.195866, 141.380474, 97.429077),
    'Stone_Wall': (145.474674, 157.417683, 132.885559),
    'Stone_Floor': (157.107960, 163.866906, 148.081671),
    'Vaso_Madeira': (141.904617, 98.161163, 56.460464),
    'Vaso_Terra': (64.788483, 46.760315, 35.143173),
    'Cortina_Tecido': (190.867554,) * 3,
    'Pedra_Tanque': (149.054123, 152.068954, 146.069565),
}
NORMAL_BEFORE = {
    'Grass_Anime': 136.652885, 'Grass_Anime_B': 136.730361,
    'Soil_Anime': 137.166870, 'Soil_Anime_B': 137.167418,
    'Stone_Wall': 136.741920, 'Stone_Floor': 136.883284,
}


def calibrate(image, target):
    """Somente translacao sRGB uniforme: preserva pinceladas e contraste."""
    a = np.asarray(image, dtype=float)
    for _ in range(4):
        a = np.clip(a + np.asarray(target) - a.mean((0, 1)), 0, 255)
    return Image.fromarray(np.uint8(np.clip(np.rint(a), 0, 255)))


def report(path, image, before, std_range=None):
    a = np.asarray(image, dtype=float)
    y = a @ LUMA
    # Cada eixo comparado ao seu proprio gradiente interior, inclusive normals.
    seams = [np.abs(a[:, 0] - a[:, -1]).mean(), np.abs(a[0] - a[-1]).mean()]
    inside = [np.abs(np.diff(a, axis=1)).mean(), np.abs(np.diff(a, axis=0)).mean()]
    ratios = [s / max(i, 1e-9) for s, i in zip(seams, inside)]
    print(f"{path.name}: {image.width}x{image.height}; Y' {before:.3f}->{y.mean():.3f}; "
          f"desvio {y.std():.3f}; borda/interior U {seams[0]:.3f}/{inside[0]:.3f} "
          f"({ratios[0]:.3f}x), V {seams[1]:.3f}/{inside[1]:.3f} ({ratios[1]:.3f}x)", flush=True)
    assert abs(y.mean() / before - 1) <= .05, path.name
    assert max(ratios) <= 1.5, (path.name, ratios)
    if std_range:
        assert std_range[0] <= y.std() <= std_range[1], (path.name, y.std())
    image.save(path)


def normal_from_height(height, strength):
    """Mesma diferenca central e convencao dos PNG Anime originais."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.stack((-dx, -dy, np.ones_like(height)), -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return Image.fromarray(np.uint8(np.clip(np.rint((n * .5 + .5) * 255), 0, 255)))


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

def esboco_soil(seed, variant):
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

    return np.uint8(np.clip(np.rint(pixels), 0, 255))

def esboco_grass(kind, seed, variant="A"):
    if kind == "Soil":
        return esboco_soil(seed, variant)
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
    return albedo

def esboco_grass_anime():
    return esboco_grass('Grass', 174)


def esboco_grass_anime_b():
    return esboco_grass('Grass', 927, 'B')


def esboco_soil_anime():
    return esboco_soil(381, 'A')


def esboco_soil_anime_b():
    return esboco_soil(613, 'B')


def detail_mask(guide, threshold=16, radius=4):
    """Media local periodica usada apenas para selecionar detalhes do esboco."""
    a = guide.astype(float)
    local = sum(np.roll(a, i, 0) for i in range(-radius, radius+1)) / (2*radius+1)
    local = sum(np.roll(local, i, 1) for i in range(-radius, radius+1)) / (2*radius+1)
    return np.linalg.norm(a-local, axis=2) > threshold


def detail_pass(canvas, guide, families, rng, mask=None, length=(.025, .06), width=(.012, .025), coverage=2.):
    selected = detail_mask(guide) if mask is None else detail_mask(guide) & mask
    strokes = scatter(rng, canvas.tile_m, families[0], len(families[0])//2,
                      coverage, 10, 20, length, width, cross_frac=0)
    h, w = selected.shape
    strokes = [s for s in strokes if selected[
        int((-(s.y_m+.5*s.length_m*np.sin(np.deg2rad(s.angle_deg))) % canvas.tile_m)/canvas.tile_m*h)%h,
        int(((s.x_m+.5*s.length_m*np.cos(np.deg2rad(s.angle_deg))) % canvas.tile_m)/canvas.tile_m*w)%w]]
    canvas.paint(recolor(strokes, guide, canvas.tile_m, families, rng), selected)


def generate(kind, seed, variant='A'):
    name = f'{kind}_Anime' + ('_B' if variant == 'B' else '')
    base = tuple(round(v) for v in REFERENCE[name])
    grass = kind == 'Grass'
    guides = {'Grass_Anime': esboco_grass_anime, 'Grass_Anime_B': esboco_grass_anime_b,
              'Soil_Anime': esboco_soil_anime, 'Soil_Anime_B': esboco_soil_anime_b}
    guide = guides[name]()
    palette = family(base, steps=7, value_step=.025 if grass else .045, hue_step=5 if grass else 3)
    families = [palette] if grass else [palette, family((205, 191, 166), value_step=.025)]
    canvas = Canvas(SIZE, METERS, base, seed=name)
    rng = random.Random(seed)
    strokes = scatter(rng, METERS, palette, 3, 2.0 if grass else 2.2,
                      90 if grass else 10, 30 if grass else 20,
                      (.12, .35) if grass else (.1, .3),
                      (.04, .09) if grass else (.04, .1), cross_frac=0)
    canvas.paint(recolor(strokes, guide, METERS, families, rng))
    if not grass:
        detail_pass(canvas, guide, families, rng)
    albedo = calibrate(canvas.image(), REFERENCE[name])
    normal = normal_from_height(canvas.height(), .20 if grass else .16)
    report(OUT / f'{name}_Albedo.png', albedo, np.array(REFERENCE[name]) @ LUMA, (6, 12))
    report(OUT / f'{name}_Normal.png', normal, NORMAL_BEFORE[name])


if __name__ == '__main__':
    generate('Grass', 174)
    generate('Soil', 381)
    generate('Grass', 927, 'B')
    generate('Soil', 613, 'B')
