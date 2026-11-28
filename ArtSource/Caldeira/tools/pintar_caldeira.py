"""Repinta o atlas da caldeira pincelada por pincelada, sobre o atlas antigo (esboço).

Cada ilha da UV recebe pinceladas do pincel.py presas à própria ilha (sem vazar para a
vizinha); a cor de cada pincelada sai do esboço (±1 degrau da família), e o ângulo segue a
horizontal do mundo (caldeira_direcoes.json). O Éter fica como estava, porque emite.

python ArtSource/Caldeira/tools/pintar_caldeira.py [--folha caminho.png]

Se o build_caldeira.py regerar o atlas, copie o novo para Caldeira_Albedo_esboco.png e
rode o exportar_direcoes_uv.py antes deste script.
"""
import argparse
import json
import math
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.cluster.vq import kmeans2
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'ArtSource/Pincel'))
from pincel import LUMA, Canvas, Stroke, family, normal_map, recolor  # noqa: E402

SRC = ROOT / 'ArtSource/Caldeira'
TEX = ROOT / 'Assets/Art/Environment/Props/Caldeira/Textures'
N = 1024
PX_PER_M = 172.  # medido no Caldeira_Ordem.blend (área do mundo x área da UV)
TILE_M = N / PX_PER_M

# classe: (k regiões de cor, value_step, comprimento m, largura m, jitter °, cobertura, limites da normal)
SPECS = {
    'latao': (10, .02, (.05, .14), (.015, .035), 6, 3., (.06, .15)),
    'ferro': (5, .02, (.04, .11), (.013, .03), 6, 3., (.06, .15)),
    'pedra': (7, .046, (.08, .2), (.03, .06), 12, 3., (.10, .25)),
}


def classify(rgb):
    r, g, b = rgb
    if r - b > 30 or (g > r and g - b > 15):  # latão ou latão com pátina
        return 'latao'
    return 'ferro' if (r + g + b) / 3 < 90 else 'pedra'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--folha', help='PNG de comparação antes/depois')
    args = ap.parse_args()

    guide = np.array(Image.open(SRC / 'Caldeira_Albedo_esboco.png').convert('RGB'))
    ether = np.array(Image.open(TEX / 'Caldeira_Emission.png').convert('L')) > 127
    occupied = guide.sum(-1) > 0
    labels, count = ndimage.label(occupied, np.ones((3, 3), int))

    faces = np.array(json.loads((SRC / 'caldeira_direcoes.json').read_text()))
    tree = cKDTree(np.c_[faces[:, 0] * N, (1 - faces[:, 1]) * N])
    angles = faces[:, 2]

    island_class = {}
    for i, sl in enumerate(ndimage.find_objects(labels), 1):
        m = labels[sl] == i
        if ether[sl][m].mean() > .5:
            continue
        island_class[i] = classify(np.median(guide[sl][m], axis=0))
    cls_map = np.zeros(labels.shape, '<U5')
    for i, c in island_class.items():
        cls_map[labels == i] = c

    rng = random.Random('brass-souls:caldeira-pincel')
    canvas = Canvas(N, TILE_M, (0, 0, 0), seed='caldeira-cerdas')
    canvas._im = Image.fromarray(guide)  # base = esboço: texel sem pincelada mantém a cor antiga
    stats = {}
    for name, (k, step, length, width, jitter, coverage, _) in SPECS.items():
        mask = cls_map == name
        pixels = guide[mask].astype(float)
        centers, _ = kmeans2(pixels, k, minit='++', seed=7)
        centers = centers[np.argsort(centers @ LUMA)]
        families = [family(tuple(int(round(v)) for v in c), value_step=step) for c in centers]
        # Região = ilha ∩ grupo de cor do esboço: a pincelada não atravessa cinta, rebite
        # nem mancha de pátina (sem isso o desenho vira camuflagem). Mediana limpa os grãos.
        cluster = np.zeros(labels.shape, np.int32)
        cluster[mask] = np.argmin(((pixels[:, None] - centers[None]) ** 2).sum(-1), 1)
        cluster = np.where(mask, ndimage.median_filter(cluster, 3), 0)
        region = labels * 16 + cluster
        mean_area = sum(length) / 2 * sum(width) / 2 * PX_PER_M ** 2
        n_strokes = round(coverage * mask.sum() / mean_area)
        ys, xs = np.nonzero(mask)
        picks = [rng.randrange(len(xs)) for _ in range(n_strokes)]
        px, py = xs[picks] + .5, ys[picks] + .5
        _, nearest = tree.query(np.c_[px, py])
        groups = {}
        for x, y, f in zip(px, py, nearest):
            a = angles[f] + rng.uniform(-jitter, jitter) + (180 if rng.random() < .5 else 0)
            L, W = rng.uniform(*length), rng.uniform(*width)
            ar = math.radians(a)
            # centro da pincelada no pixel sorteado (recolor amostra o meio)
            s = Stroke(x / PX_PER_M - .5 * L * math.cos(ar), (N - y) / PX_PER_M - .5 * L * math.sin(ar),
                       a, L, W, 0)
            groups.setdefault(region[int(y), int(x)], []).append(s)
        for rid, strokes in groups.items():
            colored = recolor(strokes, guide, TILE_M, [families[rid % 16]], rng)
            canvas.paint(colored, region == rid)
        stats[name] = n_strokes

    albedo = np.array(canvas.image())
    albedo[~occupied | ether] = guide[~occupied | ether]

    # Normal: espessura das pinceladas; plana no Éter, no fundo e na borda das ilhas.
    height = canvas.height()
    flat = ~occupied | ether
    border = np.zeros_like(flat)
    for axis in (0, 1):
        for shift in (1, -1):
            border |= labels != np.roll(labels, shift, axis)
    flat |= ndimage.binary_dilation(border, iterations=1)
    normals = {}
    for name, spec in SPECS.items():
        target = sum(spec[6]) / 2
        region = (cls_map == name) & ~flat
        lo, hi = 0., 256.
        for _ in range(20):
            strength = (lo + hi) / 2
            im = np.asarray(normal_map(height, strength), float)
            slope = np.abs(im[region][:, :2] / 127.5 - 1).mean()
            lo, hi = (strength, hi) if slope < target else (lo, strength)
        normals[name] = (im, region, slope)
    normal = np.zeros((N, N, 3), np.uint8)
    normal[:] = (128, 128, 255)
    for im, region, _ in normals.values():
        normal[region] = im[region].astype(np.uint8)

    Image.fromarray(np.dstack([albedo, np.full((N, N), 255, np.uint8)])).save(TEX / 'Caldeira_Albedo.png')
    Image.fromarray(normal).save(TEX / 'Caldeira_Normal.png')
    for name in SPECS:
        m = cls_map == name
        print(f"{name}: {stats[name]} pinceladas, desvio Y' antes {np.std(guide[m] @ LUMA):.1f} "
              f"depois {np.std(albedo[m] @ LUMA):.1f}, inclinação normal {normals[name][2]:.3f}")
    print('ilhas', count, 'pintadas', len(island_class))

    if args.folha:
        crop = (0, 300, 512, 812)
        sheet = Image.new('RGB', (1024 * 2 + 30, 1024 + 20), (36, 35, 39))
        for j, im in enumerate((guide, albedo)):
            sheet.paste(Image.fromarray(im).crop(crop).resize((1024, 1024), Image.Resampling.NEAREST),
                        (10 + j * 1034, 10))
        sheet.save(args.folha)


if __name__ == '__main__':
    main()
