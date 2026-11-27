"""Gera as texturas de pedra, grama e terra do mundo do Brass Souls.

Seguem o briefing de arte: linguagem anime e low poly, cores chapadas em facetas bem
desenhadas (sem degradês esfumados), mundo colorido e acabamento pixelado. São tileáveis
e saem a 64 px por metro, para usar com filtragem Point na Unity.
Cada textura tem um par albedo + normal; o relevo é só um reforço discreto.

Contra a repetição visível: cada textura cobre uma área grande (8 a 16 m) e não tem
manchas mais largas que ~1,5 m. Assim nenhum trecho "marca" o ponto em que ela repete.
A variação larga do terreno vem de ruído em escala de mundo, no shader e nas camadas.

Pedras: pintura por laje com Pincel, normais da espessura da tinta.
Uso:  python Assets/Art/Environment/Textures/generate_environment_textures.py Stone_Wall Stone_Floor
Sem argumentos, gera somente essas duas pedras. Os outros nomes exigem selecao explicita.
Requer Python 3 com numpy e Pillow. Edite este script, nunca os PNGs.
"""
from pathlib import Path
import argparse
import sys
import random

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'ArtSource' / 'Pincel'))
from pincel import Canvas, family, lavender, scatter, recolor
from generate_anime_textures import REFERENCE, NORMAL_BEFORE, LUMA, calibrate, report, detail_pass

OUT = Path(__file__).resolve().parent
WORK_PPM = 128  # pixels por metro durante a geração; a saída tem metade disso
SIZE = 1024     # lado da textura em trabalho; definido por set_tile()


def set_tile(meters):
    """Define o tamanho, em metros, da textura que será gerada a seguir."""
    global SIZE
    SIZE = int(meters * WORK_PPM)


def tile_noise(beta, seed):
    """Ruído 1/f^beta tileável em 0..1, com média 0,5."""
    return _spectral_noise(lambda radius: radius ** -beta, seed)


def band_noise(feature_m, seed):
    """Ruído tileável só com manchas de tamanho próximo a feature_m (sem variação mais larga)."""
    cycles = SIZE / WORK_PPM / (2.0 * feature_m)
    return _spectral_noise(lambda radius: np.exp(-(((radius * SIZE) - cycles) / (cycles * 0.35)) ** 2), seed)


def _spectral_noise(shape, seed):
    rng = np.random.default_rng(seed)
    spectrum = np.fft.fft2(rng.standard_normal((SIZE, SIZE)))
    fy = np.fft.fftfreq(SIZE)[:, None]
    fx = np.fft.fftfreq(SIZE)[None, :]
    radius = np.sqrt(fx * fx + fy * fy)
    radius[0, 0] = 1.0
    spectrum *= shape(radius)
    spectrum[0, 0] = 0.0
    noise = np.real(np.fft.ifft2(spectrum))
    noise = 0.5 + 0.2 * (noise - noise.mean()) / noise.std()
    return np.clip(noise, 0.0, 1.0).astype(np.float32)


def rgb(r, g, b):
    return np.array([r, g, b], np.float32) / 255.0


def facets(cell_m, seed, noise):
    """Mosaico tileável de facetas de cerca de cell_m metros (Voronoi em grade com sorteio).

    Devolve, por pixel, dois valores constantes dentro de cada faceta:
    um sorteio próprio e o ruído amostrado no centro dela.
    """
    grid = max(4, int(round(SIZE / WORK_PPM / cell_m)))
    rng = np.random.default_rng(seed)
    point_x = rng.uniform(0.15, 0.85, (grid, grid)).astype(np.float32)
    point_y = rng.uniform(0.15, 0.85, (grid, grid)).astype(np.float32)
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32) * (grid / SIZE)
    cell_y, cell_x = np.floor(y).astype(np.int32), np.floor(x).astype(np.int32)

    best = np.full((SIZE, SIZE), 1e9, np.float32)
    best_id = np.zeros((SIZE, SIZE), np.int32)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            ny, nx = (cell_y + dy) % grid, (cell_x + dx) % grid
            dist = (y - (cell_y + dy + point_y[ny, nx])) ** 2 + (x - (cell_x + dx + point_x[ny, nx])) ** 2
            closer = dist < best
            best = np.where(closer, dist, best)
            best_id = np.where(closer, ny * grid + nx, best_id)

    rows = ((np.arange(grid)[:, None] + point_y) * (SIZE / grid)).astype(np.int32) % SIZE
    cols = ((np.arange(grid)[None, :] + point_x) * (SIZE / grid)).astype(np.int32) % SIZE
    return rng.random(grid * grid).astype(np.float32)[best_id], noise[rows, cols].reshape(-1)[best_id]


def paint(levels, palette):
    """Pinta cada pixel com a cor chapada da sua faixa (levels: índices inteiros)."""
    return np.stack(palette)[levels]


def normal_from_height(height, strength):
    """Normal em espaço tangente (convenção da Unity: +Y aponta para cima na textura)."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5
    nx, ny, nz = -dx * strength, dy * strength, np.ones_like(height)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal = np.stack([nx / length, ny / length, nz / length], -1)
    return np.round((normal * 0.5 + 0.5) * 255.0).astype(np.uint8)


def save(name, albedo, height, normal_strength):
    """Reduz à metade (64 px por metro) e grava o par albedo + normal."""
    size = SIZE // 2
    image = Image.fromarray(np.round(np.clip(albedo, 0.0, 1.0) * 255.0).astype(np.uint8))
    image.resize((size, size), Image.BOX).save(OUT / f"{name}_Albedo.png")
    small = np.asarray(Image.fromarray(height.astype(np.float32), mode="F").resize((size, size), Image.BOX))
    Image.fromarray(normal_from_height(small, normal_strength)).save(OUT / f"{name}_Normal.png")
    print(f"  {name}_Albedo.png, {name}_Normal.png ({size} px, {SIZE // WORK_PPM} m)")


def build_ground(name, meters, palette, seed, speck=None):
    """Chão em facetas de poucos tons chapados. speck: cor de pontos soltos (seixos, flores)."""
    set_tile(meters)
    own, clumps = facets(0.135, seed, band_noise(1.2, seed + 1))
    levels = np.digitize(clumps * 0.45 + own * 0.55, [0.34, 0.50, 0.66])
    albedo = paint(levels, palette)
    if speck is not None:
        dots, _ = facets(0.0625, seed + 2, band_noise(1.2, seed + 3))
        albedo = np.where((dots > 0.975)[..., None], speck[None, None, :], albedo)
    save(name, albedo, levels.astype(np.float32) / len(palette), 1.5)


def slab_layout(row_heights, min_width, max_width, seed):
    """Fiadas de pedras retangulares com larguras variadas. Cada fiada começa num ponto diferente."""
    rng = np.random.default_rng(seed)
    rects, y = [], 0
    for row_height in row_heights:
        widths, x = [], 0
        while x < SIZE:
            width = int(rng.integers(min_width, max_width + 1))
            if SIZE - (x + width) < min_width:
                width = SIZE - x
            widths.append(width)
            x += width
        x = int(rng.integers(0, SIZE))
        for width in widths:
            rects.append((x, y, x + width, y + row_height))
            x += width
        y += row_height
    return rects


def raster_slabs(rects, gap, radius, seed):
    """Para cada pixel: distância até a borda da pedra e um sorteio por pedra."""
    rng = np.random.default_rng(seed)
    dist = np.full((SIZE, SIZE), -1000.0, np.float32)
    tone = np.zeros((SIZE, SIZE), np.float32)
    for x0, y0, x1, y1 in rects:
        width, height = x1 - x0, y1 - y0
        lx = np.arange(width, dtype=np.float32)[None, :] - (width - 1) / 2.0
        ly = np.arange(height, dtype=np.float32)[:, None] - (height - 1) / 2.0
        half_w, half_h = width / 2.0 - gap / 2.0, height / 2.0 - gap / 2.0
        rad = min(radius, half_w, half_h)
        qx, qy = np.abs(lx) - (half_w - rad), np.abs(ly) - (half_h - rad)
        outside = np.sqrt(np.maximum(qx, 0.0) ** 2 + np.maximum(qy, 0.0) ** 2) + np.minimum(np.maximum(qx, qy), 0.0) - rad
        rows = (np.arange(y0, y1) % SIZE)[:, None]
        cols = (np.arange(x0, x1) % SIZE)[None, :]
        dist[rows, cols] = -outside
        tone[rows, cols] = rng.random()
    return dist, tone


def esboco_stone(name, meters, row_heights, min_width, max_width, gap, radius, seed, wall):
    """Pedra clara em blocos, com aresta pintada e musgo vivo subindo das juntas."""
    set_tile(meters)
    stone_tones = [rgb(150, 156, 162), rgb(172, 174, 170), rgb(190, 184, 166), rgb(204, 198, 180)]
    moss_tones = [rgb(84, 136, 60), rgb(112, 160, 70)]
    joint, joint_moss = rgb(88, 92, 86), rgb(70, 116, 54)

    dist, slab_tone = raster_slabs(slab_layout(row_heights, min_width, max_width, seed), gap, radius, seed)
    wobble = tile_noise(1.8, seed + 2)
    own, moss_field = facets(0.15, seed + 3, band_noise(1.6, seed + 4))

    # Contorno levemente irregular e de borda dura.
    edge = dist + (wobble - 0.5) * 7.0
    mask = (edge > 0.0).astype(np.float32)

    # Cada pedra tem um tom; algumas facetas dentro dela ficam um degrau mais escuras.
    levels = np.clip(np.digitize(slab_tone, [0.25, 0.55, 0.82]) - (own > 0.80), 0, 3)
    stone = paint(levels, stone_tones)

    # Musgo em facetas, espalhado por igual junto às juntas. Manchas grandes de musgo seriam
    # marcas fáceis de reconhecer a cada repetição; a variação larga fica para o ruído do shader.
    near_joint = np.clip(1.0 - edge / 45.0, 0.0, 1.0)
    chance = near_joint * 0.50 + own * 0.42 + moss_field * 0.08
    if wall:
        # Na parede, o primeiro meio metro junto ao chão é mais úmido.
        height_m = (SIZE - (np.arange(SIZE, dtype=np.float32)[:, None] + 0.5)) / WORK_PPM
        chance = chance + np.clip(1.0 - height_m / 0.6, 0.0, 1.0) * 0.22
    moss = chance > (0.75 if wall else 0.77)
    stone = np.where(moss[..., None], paint((own > 0.5).astype(np.int32), moss_tones), stone)

    # Aresta pintada: luz vinda de cima e da esquerda.
    shifted_lit = np.roll(np.roll(mask, 5, 0), 5, 1)
    shifted_dark = np.roll(np.roll(mask, -5, 0), -5, 1)
    stone = stone * (1.0 + 0.12 * np.clip(mask - shifted_lit, 0.0, 1.0))[..., None]
    stone = stone * (1.0 - 0.16 * np.clip(mask - shifted_dark, 0.0, 1.0))[..., None]

    joints = np.where((band_noise(1.6, seed + 5) > 0.58)[..., None], joint_moss[None, None, :], joint[None, None, :])
    albedo = np.where(mask[..., None] > 0.5, stone, joints)
    image = Image.fromarray(np.round(np.clip(albedo, 0., 1.) * 255).astype(np.uint8))
    return np.array(image.resize((SIZE//2, SIZE//2), Image.Resampling.BOX))


def esboco_stone_floor():
    return esboco_stone("Stone_Floor", 16, floor_rows(16, 11), 100, 230, 8, 5, 20, False)


def esboco_stone_wall():
    return esboco_stone("Stone_Wall", 8, [64]*16, 125, 260, 9, 3, 40, True)


def build_stone(name, meters, row_heights, min_width, max_width, gap, radius, seed, wall):
    """Mantem as fiadas/lajes originais; superficie feita de tinta toroidal."""
    set_tile(meters)
    rects = slab_layout(row_heights, min_width, max_width, seed)
    guide = esboco_stone_floor() if name == 'Stone_Floor' else esboco_stone_wall()
    dist, _ = raster_slabs(rects, gap, radius, seed)
    dist += (tile_noise(1.8, seed+2)-.5)*7.
    n = SIZE // 2
    solid = dist[::2, ::2] > 0
    base = tuple(round(v) for v in REFERENCE[name])
    # Cores da receita antiga, com contraste limitado para o alvo 10-18 Y'.
    colors = [(150,156,162), (172,174,170), (190,184,166), (204,198,180)]
    families = [family(tuple(round(b*.65+c*.35) for b,c in zip(base, color)),
                       value_step=.018) for color in colors]
    families += [family((142,157,135), value_step=.018),
                 family(lavender((146,148,143), .18), value_step=.02)]
    palette = families[1]
    canvas = Canvas(n, meters, base, seed=name)
    rng = random.Random(seed)
    yy, xx = np.mgrid[:n, :n] * 2
    for x0, y0, x1, y1 in rects:
        w, h = (x1-x0)/WORK_PPM, (y1-y0)/WORK_PPM
        mask = solid & ((xx-x0) % SIZE < x1-x0) & ((yy-y0) % SIZE < y1-y0)
        angle = rng.uniform(0, 180)
        strokes = scatter(rng, meters, palette, rng.choice((2, 3)), 2.0, angle, 12,
                          (.08, .25), (.03, .07), cross_frac=0, region=(0, 0, w, h))
        translated = []
        for stroke in strokes:
            index = rng.choice((4, 5)) if stroke.y_m < h/3 else stroke.color
            translated.append(stroke._replace(x_m=x0/WORK_PPM+stroke.x_m,
                              y_m=meters-y0/WORK_PPM-stroke.y_m, color=index))
        canvas.paint(recolor(translated, guide, meters, families, rng), mask=mask)

    # Juntas e musgo recebem tinta apenas fora das lajes.
    joints = scatter(rng, meters, palette, 3, 4., 0, 25,
                     (.04,.12), (.025,.05), cross_frac=0)
    canvas.paint(recolor(joints, guide, meters, families[-2:], rng), mask=~solid)
    detail_pass(canvas, guide, families, rng, mask=solid,
                length=(.03,.07), width=(.015,.03), coverage=.6)
    # Origem periodica dentro da laje, para nao concentrar a curvatura da
    # normal na borda do tile. O mesmo deslocamento preserva o alinhamento.
    phase = round(.25 * WORK_PPM / 2)
    albedo = calibrate(Image.fromarray(np.roll(np.array(canvas.image()), phase, axis=0)), REFERENCE[name])
    height = np.roll(canvas.height(), phase, axis=0)
    normal = Image.fromarray(normal_from_height(height, 2.5))
    report(OUT / f'{name}_Albedo.png', albedo, np.array(REFERENCE[name]) @ LUMA, (10, 18))
    report(OUT / f'{name}_Normal.png', normal, NORMAL_BEFORE[name])


def floor_rows(meters, seed):
    """Fiadas de 0,75 a 1,25 m que somam o tamanho da textura."""
    rng = np.random.default_rng(seed)
    pairs = [(96, 160), (160, 96), (128, 128)]
    rows = []
    for _ in range(meters // 2):
        rows.extend(pairs[int(rng.integers(0, len(pairs)))])
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    names = ('Stone_Floor', 'Stone_Wall', 'Grass_Ground', 'Grass_Ground_B', 'Soil', 'Soil_B')
    parser.add_argument('names', nargs='*', help='Nomes exatos; padrao: somente Stone_Floor Stone_Wall')
    args = parser.parse_args()
    if any(name not in names for name in args.names):
        parser.error('Nomes validos: ' + ', '.join(names))
    selected = set(args.names or names[:2])
    print('Gerando somente: ' + ', '.join(name for name in names if name in selected), flush=True)
    if 'Stone_Floor' in selected:
        build_stone("Stone_Floor", 16, floor_rows(16, seed=11), 100, 230, gap=8, radius=5, seed=20, wall=False)
    if 'Stone_Wall' in selected:
        build_stone("Stone_Wall", 8, [64] * 16, 125, 260, gap=9, radius=3, seed=40, wall=True)
    if 'Grass_Ground' in selected:
        build_ground("Grass_Ground", 8, [rgb(66,132,62), rgb(88,154,66), rgb(112,172,70), rgb(146,190,82)], seed=80, speck=rgb(236,226,140))
    if 'Grass_Ground_B' in selected:
        build_ground("Grass_Ground_B", 8, [rgb(96,148,58), rgb(122,168,62), rgb(150,186,70), rgb(180,202,92)], seed=90, speck=rgb(240,240,226))
    if 'Soil' in selected:
        build_ground("Soil", 8, [rgb(150,118,84), rgb(178,142,98), rgb(200,166,116), rgb(220,192,142)], seed=60, speck=rgb(206,200,186))
    if 'Soil_B' in selected:
        build_ground("Soil_B", 8, [rgb(126,96,72), rgb(150,116,84), rgb(174,138,98), rgb(196,162,118)], seed=70, speck=rgb(190,184,172))


if __name__ == "__main__":
    main()
