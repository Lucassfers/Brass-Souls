"""Pintura procedural do vilarejo: Python 3, NumPy e Pillow, sem outros pacotes.

python gerar_texturas_vila.py                 # os 20 PNG + folhas de revisao
python gerar_texturas_vila.py Reboco Telhado  # somente esses PNG + revisao

Cada material tem sua propria semente, independente da ordem de execucao.
Formas usam coordenadas toroidais ou copias com wrap; nao ha ruido por pixel,
blur, alpha, normal map, alteracao de FBX, .meta ou acesso ao Unity Editor.
As cores alvo sao sRGB. A luminancia de pintura reportada e Y' Rec.709 sobre
sRGB (0.2126 R + 0.7152 G + 0.0722 B), nao irradiancia linear: o proprio alvo
de MadeiraQueimada tem Y linear < 15%, mas Y' = 35.6%.
"""

from pathlib import Path
import argparse
import csv
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[5]
OUT = Path(__file__).resolve().parent.parent / 'Materiais'
REVIEW = ROOT / '.boss' / 'tex'
# nome: (resolucao, metros por tile, cor sRGB); telhado so tem escala U em m.
SPECS = {
    'Reboco': (512, 3., '#E3D6B9'),  # abaixo do alvo original para o contraste não estourar no branco
    'RebocoSujo': (512, 3., '#CBC4B3'),
    'Madeira': (256, 1., '#957655'),
    'MadeiraClara': (256, 1., '#C4A073'),
    'MadeiraQueimada': (256, 1., '#655950'),
    'Porta': (256, 1., '#61B8B8'),
    'PortaEscura': (256, 1., '#55A6A8'),
    'Tronco': (256, 1., '#9B8165'),
    'Pedra': (256, 1., '#CEC5B5'),
    'PedraEscura': (256, 1., '#ADAAA4'),
    'Telhado': (256, 1.8, '#7C95B5'),
    'Rejunte': (256, 1., '#9C9487'),
    'Terra': (256, 1.5, '#B3A289'),
    'Musgo': (256, 1., '#9BBF73'),
    'Lona': (256, 1., '#F6F0DF'),
    'Folha': (256, 1., '#90C476'),
    'Folha2': (256, 1., '#B8DA81'),
    'Latao': (128, .5, '#EDCB89'),
    'Cobre': (128, .5, '#E5AD81'),
    'Ferro': (128, .5, '#76767C'),
}
LUMA = np.array([.2126, .7152, .0722])
NEAREST = Image.Resampling.NEAREST


def rgb(hex_color):
    return np.array([int(hex_color[i:i+2], 16) for i in (1, 3, 5)], float)


def color(values):
    return tuple(np.uint8(np.clip(np.rint(values), 0, 255)))


def to_image(values):
    return Image.fromarray(np.uint8(np.clip(np.rint(values), 0, 255)))


def tone(base, level):
    """Sombras frias, luz quente; sem multiplicacao que escureca para preto."""
    shift = np.array([1.14, .98, .66]) if level >= 0 else np.array([1.10, .94, .54])
    return color(base + level * shift)


class Paint:
    """Primitivas discretas periodicas; arredondar ANTES de transladar o wrap."""
    def __init__(self, image):
        self.im = image
        self.n = image.width
        self.d = ImageDraw.Draw(image)

    def draw(self, kind, points, fill, width=1):
        points = [(round(x), round(y)) for x, y in points]
        for ox in (-self.n, 0, self.n):
            for oy in (-self.n, 0, self.n):
                p = [(x+ox, y+oy) for x, y in points]
                if kind == 'line':
                    self.d.line(p, fill=fill, width=width)
                elif kind == 'poly':
                    self.d.polygon(p, fill=fill)
                elif kind == 'ellipse':
                    self.d.ellipse(p, fill=fill)
                elif kind == 'ring':
                    self.d.ellipse(p, outline=fill, width=width)

    def line(self, points, fill, width=1):
        self.draw('line', points, fill, width)

    def poly(self, points, fill):
        self.draw('poly', points, fill)

    def oval(self, x, y, rx, ry, fill, ring=False):
        self.draw('ring' if ring else 'ellipse', [(x-rx, y-ry), (x+rx, y+ry)], fill)


def cloud(n, rng, amplitude=1., steps=0, directional=False):
    """Pinceladas largas: apenas harmonicos inteiros, sempre periodicos."""
    y, x = np.mgrid[:n, :n] / n
    v = np.zeros((n, n), float)
    for kx, ky, weight in ((1, 2, 1.), (2, -1, .65), (3, 2, .4), (4, -3, .23)):
        if directional:
            kx, ky = ky, kx * 3
        v += weight * np.cos(math.tau * (kx*x + ky*y) + rng.random()*math.tau)
    v /= 2.28
    if steps:
        v = np.round(v * steps) / steps
    return v * amplitude


def base_image(base, field):
    return to_image(base + field[..., None] * np.array([1.12, 1., .72]))


def blob(rng, x, y, rx, ry, count=16):
    radii = [rng.uniform(.76, 1.12) for _ in range(count)]
    return [(x+math.cos(i*math.tau/count)*rx*r,
             y+math.sin(i*math.tau/count)*ry*r) for i, r in enumerate(radii)]


def flake(rng, x, y, rx, ry, count=20):
    """Descascado angular com reentrancias, em vez de uma mancha oval."""
    phase = rng.uniform(0, math.tau)
    points = []
    for i in range(count):
        a = i*math.tau/count
        r = rng.uniform(.53, 1.14) * (1+.19*math.sin(3*a+phase))
        points.append((x+math.cos(a)*rx*r, y+math.sin(a)*ry*r))
    return points


def cracks(p, rng, count, base, length=30):
    for _ in range(count):
        x, y = rng.randrange(p.n), rng.randrange(p.n)
        sign = rng.choice((-1, 1))
        pts = [(x, y)]
        for _ in range(5):
            x += rng.randint(-3, 5)*sign
            y += rng.uniform(length*.10, length*.25)
            pts.append((x, y))
        p.line(pts, tone(base, -34))
        bx, by = pts[2]
        p.line([(bx, by), (bx-5*sign, by+2), (bx-9*sign, by+8)], tone(base, -27))


def specks(p, rng, count, base, level=-24):
    for _ in range(count):
        x, y = rng.randrange(p.n), rng.randrange(p.n)
        p.line([(x, y), (x+rng.randrange(2), y)], tone(base, level))


def coverage_mask(n, shapes, fraction):
    """Escala local das ilhas para respeitar a area pedida, sem mudar posicoes."""
    lo, hi = .1, 3.
    for _ in range(22):
        scale = (lo+hi)/2
        mask = Image.new('L', (n, n))
        p = Paint(mask)
        for cx, cy, pts in shapes:
            p.poly([(cx+(x-cx)*scale, cy+(y-cy)*scale) for x, y in pts], 255)
        area = np.asarray(mask).astype(bool).mean()
        if area < fraction:
            lo = scale
        else:
            hi = scale
    return np.asarray(mask).astype(bool)


def plaster(n, base, rng, dirty=False):
    # Massas largas e pinceladas suaves, com temperatura independente do valor.
    field = cloud(n, rng, 22 if not dirty else 25, steps=0 if dirty else 3)  # degraus chapados: pintura, não aerógrafo
    field += cloud(n, rng, 6, directional=True)
    temperature = cloud(n, rng, 1)
    if dirty:
        y, x = np.mgrid[:n, :n]
        stains = np.zeros((n, n))
        for _ in range(18):
            cx, cy = rng.randrange(n), rng.randrange(n)
            dx = (x-cx+n/2) % n-n/2
            dy = (y-cy) % n
            length = rng.uniform(55, 155)
            # Comeco discreto, fuligem mais forte logo abaixo, final afilado.
            run = np.where(dy < length, np.sin(math.pi*np.minimum(dy/length, 1))**.8, 0)
            stains += np.exp(-(dx/rng.uniform(2, 8))**2) * run * rng.uniform(24, 43)
        field -= stains
        field += cloud(n, rng, 8, steps=3)
    im = to_image(base + field[..., None]*[1.04, 1., .86]
                  + temperature[..., None]*[5., -.5, -7.])
    p = Paint(im)
    cracks(p, rng, 16 if dirty else 5, base-12, 52 if dirty else 53)
    shapes = []
    centers = [(91, 122), (375, 289), (206, 455), (462, 63), (300, 150), (140, 330)]
    if dirty:
        # Tres grupos assimetricos; o miolo superior continua amplamente limpo.
        centers = [(rng.gauss(cx, sx) % n, rng.gauss(cy, sy) % n)
                   for cx, cy, sx, sy, count in
                   ((28, 455, 46, 47, 9), (438, 420, 50, 45, 10), (8, 48, 35, 38, 5))
                   for _ in range(count)]
    for i, (x, y) in enumerate(centers):
        size = (rng.uniform(25, 45) if i % 5 == 0 else rng.uniform(65, 90)) if dirty else rng.uniform(45, 85)
        aspect = rng.uniform(.38, .77)
        rx, ry = size/2, size*aspect/2
        if i % 2:
            rx, ry = ry, rx
        shape = organic_patch(rng, x, y, rx, ry)
        shapes.append((x, y, shape))
        # Pequenas fissuras nascidas na borda do descascado.
        tip = shape[rng.randrange(len(shape))]
        dx, dy = tip[0]-x, tip[1]-y
        p.line([tip, (tip[0]+dx*.23, tip[1]+dy*.2),
                (tip[0]+dx*.36+3, tip[1]+dy*.32)], tone(base, -32))
    mask_im = Image.new('L', (n, n))
    for _, _, shape in shapes:
        Paint(mask_im).poly(shape, 255)
    mask = np.asarray(mask_im).astype(bool)
    assert mask.mean() <= (.18 if dirty else .09)
    brick = Image.new('RGB', (n, n), tone(base, -42))
    bp = Paint(brick)
    for row in range(32):
        y = row*16
        offset = (row % 2)*16
        for col in range(16):
            x = col*32+offset
            b = np.array((151, 126, 115) if dirty else (174, 139, 126)) + rng.choice((-7, 0, 6))
            bp.poly([(x+1, y+2), (x+29, y+2), (x+30, y+14), (x+2, y+14)], color(b))
            bp.line([(x+2, y+3), (x+28, y+3)], color(b+[12, 10, 6]))
    a = np.array(im)
    a[mask] = np.asarray(brick)[mask]
    top = mask & ~np.roll(mask, 2, axis=0)
    bottom = np.roll(mask, 1, axis=0) & ~mask
    a[top] = tone(base, -60)
    a[bottom] = tone(base, 12)
    im = to_image(a)
    specks(Paint(im), rng, 150 if dirty else 65, base, -27 if dirty else -20)
    return im, {'tijolo_pct': 100*mask.mean()}


def organic_patch(rng, x, y, rx, ry):
    """Contorno proprio por ruido angular correlacionado e rotacao independente."""
    count = rng.randrange(28, 45)
    phases = [rng.uniform(0, math.tau) for _ in range(4)]
    angle = rng.uniform(-.65, .65)
    ca, sa = math.cos(angle), math.sin(angle)
    points = []
    for i in range(count):
        a = i*math.tau/count
        radius = 1 + sum(w*math.sin(k*a+phase) for k, w, phase in
                         zip((2, 3, 5, 9), (.19, .16, .10, .055), phases))
        u, v = math.cos(a)*radius, math.sin(a)*radius
        points.append((u*ca-v*sa, u*sa+v*ca))
    a = np.array(points)
    # Dimensoes finais controladas, mesmo depois de rotacionar o contorno.
    a = (a-(a.max(axis=0)+a.min(axis=0))/2)/np.ptp(a, axis=0)
    return list(map(tuple, a*[rx*2, ry*2]+[x, y]))


def wood(n, base, rng, bark=False, door=False):
    y, x = np.mgrid[:n, :n]
    bend = 3*np.sin(math.tau*y/n)+1.4*np.sin(2*math.tau*y/n+.8)
    field = 4*np.cos(math.tau*(x+bend)*5/n)+2*np.cos(math.tau*(x+bend)*11/n)
    im = base_image(base, field)
    p = Paint(im)
    positions = np.cumsum([rng.uniform(8, 14) for _ in range(30)])
    positions = positions[positions < n]
    for i, xx in enumerate(positions):
        phase = rng.uniform(0, math.tau)
        pts = [(xx+3*math.sin(yy*math.tau/n+phase)+1.5*math.sin(yy*math.tau*2/n+.4), yy)
               for yy in range(n+1)]
        dark = -13 if door else (-37 if bark else -24)
        p.line(pts, tone(base, dark), 3 if bark and i % 3 == 0 else 1)
        if i % 3 == 0 or bark:
            p.line([(px+2, py) for px, py in pts], tone(base, 10 if door else 17), 2 if bark else 1)
        if i % 2 == 0:
            start = rng.randrange(n)
            part = [(xx-3+3*math.sin(yy*math.tau/n+phase)+1.5*math.sin(yy*math.tau*2/n+.4), yy)
                    for yy in range(start, start+100)]
            p.line(part, tone(base, dark*.6))
    if not door:
        for _ in range(2):
            cx, cy = rng.randrange(n), rng.randrange(n)
            for rx, ry, value in ((10, 24, -20), (7, 18, 15), (5, 12, -26), (2, 6, -34)):
                p.oval(cx, cy, rx, ry, tone(base, value), ring=True)
        for _ in range(3 if not bark else 11):
            cx, cy = rng.randrange(n), rng.randrange(n)
            p.line([(cx, cy), (cx+1, cy+13), (cx-1, cy+30), (cx+2, cy+44)], tone(base, -38), 1)
    if door:
        shapes = []
        centers = [(40, 30), (72, 55), (40, 91), (170, 170),
                   (205, 195), (170, 231), (125, 105), (132, 145)]
        # Espacos dentro dos grupos impedem que oito lascas virem quatro ilhas.
        for i, (gx, gy) in enumerate(centers):
            cx, cy = gx+rng.uniform(-4, 4), gy+rng.uniform(-4, 4)
            rx, ry = rng.uniform(4, 7), rng.uniform(12, 24)
            if i in (1, 6):
                rx, ry = 3, 9
            shapes.append((cx, cy, organic_patch(rng, cx, cy, rx, ry)))
        mask = coverage_mask(n, shapes, .04)
        a = np.array(im)
        underlying = np.array((143, 119, 93))+field[..., None]
        a[mask] = np.uint8(underlying[mask])
        edge = np.roll(mask, 1, axis=1) & ~mask
        a[edge] = tone(base, 24)
        return to_image(a), {'madeira_exposta_pct': 100*mask.mean()}
    return im, {}


def voronoi(n, rng, columns, rows):
    """Voronoi periodico com centros estratificados e distancias reais em px."""
    y, x = np.mgrid[:n, :n]
    first = np.full((n, n), np.inf)
    second = first.copy()
    labels = np.zeros((n, n), int)
    centers = []
    for j in range(rows):
        for i in range(columns):
            cx = (i+rng.uniform(.15, .85))*n/columns
            cy = (j+rng.uniform(.15, .85))*n/rows
            dx = (x-cx+n/2) % n-n/2
            dy = (y-cy+n/2) % n-n/2
            dist = dx*dx+dy*dy
            nearer = dist < first
            second = np.where(nearer, first, np.minimum(second, dist))
            labels = np.where(nearer, len(centers), labels)
            first = np.minimum(first, dist)
            centers.append((cx, cy))
    return labels, np.sqrt(second)-np.sqrt(first), centers


def charred(n, base, rng):
    # Celulas de 18-24 x 55-80 px, fileiras desencontradas ao longo da fibra.
    y, x = np.mgrid[:n, :n]
    first = np.full((n, n), np.inf)
    second = first.copy()
    labels = np.zeros((n, n), int)
    count = 0
    for j in range(4):
        for i in range(12):
            cx = (i+(j % 2)*.5+rng.uniform(.18, .82))*n/12
            cy = (j+rng.uniform(.12, .88))*n/4
            dx, dy = (x-cx+n/2) % n-n/2, (y-cy+n/2) % n-n/2
            dist = dx*dx+(dy/3.2)**2
            near = dist < first
            second = np.where(near, first, np.minimum(second, dist))
            labels = np.where(near, count, labels)
            first = np.minimum(first, dist)
            count += 1
    palette = np.array([tone(base, v) for v in (-4, 1, 7, 12)], float)
    a = palette[np.array([rng.randrange(4) for _ in range(count)])[labels]]
    gap = np.sqrt(second)-np.sqrt(first)
    a[gap < 2.1] = (45, 48, 50)
    edge = (gap >= 2.1) & (gap < 3.2) & (gap-np.roll(gap, 1, axis=1) > .4)
    a[edge] = tone(base, 15)
    bend = 2*np.sin(math.tau*y/n)+np.sin(2*math.tau*y/n)
    phase = math.tau*(x+bend)/n
    # Faixas de madeira apenas tostada, sem a malha transversal de carvao.
    intact = np.sin(phase*3+.4)+.35*np.sin(phase*5) > .73
    grain = 5*np.cos(phase*29)+3*np.cos(phase*43)
    fiber_surface = base + (grain+3)[..., None]*[.9, .95, .8]
    a[intact] = fiber_surface[intact]
    fiber = (np.sin(phase*36) > .94) & (gap > 3)
    a[fiber] -= (7, 6, 4)
    red = (gap < 1.2) & ~intact & (cloud(n, rng, 1) > .22)
    a[red] = (87, 61, 53)
    return to_image(a), {'fibra_sem_celulas_pct': 100*intact.mean()}


def stone(n, base, rng, dark=False):
    labels, _, centers = voronoi(n, rng, 4, 3)
    # Variacao entre facetas <=5%; sem argamassa nem grade de blocos.
    levels = [rng.choice((-8, -3, 2, 7)) for _ in centers]
    palette = np.array([tone(base, v) for v in levels])
    if dark:
        palette = np.clip(palette.astype(float)+[-3, 0, 5], 0, 255).astype(np.uint8)
    a = palette[labels].astype(float)
    # Juntas/fissuras em ~60% das divisas entre facetas: escuro na divisa, chanfro claro logo abaixo/à direita.
    keep = {i: rng.random() < .6 for i in range(len(centers) ** 2)}
    for axis in (0, 1):
        nb = np.roll(labels, -1, axis=axis)
        edge = labels != nb
        pair = np.minimum(labels, nb) * len(centers) + np.maximum(labels, nb)
        edge &= np.vectorize(lambda k: keep.get(int(k), False))(pair)
        a[edge] = tone(base, -34)
        a[np.roll(edge, 1, axis=axis) & ~edge] = tone(base, 12)
    im = to_image(a)
    p = Paint(im)
    for _ in range(11):
        x, y = rng.randrange(n), rng.randrange(n)
        w = rng.randrange(5, 15)
        p.poly([(x, y), (x+w, y-2), (x+w-3, y+3), (x+2, y+5)], tone(base, -19))
        p.line([(x+2, y+5), (x+w-3, y+3)], tone(base, 14))
    specks(p, rng, 65, base, -33)
    for _ in range(4):
        x, y = rng.randrange(n), rng.randrange(n)
        p.poly(blob(rng, x, y, 3, 2, 8), (178, 187, 142) if not dark else (151, 164, 134))
        p.line([(x-1, y-1), (x+1, y-1)], (205, 209, 165))
    return im, {}


def roof(n, base, rng):
    im = Image.new('RGB', (n, n), tone(base, -21))
    p = Paint(im)
    for row in range(4):
        top = row*64
        widths = [rng.uniform(.88, 1.12) for _ in range(6)]
        edges = np.concatenate(([0], np.cumsum(widths)/sum(widths)*n))
        edges += (row % 2)*n/12
        for i in range(6):
            left, right = round(edges[i]), round(edges[i+1])-1
            level = rng.choice((-7, -3, 1, 5, 8))
            # Luz embaixo; as duas primeiras linhas recebem sombra da telha acima.
            for yy in range(64):
                value = level+(yy/63-.5)*9
                p.line([(left, top+yy), (right, top+yy)], tone(base, value))
            p.line([(left, top+2), (left, top+62)], tone(base, level-16))
            p.line([(left+2, top+4), (left+2, top+60)], tone(base, level+9))
            p.line([(left+1, top+63), (right, top+63)], tone(base, level+20))
            p.line([(left, top), (right, top)], tone(base, -27), 2)
            # Pinceladas quebradas de ardosia, sem ruido.
            for _ in range(2):
                xx = rng.randint(left+5, max(left+5, right-9))
                yy = top+rng.randint(12, 48)
                p.line([(xx, yy), (xx+2, yy+8), (xx+1, yy+14)], tone(base, level-7))
        for i in rng.sample(range(6), 2):
            xx = round(edges[i+1])-2
            p.poly([(xx-5, top+63), (xx, top+57), (xx+1, top+63)], tone(base, -26))
            p.line([(xx-6, top+62), (xx-1, top+57)], tone(base, 12))
    for _ in range(8):
        x, y = 112+rng.randrange(13), 120+rng.randrange(7)
        p.oval(x, y, 3, 2, rng.choice(((112, 139, 100), (141, 159, 109), (160, 175, 120))))
    return im, {}


def ground(n, base, rng, earth=False):
    im = base_image(base, cloud(n, rng, 10 if earth else 7, steps=4))
    p = Paint(im)
    for _ in range(58 if earth else 85):
        x, y = rng.randrange(n), rng.randrange(n)
        w = rng.randint(2, 5 if earth else 4)
        c = np.array((142, 149, 151)) if earth else base-22
        c += rng.choice((-8, 0, 7))
        p.poly([(x, y), (x+w-1, y-1), (x+w, y+1), (x+1, y+2)], color(c))
        p.line([(x, y), (x+w-2, y-1)], color(c+22))
    if earth:
        cracks(p, rng, 4, base, 19)
        for _ in range(6):
            x, y = rng.randrange(n), rng.randrange(n)
            p.line([(x-3, y-5), (x, y), (x+1, y-7)], (132, 153, 102))
            p.line([(x, y), (x+4, y-3)], (161, 174, 117))
    specks(p, rng, 48, base, -18)
    return im, {}


def greenery(n, base, rng, moss=False):
    im = Image.new('RGB', (n, n), tone(base, -31))
    p = Paint(im)
    # Centros estratificados com jitter: cobertura homogenea sem ilhas solitarias.
    spacing = 12 if moss else 8
    count = round(n/spacing)
    centers = [((i+rng.random())*n/count, (j+rng.random())*n/count)
               for j in range(count) for i in range(count)]
    rng.shuffle(centers)
    palette = [tone(base, v) for v in (-18, -5, 9, 22)]
    grouping = cloud(n, rng, 1., steps=0)
    for x, y in centers:
        # Massas maiores unem as folhas: o detalhe nao vira confete aleatorio.
        shade = int(np.clip(round(1+grouping[int(y) % n, int(x) % n]*2.5+rng.uniform(-.35, .35)), 0, 2))
        if moss:
            rx, ry = rng.randint(7, 13), rng.randint(5, 9)
            p.oval(x, y, rx, ry, palette[shade])
            p.oval(x-rx*.65, y+ry*.2, rx*.5, ry*.6, palette[shade])
            p.oval(x+rx*.65, y+ry*.2, rx*.5, ry*.6, palette[shade])
            p.line([(x-rx*.6, y-ry*.45), (x-2, y-ry*.7), (x+rx*.4, y-ry*.5)], palette[shade+1], 2)
            if rng.random() < .4:
                xx, yy = x+rng.uniform(-rx*.5, rx*.5), y+rng.uniform(-ry*.4, ry*.5)
                p.line([(xx, yy), (xx+1, yy)], tone(base, 23))
        else:
            length = rng.uniform(9, 18)
            half = length/2
            width = length*rng.uniform(.23, .35)
            angle = rng.uniform(-math.pi, math.pi)
            ca, sa = math.cos(angle), math.sin(angle)
            def pt(u, v):
                return (x+u*ca-v*sa, y+u*sa+v*ca)
            points = [pt(-half, 0), pt(-half*.45, -width*.8), pt(half*.35, -width),
                      pt(half, 0), pt(half*.25, width*.7), pt(-half*.55, width*.7)]
            p.poly(points, palette[shade])
            # Aresta que olha para cima na imagem, independente da rotacao.
            top = sorted(range(6), key=lambda i: points[i][1])[:3]
            for i in range(6):
                if i in top and (i+1) % 6 in top:
                    p.line([points[i], points[(i+1) % 6]], palette[shade+1])
            if rng.random() < .20:
                p.line([pt(-half*.5, 0), pt(half*.6, 0)], palette[shade+1])
    return im, {}


def canvas(n, base, rng):
    y, x = np.mgrid[:n, :n]
    weave = ((x % 4 < 2).astype(float)-(y % 4 < 2).astype(float))*3
    stains = np.zeros((n, n))
    for _ in range(2):
        cx, cy = rng.randrange(n), rng.randrange(n)
        dx, dy = (x-cx+n/2) % n-n/2, (y-cy+n/2) % n-n/2
        radius = np.sqrt((dx/45)**2+(dy/28)**2)
        stains -= 5*np.exp(-radius**2)+2*np.exp(-((radius-1)/.17)**2)
    im = base_image(base, weave+stains+cloud(n, rng, 2))
    p = Paint(im)
    p.line([(0, 127), (n, 127)], tone(base, -9))
    for xx in range(0, n, 8):
        p.line([(xx+1, 125), (xx+4, 125)], tone(base, -23))
        p.line([(xx+1, 124), (xx+4, 124)], tone(base, 5))
    return im, {}


def metal(n, base, rng, kind):
    if kind != 'Ferro':
        return painted_alloy(n, base, rng, kind)
    y, x = np.mgrid[:n, :n]
    if kind == 'Cobre':
        # Reflexo rosado frio; o alvo ainda e o cobre atual da tabela.
        hue = np.array([3., -2., 4.])
    else:
        hue = np.zeros(3)
    bands = np.cos(math.tau*(x+6*np.sin(math.tau*y/n))/n*2+.4)
    field = bands*9+cloud(n, rng, 3)
    im = base_image(base+hue, field)
    if kind == 'Ferro':
        a = np.array(im, float)
        for _ in range(30):
            cx, cy = rng.randrange(n), rng.randrange(n)
            dx, dy = (x-cx+n/2) % n-n/2, (y-cy+n/2) % n-n/2
            r2 = (dx/7)**2+(dy/5)**2
            dab = 6*np.exp(-r2)-10*np.exp(-((dx+2)/6)**2-((dy-2)/4)**2)
            a += dab[..., None]*[.8, 1., 1.1]
        dx = (x-31+n/2) % n-n/2
        a -= (np.exp(-(dx/3)**2)*(1+np.sin(math.tau*y/n))*3)[..., None]
        im = to_image(a)
    p = Paint(im)
    for _ in range(6):
        cx, cy = rng.randrange(n), rng.randrange(n)
        p.poly(flake(rng, cx, cy, rng.uniform(3, 7), rng.uniform(3, 7), 14), tone(base, -17))
    shapes = []
    count = 12 if kind == 'Cobre' else 7
    for _ in range(count):
        cx, cy = rng.randrange(n), rng.randrange(n)
        shapes.append((cx, cy, flake(rng, cx, cy, rng.uniform(2, 6), rng.uniform(2, 7), 18)))
    fraction = {'Latao': .012, 'Cobre': .06, 'Ferro': .025}[kind]
    mask = coverage_mask(n, shapes, fraction)
    a = np.array(im)
    c = np.array((118, 164, 147)) if kind != 'Ferro' else np.array((133, 92, 79))
    a[mask] = c
    inner = mask & np.roll(mask, 2, axis=0) & np.roll(mask, 2, axis=1)
    a[inner] = c+np.array((9, 10, 5))
    im = to_image(a)
    p = Paint(im)
    for _ in range(9):
        cx, cy = rng.randrange(n), rng.randrange(n)
        length = rng.randrange(4, 14)
        p.line([(cx, cy), (cx+length, cy-2)], tone(base, -15))
        if rng.random() < .4:
            p.line([(cx+1, cy+1), (cx+length-1, cy-1)], tone(base, 12))
    return im, {('ferrugem_pct' if kind == 'Ferro' else 'patina_pct'): 100*mask.mean()}


def painted_alloy(n, base, rng, kind):
    y, x = np.mgrid[:n, :n]
    u = (x+3*np.sin(math.tau*y/n))/n
    # Dois reflexos com patamares pintados e transicoes suaves, periodicos.
    bands = np.cos(math.tau*u*2+.4)
    light = np.maximum(0, bands)**3
    field = 26*light-12*np.maximum(0, -bands)+cloud(n, rng, 3)
    a = base + field[..., None]*[1., .93, .76]
    oxide = np.maximum(0, cloud(n, rng, 1)-.12)*30
    a -= oxide[..., None]*[.95, .78, .90]
    shapes = []
    centers = [(25, 88), (44, 102)] if kind == 'Cobre' else [(31, 99)]
    for cx, cy in centers:
        cx, cy = cx+rng.uniform(-5, 5), cy+rng.uniform(-5, 5)
        shapes.append((cx, cy, organic_patch(rng, cx, cy,
                       rng.uniform(7, 12), rng.uniform(7, 14))))
    mask = coverage_mask(n, shapes, .048 if kind == 'Cobre' else .012)
    patina = np.array((105, 145, 123) if kind == 'Cobre' else (134, 151, 107))
    a[mask] = patina
    inner = mask & np.roll(mask, 2, axis=0) & np.roll(mask, 2, axis=1)
    a[inner] = patina+[10, 12, 7]
    im = to_image(a)
    p = Paint(im)
    for _ in range(6):
        cx, cy = rng.randrange(n), rng.randrange(n)
        length = rng.randrange(4, 14)
        p.line([(cx, cy), (cx+length, cy-2)], tone(base, -18))
    return im, {'patina_pct': 100*mask.mean()}


def calibrate(im, target):
    """Preserva marcas; corrige apenas media sRGB, incluindo clipping de luz."""
    a = np.array(im, float)
    for _ in range(24):
        a = np.clip(a+(target-a.mean(axis=(0, 1))), 0, 255)
    # Piso de Y' conservador, aplicado so se necessario.
    luminance = a @ LUMA
    a += np.maximum(0, 39-luminance)[..., None]
    return to_image(a)


def generate(name):
    n, _, hex_color = SPECS[name]
    base = rgb(hex_color)
    # Preservar a pedra escura aprovada; cobre segue o alvo bronze quente.
    if name == 'PedraEscura':
        base += (-6, 0, 9)
    rng = random.Random('brass-souls:tex01:v1:'+name)
    if name in ('Reboco', 'RebocoSujo'):
        im, measures = plaster(n, base, rng, name == 'RebocoSujo')
    elif name in ('Madeira', 'MadeiraClara', 'Tronco', 'Porta', 'PortaEscura'):
        im, measures = wood(n, base, rng, name == 'Tronco', name.startswith('Porta'))
    elif name == 'MadeiraQueimada':
        im, measures = charred(n, base, rng)
    elif name.startswith('Pedra'):
        im, measures = stone(n, base, rng, name == 'PedraEscura')
    elif name == 'Telhado':
        im, measures = roof(n, base, rng)
    elif name in ('Rejunte', 'Terra'):
        im, measures = ground(n, base, rng, name == 'Terra')
    elif name in ('Musgo', 'Folha', 'Folha2'):
        im, measures = greenery(n, base, rng, name == 'Musgo')
    elif name == 'Lona':
        im, measures = canvas(n, base, rng)
    else:
        im, measures = metal(n, base, rng, name)
    # Reforço de leitura (25/11): com o contraste original a textura sumia no jogo (desvio de 4-8 em 255).
    k = CONTRAST.get(name)
    if k:
        a = np.asarray(im, float)
        m = a.mean(axis=(0, 1))
        im = to_image(m + (a - m) * k)
    return calibrate(im, base), measures


CONTRAST = {'Reboco': 1.5, 'RebocoSujo': 1.2, 'Madeira': 1.8, 'MadeiraClara': 1.8, 'Tronco': 1.4,
            'Porta': 1.5, 'PortaEscura': 1.5, 'Pedra': 2.2, 'PedraEscura': 2.2, 'Telhado': 1.9,
            'Rejunte': 1.8, 'Terra': 1.6}


def validate(name, im):
    n, _, hex_color = SPECS[name]
    assert im.mode == 'RGB' and im.size == (n, n), (name, im.mode, im.size)
    a = np.asarray(im).astype(float)
    mean = a.mean(axis=(0, 1))
    delta = ((mean @ LUMA)/(rgb(hex_color) @ LUMA)-1)*100
    below = float(np.mean(a @ LUMA < 255*.15)*100)
    assert abs(delta) <= 5, (name, delta)
    assert below == 0, (name, below)
    # Continuidade de gradientes: valor de borda nao precisa ser duplicado.
    seam_x = float(np.abs(a[:, 0]-a[:, -1]).mean())
    seam_y = float(np.abs(a[0]-a[-1]).mean())
    interior_x = float(np.abs(np.diff(a, axis=1)).mean())
    interior_y = float(np.abs(np.diff(a, axis=0)).mean())
    return {'material': name, 'px': n,
            'media_sRGB': ', '.join(f'{v:.2f}' for v in mean),
            'delta_Y_pct': f'{delta:+.3f}', 'abaixo_15_pct': f'{below:.3f}',
            'borda_U': f'{seam_x:.3f}', 'interior_U': f'{interior_x:.3f}',
            'borda_V': f'{seam_y:.3f}', 'interior_V': f'{interior_y:.3f}'}


def repeat(im, width, height):
    dest = Image.new('RGB', (width, height))
    for y in range(0, height, im.height):
        for x in range(0, width, im.width):
            dest.paste(im, (x, y))
    return dest


def sheets(images):
    font = ImageFont.load_default(size=18)
    small = ImageFont.load_default(size=14)
    # 256 px por tile, 2x2, sem linhas sobre as emendas.
    for scale in (False, True):
        sheet = Image.new('RGB', (4*536, 5*574+66), (34, 40, 47))
        d = ImageDraw.Draw(sheet)
        title = ('ESCALA: cada janela = 2 x 2 m; 256 px de exibicao / m. Telhado: escala somente U.'
                 if scale else 'TILE: 2 x 2 repeticoes por material; 256 px por tile; filtro NEAREST.')
        d.text((12, 12), title, font=font, fill=(233, 236, 229))
        d.text((12, 38), 'Cores sRGB sem iluminacao. Sem blur, sem normal map. Topo do telhado = cumeeira.', font=small, fill=(184, 197, 203))
        for i, (name, im) in enumerate(images.items()):
            x, y = (i % 4)*536+12, (i//4)*574+72
            n, meters, _ = SPECS[name]
            d.text((x, y), name, font=font, fill=(241, 239, 223))
            if scale:
                size = round(meters*256)
                th = 256 if name == 'Telhado' else size
                tile = im.resize((size, th), NEAREST)
                text = (f'U = 1.8 m; V = 4 fileiras (altura nao definida)' if name == 'Telhado'
                        else f'{n/meters:.1f} px/m | tile {meters:g} m | janela 2 m')
            else:
                tile = im.resize((256, 256), NEAREST)
                text = f'{n} x {n} RGB | '+('4 fileiras x 6 telhas' if name == 'Telhado' else f'tile {meters:g} m')
            d.text((x, y+24), text, font=small, fill=(182, 199, 205))
            sheet.paste(repeat(tile, 512, 512), (x, y+46))
        sheet.save(REVIEW / ('contato_escala.png' if scale else 'contato_tile.png'))
    # Grupos menores para inspecao sem reducao automatica de uma folha enorme.
    names = list(images)
    for start in range(0, len(names), 4):
        group = Image.new('RGB', (1048, 1120), (34, 40, 47))
        d = ImageDraw.Draw(group)
        for i, name in enumerate(names[start:start+4]):
            x, y = (i % 2)*524+6, (i//2)*560+6
            d.text((x, y), name+' | 2 x 2', font=font, fill=(241, 239, 223))
            tile = images[name].resize((256, 256), NEAREST)
            group.paste(repeat(tile, 512, 512), (x, y+32))
        group.save(REVIEW / f'detalhe_{start//4+1:02d}.png')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('materiais', nargs='*', help='Nomes da tabela, ex.: Reboco Telhado')
    args = parser.parse_args()
    lookup = {name.lower(): name for name in SPECS}
    unknown = [s for s in args.materiais if s.lower() not in lookup]
    if unknown:
        parser.error('Material desconhecido: '+', '.join(unknown)+'. Opcoes: '+', '.join(SPECS))
    selected = list(dict.fromkeys(lookup[s.lower()] for s in args.materiais)) if args.materiais else list(SPECS)
    OUT.mkdir(parents=True, exist_ok=True)
    REVIEW.mkdir(parents=True, exist_ok=True)
    measures = {}
    for name in selected:
        im, measures[name] = generate(name)
        validate(name, im)
        im.save(OUT / f'Vil_{name}.png')
    images, rows = {}, []
    print("Luminancia de pintura Y' Rec.709 em sRGB; delta relativo ao alvo.")
    print('Material | tamanho RGB | media sRGB | delta Y (%) | abaixo 15% (%)')
    for name in SPECS:
        path = OUT / f'Vil_{name}.png'
        if not path.exists():
            continue
        with Image.open(path) as source:
            images[name] = source.copy()
        row = validate(name, images[name])
        rows.append(row)
        print(f"{name:17} | {row['px']} x {row['px']} | {row['media_sRGB']} | {row['delta_Y_pct']} | {row['abaixo_15_pct']}")
    with (REVIEW / 'checagem.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for name, stats in measures.items():
        if stats:
            print(name, ' | '.join(f'{k}={v:.3f}%' for k, v in stats.items()))
    sheets(images)
    print('Revisao:', REVIEW)


if __name__ == '__main__':
    main()
