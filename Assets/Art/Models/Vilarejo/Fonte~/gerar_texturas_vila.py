"""Pintura densa do vilarejo com ArtSource/Pincel: Python 3, NumPy e Pillow.

python gerar_texturas_vila.py                       # 28 existentes + 11 Marcos; preservar albedos existentes
python gerar_texturas_vila.py Reboco Telhado_B      # nomes opcionais + revisao

Familias por cor do esboco e sementes independentes. Unidades em metros por face:
V e a direcao das tabuas; telhas seguem V, em quatro fileiras alinhadas as ripas.
Os layouts periodicos de tabuas, pedras, telhas e frestas sao mascaras;
todo preenchimento e pintado pincelada por pincelada, opaco, sem ruido por
pixel, blur ou degrade. SS vem do motor aprovado. Nenhum .meta e gerado.
calibrate corrige a media sRGB; validate mede Y' Rec.709 (0-255), piso de
15%, desvio e emendas. Variantes mantem a luminancia media da A (+/-3%).
Somente os PNG em Materiais, folhas/CSV em .boss/tex e vila_ab.png sao gravados.
"""

from pathlib import Path
import argparse
import colorsys
import csv
import json
import math
import random
import sys
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[5]
# A importacao nao deve criar __pycache__ no motor, que e somente leitura.
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / 'ArtSource' / 'Pincel'))
import pincel
from pincel import family, lavender, Canvas, scatter, recolor
import gerar_texturas_vila_esboco as antigo

SS = getattr(pincel, 'SS', 2)
OUT = Path(__file__).resolve().parent.parent / 'Materiais'
REVIEW = ROOT / '.boss' / 'tex'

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
NEW_SPECS = {
    'Basalto': (256, 2., '#69656C'), 'BasaltoMedio': (256, 2., '#79767C'),
    'BasaltoClaro': (256, 2., '#898489'), 'PedraEntalhe': (256, 1., '#A29BA0'),
    'BronzeVelho': (128, .5, '#AD8E61'), 'FerroPortao': (128, .5, '#595961'),
    'Ferrugem': (128, .5, '#A67C61'), 'Patina': (128, .5, '#7CADA2'),
    'Estandarte': (256, 1., '#95383F'), 'Domo': (256, 1., '#59B3AD'),
    'Cera': (128, .5, '#E5DFCE'),
}
SPECS.update(NEW_SPECS)
LUMA = np.array([.2126, .7152, .0722])
NEAREST = Image.Resampling.NEAREST


def rgb(hex_color):
    return np.array([int(hex_color[i:i+2], 16) for i in (1, 3, 5)], float)


def color(values):
    return tuple(int(v) for v in np.clip(np.rint(values), 0, 255))


def to_image(values):
    return Image.fromarray(np.uint8(np.clip(np.rint(values), 0, 255)))


class Paint:
    """Poligonos apenas para mascaras estruturais, com wrap inteiro."""
    def __init__(self, image):
        self.n = image.width
        self.d = ImageDraw.Draw(image)

    def poly(self, points, fill):
        points = [(round(x), round(y)) for x, y in points]
        for ox in (-self.n, 0, self.n):
            for oy in (-self.n, 0, self.n):
                p = [(x+ox, y+oy) for x, y in points]
                self.d.polygon(p, fill=fill)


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


def organic_patch(rng, x, y, rx, ry):
    """Contorno angular do descascado, sem campo de ruido no preenchimento."""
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


def calibrate(im, target, saturation_limit=None):
    """Preserva marcas; corrige apenas media sRGB, incluindo clipping de luz."""
    a = np.array(im, float)
    for _ in range(24):
        a = np.clip(a+(target-a.mean(axis=(0, 1))), 0, 255)
    # Piso de Y' conservador, aplicado so se necessario.
    luminance = a @ LUMA
    a += np.maximum(0, 39-luminance)[..., None]
    if saturation_limit is not None:
        # Teto de saturacao medido nos PNG anteriores. Uma unica mistura
        # cromatica global preserva Y' de cada pixel e todas as pinceladas.
        gray = (a @ LUMA)[..., None]
        lo, hi = 0., 1.
        for _ in range(18):
            factor = (lo+hi)/2
            candidate = np.asarray(to_image(gray+(a-gray)*factor), float)
            maximum = candidate.max(axis=2)
            saturation = np.divide(maximum-candidate.min(axis=2), maximum,
                                   out=np.zeros_like(maximum), where=maximum > 0).mean()
            if saturation <= saturation_limit:
                lo = factor
            else:
                hi = factor
        a = gray+(a-gray)*lo
    return to_image(a)


VARIANT_NAMES = ('Reboco', 'RebocoSujo', 'Madeira', 'Telhado')


def shifted_base(name, variant):
    """Deslocamento HSV pedido; normaliza Y' para a mesma media da A."""
    base = rgb(SPECS[name][2])
    h, s, v = colorsys.rgb_to_hsv(*(base / 255))
    if name == 'Telhado':
        h += (10 if variant == 'B' else -12) / 360
    elif variant == 'B':
        h -= 4 / 360
        s *= 1.04
    else:
        s *= .95
        v *= 1.03
    shifted = np.array(colorsys.hsv_to_rgb(h % 1, min(s, 1), min(v, 1))) * 255
    shifted *= (base @ LUMA) / (shifted @ LUMA)
    return '#%02X%02X%02X' % color(shifted)


for _name in VARIANT_NAMES:
    for _variant in ('B', 'C'):
        SPECS[f'{_name}_{_variant}'] = (*SPECS[_name][:2], shifted_base(_name, _variant))

# Contraste nasce dos degraus HSV, nunca de multiplicacao da imagem pronta.
VALUE_STEP = {
    'Reboco': .042, 'RebocoSujo': .029,
    'Madeira': .038, 'MadeiraClara': .038, 'MadeiraQueimada': .038,
    'Porta': .038, 'PortaEscura': .038, 'Tronco': .034,
    'Pedra': .046, 'PedraEscura': .046, 'Telhado': .043,
    'Rejunte': .045, 'Terra': .045,
    'Musgo': .045, 'Folha': .045, 'Folha2': .045,
    'Lona': .025, 'Latao': .02, 'Cobre': .02, 'Ferro': .02,
}
STD_RANGE = {
    **dict.fromkeys(('Reboco', 'RebocoSujo'), (7, 12)),
    **dict.fromkeys(('Madeira', 'MadeiraClara', 'MadeiraQueimada', 'Porta', 'PortaEscura', 'Tronco'), (9, 16)),
    'Pedra': (10, 18), 'PedraEscura': (10, 18), 'Telhado': (9, 16),
    **dict.fromkeys(('Rejunte', 'Terra', 'Musgo', 'Folha', 'Folha2'), (8, 14)),
    'Lona': (5, 9), 'Latao': (6, 12), 'Cobre': (6, 12), 'Ferro': (6, 12),
}
VALUE_STEP.update(dict.fromkeys(NEW_SPECS, .035))
VALUE_STEP.update({'PedraEntalhe': .028, 'Estandarte': .025, 'Domo': .015, 'Cera': .025})
STD_RANGE.update({**dict.fromkeys(('Basalto', 'BasaltoMedio', 'BasaltoClaro'), (8, 14)),
                  'PedraEntalhe': (6, 11), 'Estandarte': (5, 9), 'Domo': (4, 8),
                  'Cera': (4, 8),
                  **dict.fromkeys(('BronzeVelho','FerroPortao','Ferrugem','Patina'), (6,12))})
# Medias HSV dos 20 PNG antes desta repintura (arredondadas para baixo).
# Variantes usam este teto proporcional ao deslocamento da propria base.
SATURATION_LIMIT = {
    'Reboco': .18742, 'RebocoSujo': .12300, 'Madeira': .42869,
    'MadeiraClara': .41272, 'MadeiraQueimada': .20541,
    'Porta': .51103, 'PortaEscura': .53180, 'Tronco': .34720,
    'Pedra': .12496, 'PedraEscura': .05575, 'Telhado': .31826,
    'Rejunte': .13507, 'Terra': .23916, 'Musgo': .39637,
    'Lona': .09202, 'Folha': .40028, 'Folha2': .41036,
    'Latao': .42053, 'Cobre': .44141, 'Ferro': .07499,
}


def saturation_limit(name):
    kind = name.split('_')[0]
    base_s = colorsys.rgb_to_hsv(*(rgb(SPECS[kind][2])/255))[1]
    variant_s = colorsys.rgb_to_hsv(*(rgb(SPECS[name][2])/255))[1]
    return SATURATION_LIMIT.get(kind, min(1., base_s+.06))*variant_s/base_s


class Brush:
    """Camadas do mesmo material: base chapada + Canvas recortado por mascara.

    scatter conta a area real de cada mascara e os inicios sao amostrados
    dentro dela. Coordenadas de imagem (y para baixo) viram metros de Canvas
    (y para cima). Cores especiais, como lavender, continuam sendo RGB exato.
    """
    def __init__(self, name, rng):
        self.name, self.rng = name, rng
        self.kind = name.split('_')[0]
        self.n, self.m, hex_color = SPECS[name]
        self.base = color(rgb(hex_color))
        self.palette = family(self.base, value_step=VALUE_STEP[self.kind],
                              hue_step=5 if self.kind in ('Musgo', 'Folha', 'Folha2') else 3)
        self.im = Image.new('RGB', (self.n, self.n), self.base)
        self.layer = 0
        self.count = 0
        self.height = np.zeros((self.n, self.n), np.float32)
        self.depressed = np.zeros((self.n, self.n), bool)

    def strokes(self, coverage, angle, jitter, length, width, mask=None,
                base_index=3, cross_frac=0, indices=None):
        fraction = 1 if mask is None else float(mask.mean())
        strokes = scatter(self.rng, self.m, self.palette, base_index,
                          coverage * fraction, angle, jitter, length, width,
                          cross_frac=cross_frac)
        if mask is not None:
            ys, xs = np.nonzero(mask)
            for i, st in enumerate(strokes):
                k = self.rng.randrange(len(xs))
                strokes[i] = st._replace(x_m=(xs[k]+.5)*self.m/self.n,
                                        y_m=(self.n-ys[k]-.5)*self.m/self.n)
        if indices is not None:
            strokes = [st._replace(color=self.rng.choice(indices)) for st in strokes]
        return strokes

    def paint(self, strokes, mask=None, base_index=3):
        if mask is not None and not mask.any():
            return
        c = Canvas(self.n, self.m, self.palette[base_index], supersample=SS,
                   seed=f'brass-souls:cerdas:{self.name}:{self.layer}', palette=self.palette)
        c.paint(strokes, mask=mask)
        h = c.height()
        if mask is None:
            self.height = h
        else:
            self.height[mask] = h[mask]
        self.layer += 1
        self.count += len(strokes)
        self.im.paste(c.image(), (0, 0), None if mask is None else Image.fromarray(mask))

    def joints(self, mask, index=1, amount=.20):
        # Preenchimento chapado da estrutura, fora das mascaras de superficie.
        self.depressed |= mask
        self.im.paste(lavender(self.palette[index], amount), (0, 0, self.n, self.n),
                      Image.fromarray(mask))

    def accents(self, strokes, mask=None):
        # Cores da family usam indices; lavender usa RGB sem requantizacao.
        indexed = all(isinstance(st[5], int) for st in strokes)
        c = Canvas(self.n, self.m, self.base, supersample=SS,
                   seed=f'brass-souls:detalhes:{self.name}:{self.layer}',
                   palette=self.palette if indexed else None)
        # A base desta camada e a pintura existente: composicao binaria pela
        # espessura, sem alpha/blur e sem alterar a API somente leitura do motor.
        c.paint(strokes, mask=mask)
        h = c.height()
        selected = h > 0
        self.height += h
        self.im.paste(c.image(), (0, 0), Image.fromarray(selected))
        self.layer += 1
        self.count += len(strokes)



def sketch(name):
    """Variantes usam o mesmo desenho da A, com o deslocamento HSV da receita."""
    kind, _, variant = name.partition('_')
    im = antigo.esboco(kind)
    if not variant:
        return im
    a = np.asarray(im, float) / 255
    # Aplicar a todo o esboco a mesma transformacao de shifted_base.
    hsv = np.array([colorsys.rgb_to_hsv(*c) for c in a.reshape(-1, 3)])
    if kind == 'Telhado':
        hsv[:, 0] += (10 if variant == 'B' else -12) / 360
    elif variant == 'B':
        hsv[:, 0] -= 4 / 360
        hsv[:, 1] *= 1.04
    else:
        hsv[:, 1] *= .95
        hsv[:, 2] *= 1.03
    hsv[:, 0] %= 1
    hsv[:, 1:] = np.minimum(hsv[:, 1:], 1)
    shifted = np.array([colorsys.hsv_to_rgb(*c) for c in hsv]).reshape(a.shape)*255
    base = rgb(SPECS[kind][2])
    h, sat, v = colorsys.rgb_to_hsv(*(base/255))
    if kind == 'Telhado':
        h += (10 if variant == 'B' else -12)/360
    elif variant == 'B':
        h -= 4/360
        sat *= 1.04
    else:
        sat *= .95
        v *= 1.03
    shifted_base_rgb = np.array(colorsys.hsv_to_rgb(h % 1, min(sat, 1), min(v, 1)))*255
    shifted *= (base @ LUMA)/(shifted_base_rgb @ LUMA)
    return to_image(shifted)


def local_difference(guide, radius=4):
    """Media toroidal apenas para detectar linhas; nunca e usada como albedo."""
    a = guide.astype(float)
    local = sum(np.roll(a, i, 0) for i in range(-radius, radius+1))/(2*radius+1)
    local = sum(np.roll(local, i, 1) for i in range(-radius, radius+1))/(2*radius+1)
    return a-local


class GuidedBrush(Brush):
    """Base chapada e pinceladas opacas: o esboco so escolhe cores/mascaras."""
    def __init__(self, name):
        # Mesmo layout e mesmas cerdas nas variantes; so a cor muda.
        kind = name.split('_')[0]
        super().__init__(name, random.Random('brass-souls:esboco:'+kind))
        self.guide = np.array(sketch(name))
        self.original = np.array(antigo.esboco(kind))
        # Carga dos pigmentos, antes de pintar: manter os recortes antigos sem
        # exceder a faixa de Y' do material. Nao multiplicar a imagem pronta.
        self.pigment_contrast = {
            'Reboco': .57, 'RebocoSujo': .44, 'Tronco': .69,
            'MadeiraQueimada': .83, 'Latao': .65, 'Cobre': .68,
        }.get(kind, 1.)
        self.pigment_center = self.guide.mean(axis=(0, 1))
        seed = 'vila-esboco:'+kind+(':2' if kind in ('Madeira','Ferro') else '')
        self.c = Canvas(self.n, self.m, self.base, seed=seed,
                        supersample=SS, value_step=VALUE_STEP[kind])

    def families(self, mask=None, count=1, step=None):
        """Uma familia por cor importante, amostrada da propria regiao antiga."""
        pixels = self.guide.reshape(-1, 3) if mask is None else self.guide[mask]
        if not len(pixels):
            return []
        order = np.argsort(pixels.astype(float) @ LUMA, kind='stable')
        groups = np.array_split(pixels[order], count)
        return [family(color(np.median(g, axis=0)),
                       value_step=VALUE_STEP[self.kind] if step is None else step)
                for g in groups if len(g)]

    def marks(self, mask, families, angle, jitter, length, width, coverage=3.,
              weights=(.25, .5, .25)):
        if not mask.any():
            return
        strokes = scatter(self.rng, self.m, families[0], 3,
                          coverage*float(mask.mean()), angle, jitter,
                          length, width, cross_frac=0)
        # Centro da pincelada dentro da mascara: recolor amostra este ponto.
        ys, xs = np.nonzero(mask)
        centered = []
        for st in strokes:
            k = self.rng.randrange(len(xs))
            a = math.radians(st.angle_deg)
            centered.append(st._replace(
                x_m=(xs[k]+.5)*self.m/self.n-.5*st.length_m*math.cos(a),
                y_m=(self.n-ys[k]-.5)*self.m/self.n-.5*st.length_m*math.sin(a)))
        colored = recolor(centered, self.guide, self.m, families, self.rng,
                          weights=weights)
        if self.pigment_contrast != 1:
            colored = [st._replace(color=color(self.pigment_center +
                       (np.array(st.color)-self.pigment_center)*self.pigment_contrast))
                       for st in colored]
        self.c.paint(colored, mask)
        self.count += len(centered)
        self.im = self.c.image()
        self.height = self.c.height()


def plaster(b, dirty=False):
    a = b.original.astype(float)
    base = antigo.rgb(antigo.SPECS[b.kind][2])
    # Cores discretas de tijolos/argamassa do HEAD recuperam o recorte exato.
    brick_colors = [np.array((151,126,115) if dirty else (174,139,126))+d+offset
                    for d in (-7,0,6) for offset in (np.zeros(3), np.array((12,10,6)))]
    brick = np.any([np.all(a == c, axis=2) for c in brick_colors], axis=0)
    mortar = np.all(a == antigo.tone(base, -42), axis=2)
    edge = np.all(a == antigo.tone(base, -60), axis=2)
    solid = ~(brick | mortar | edge)
    families = b.families(solid, count=3, step=.018 if dirty else .023)
    b.marks(solid, families, 38, 5, (.25,.6), (.07,.16), 3.)
    if dirty:
        # Escorridas: residuo escuro em relacao a massa local, fora do tijolo.
        runs = solid & ((local_difference(b.original, 12) @ LUMA) < -7)
        b.marks(runs, b.families(runs, count=3, step=.012),
                90, 2, (.04,.16), (.008,.018), 5., weights=(0,1,0))
    # Pequenas pinceladas por tijolo, recortadas pela malha antiga de 32x16 px.
    y, x = np.mgrid[:b.n,:b.n]
    labels = (y//16)*16+((x-(y//16 % 2)*16) % b.n)//32
    for label in np.unique(labels[brick]):
        mask = brick & (labels == label)
        b.marks(mask, b.families(mask, step=.015), 0, 2,
                (.045,.12), (.012,.028), 5.)
    b.marks(mortar, b.families(mortar, step=.012), 0, 2,
            (.025,.07), (.008,.015), 5.)
    b.marks(edge, b.families(edge, step=.01), 0, 5,
            (.025,.06), (.008,.015), 5.)
    b.depressed |= mortar | edge
    return {'tijolo_pct': 100*float((brick | mortar).mean())}


def wood(b, bark=False, door=False, burnt=False):
    a = b.original.astype(float)
    residual = local_difference(b.original)
    detail = np.linalg.norm(residual, axis=2) > (9 if door else 12)
    flakes = (a[:,:,0] > a[:,:,2]+15) if door else np.zeros((b.n,b.n),bool)
    solid = ~flakes
    # As tabuas/fibras sao as do esboco, verticais na imagem (eixo V).
    surface = solid & ~detail
    families = b.families(surface, count=2, step=.038)
    b.marks(solid, families, 90, 2, (.3,.9), (.02,.05) if bark else (.015,.04), 3.)
    if flakes.any():
        b.marks(flakes, b.families(flakes, step=.025), 90, 2,
                (.04,.12), (.01,.025), 5.)
    # Linhas e aneis recebem pincel fino somente no residuo do esboco.
    # Cores exatas mais frequentes incluem luz do veio, sombra e centro do no.
    colors, counts = np.unique(b.guide[detail & solid], axis=0, return_counts=True)
    important = colors[np.argsort(counts)[-10:]]
    fine = [family(c, value_step=.012) for c in important]
    b.marks(detail & solid, fine, 90, 2, (.018,.055), (.008,.015),
            7., weights=(0,1,0))
    b.depressed |= detail & ((residual @ LUMA) < -5)
    return {'madeira_exposta_pct': 100*float(flakes.mean()),
            'veio_no_pct': 100*float(detail.mean())}


def charred(b):
    # A malha carbonizada e as faixas intactas sao do mesmo esboco vertical.
    a = b.original.astype(float)
    cracks = (a @ LUMA) < 64
    intact = ~cracks
    b.marks(intact, b.families(intact, count=4, step=.025), 90, 2,
            (.12,.35), (.015,.035), 3.)
    b.marks(cracks, b.families(cracks, count=2, step=.01), 90, 2,
            (.02,.06), (.008,.015), 6., weights=(0,1,0))
    detail = np.linalg.norm(local_difference(b.original), axis=2) > 10
    b.marks(detail & intact, b.families(detail & intact, count=5, step=.012),
            90, 2, (.018,.055), (.008,.015), 6., weights=(0,1,0))
    b.depressed |= cracks
    return {'carvao_pct': 100*float(cracks.mean())}


def stone(b, dark=False):
    rng = random.Random('brass-souls:tex01:v1:'+b.kind)
    labels, _, centers = antigo.voronoi(b.n, rng, 4, 3)
    base = antigo.rgb(antigo.SPECS[b.kind][2])
    if dark:
        base += (-6,0,9)
    a = b.original.astype(float)
    joints = np.all(a == antigo.tone(base,-34), axis=2)
    lichen = (a[:,:,1] > a[:,:,0]+4) & (a[:,:,1] > a[:,:,2]+10)
    for i in range(len(centers)):
        mask = (labels == i) & ~joints & ~lichen
        b.marks(mask, b.families(mask, step=.046), rng.uniform(0,180), 5,
                (.06,.2), (.02,.05), 3.)
    joint_family = [family(lavender(np.median(b.guide[joints],axis=0),.18), value_step=.012)]
    b.marks(joints, joint_family, 90, 10, (.02,.06), (.008,.015), 6.)
    b.marks(lichen, b.families(lichen, count=2, step=.02), 20, 15,
            (.012,.025), (.008,.015), 5.)
    b.depressed |= joints
    return {}


def roof(b):
    n, rng = b.n, b.rng
    y, x = np.mgrid[:n, :n]
    joints = np.zeros((n, n), bool)
    borders = np.zeros((n, n), bool)
    for row in range(4):
        top = row*n//4
        widths = [rng.uniform(.88, 1.12) for _ in range(6)]
        edges = np.concatenate(([0], np.cumsum(widths)/sum(widths)*n))
        edges += (row % 2)*n/12
        local_y = (y-top) % n
        row_mask = local_y < n/4
        for i in range(6):
            left, right = round(edges[i]), round(edges[i+1])
            local_x = (x-left) % n
            mask = row_mask & (local_x < right-left)
            seam = mask & (local_x < 1)
            joints |= seam
            mask &= ~seam
            index = rng.choice((2, 3, 4))
            b.paint(b.strokes(2., 90, 4, (.1, .3), (.02, .05), mask, base_index=index), mask, index)
        borders |= row_mask & (local_y >= n/4-3)
    b.depressed |= borders
    b.joints(joints, amount=.15)
    strokes = b.strokes(2., 0, 2, (.08, .22), (.015, .025), borders, indices=(1,))
    b.accents([(*st[:5], lavender(b.palette[1], .15)) for st in strokes], borders)
    return {}


def ground(b, earth=False):
    a = b.original.astype(float)
    pebble = (a[:,:,2] >= a[:,:,0]) if earth else np.zeros((b.n,b.n),bool)
    leaves = (a[:,:,1] > a[:,:,0]+5) if earth else np.zeros_like(pebble)
    solid = ~(pebble | leaves)
    b.marks(solid, b.families(solid, step=.045), 10, 15,
            (.06,.2), (.025,.06), 3.)
    for mask in (pebble, leaves):
        b.marks(mask, b.families(mask, count=2, step=.018), 10, 15,
                (.012,.035), (.008,.018), 6., weights=(0,1,0))
    return {'pedrinhas_pct': 100*float(pebble.mean())}


def greenery(b, moss=False):
    strokes = b.strokes(2.4, 90, 60, (.04, .12), (.02, .04))
    # Mesma distribuicao estratificada do layout antigo, agora de pinceladas.
    count = math.ceil(math.sqrt(len(strokes)))
    cells = [(i, j) for j in range(count) for i in range(count)]
    b.rng.shuffle(cells)
    strokes = [st._replace(x_m=(i+b.rng.random())*b.m/count,
                           y_m=(j+b.rng.random())*b.m/count)
               for st, (i, j) in zip(strokes, cells)]
    b.paint(strokes)
    return {}


def canvas(b):
    strokes = b.strokes(1.2, 0, 2, (.2, .5), (.01, .02))
    strokes += b.strokes(1.2, 90, 2, (.2, .5), (.01, .02))
    b.paint(strokes)
    # Costura antiga no meio do tile, tambem executada pelo pincel.
    stitches = [(x*b.m/b.n, b.m*.51, 0, b.m*.012, b.m*.004, 1)
                for x in range(0, b.n, 8)]
    b.accents(stitches)
    return {}


def metal(b):
    a = b.original.astype(float)
    if b.kind == 'Ferro':
        patina = (a[:,:,0] > a[:,:,1]+20)
    else:
        patina = a[:,:,1] > a[:,:,0]
    solid = ~patina
    # Escada discreta de reflexos do esboco, com familias independentes da patina.
    families = b.families(solid, count=5, step=.02)
    b.marks(solid, families, 90, 5, (.15,.35), (.03,.06), 4.)
    b.marks(patina, b.families(patina, count=2, step=.02), 90, 5,
            (.15,.35), (.03,.06), 6., weights=(0,1,0))
    return {'patina_pct': 100*float(patina.mean())}


def periodic_origin(im, height=None):
    """Escolhe um corte representativo no toro, longe das juntas de fileira.

    Apenas translacao inteira: nenhum pixel ou contraste e modificado.
    O salto da emenda deve ser comparavel ao de uma linha interna tipica.
    """
    a = np.asarray(im)
    shifts = []
    for axis in (0, 1):
        jumps = np.abs(a.astype(float)-np.roll(a.astype(float), 1, axis=axis))
        line_mean = jumps.mean(axis=tuple(i for i in range(3) if i != axis))
        typical = np.abs(np.diff(a.astype(float), axis=axis)).mean()
        candidates = np.flatnonzero(line_mean <= 1.3*typical)
        cut = min(candidates, key=lambda i: (min(abs(int(i)), len(line_mean)-int(i)), int(i)))
        shifts.append(-int(cut))
    result = Image.fromarray(np.roll(a, shifts, axis=(0, 1)))
    return result if height is None else (result, np.roll(height, shifts, axis=(0, 1)))


def recipe(b):
    """Marcos: direct brush recipes, no sketch or image-derived height."""
    kind = b.kind
    if kind.startswith('Basalto'):
        labels, _, centers = voronoi(b.n, b.rng, 4, 4)  # ~0.3 m radius
        for label in range(len(centers)):
            mask = labels == label
            b.paint(b.strokes(2.2, b.rng.uniform(0, 180), 12,
                             (.08,.25), (.03,.07), mask), mask)
    elif kind == 'PedraEntalhe':
        b.paint(b.strokes(2.4, 0, 8, (.08,.25), (.01,.025)))
    elif kind == 'Estandarte':
        canvas(b)
    elif kind == 'Cera':
        b.paint(b.strokes(2.4, 90, 4, (.04,.12), (.015,.035)))
    else:
        # Same vertical metal strokes as metal(); pigment bands replace the sketch.
        b.paint(b.strokes(4., 90, 5, (.15,.35), (.03,.06)))
        if kind == 'BronzeVelho':
            y, x = np.mgrid[:b.n,:b.n]
            for _ in range(b.rng.randint(2,4)):
                cx, cy = b.rng.randrange(b.n), b.rng.randrange(b.n)
                dx, dy = (x-cx+b.n/2)%b.n-b.n/2, (y-cy+b.n/2)%b.n-b.n/2
                mask = dx*dx+dy*dy < (b.n*.10)**2
                strokes = b.strokes(3., 90, 12, (.02,.06), (.01,.025), mask)
                patina = family((124,173,162), value_step=.02)
                b.accents([st._replace(color=patina[st.color]) for st in strokes], mask)
    return {}


def fit_recipe(b):
    """Choose pigment contrast before calibration to meet the requested Y' interval."""
    target = rgb(SPECS[b.name][2])
    a = np.asarray(b.im, float)
    center = a.mean(axis=(0,1))
    lo, hi = .05, 4.
    expected = sum(STD_RANGE[b.kind])/2
    for _ in range(22):
        factor = (lo+hi)/2
        im = calibrate(to_image(target+(a-center)*factor), target, saturation_limit(b.name))
        if (np.asarray(im, float) @ LUMA).std() < expected:
            lo = factor
        else:
            hi = factor
    return im


def normal_limits(name):
    kind = name.split('_')[0]
    rough = ('Madeira','MadeiraClara','MadeiraQueimada','Porta','PortaEscura',
             'Tronco','Pedra','PedraEscura','Telhado','Rejunte','Terra',
             'Basalto','BasaltoMedio','BasaltoClaro','PedraEntalhe')
    return (.10,.25) if kind in rough else (.06,.15)


def normal_sheet():
    """All generated albedos paired with their normal, including bark and props."""
    paths = sorted(OUT.glob('*_Normal.png'))
    bark = ROOT / 'Assets/Art/Environment/Trees/Arvore_Casca_Normal.png'
    if bark.exists():
        paths.append(bark)
    pairs = [(p.with_name(p.name.replace('_Normal','')), p) for p in paths]
    pairs = [(a,n) for a,n in pairs if a.exists()]
    sheet = Image.new('RGB', (4*410, math.ceil(len(pairs)/4)*234), (34,40,47))
    d = ImageDraw.Draw(sheet)
    for i,(albedo,normal) in enumerate(pairs):
        x,y = (i%4)*410+5,(i//4)*234+5
        d.text((x,y), albedo.stem, fill='white')
        for j,p in enumerate((albedo,normal)):
            with Image.open(p) as im:
                sheet.paste(im.resize((200,200), NEAREST),(x+j*200,y+24))
    dest = ROOT/'.boss/pincel/normais.png'
    dest.parent.mkdir(parents=True,exist_ok=True)
    sheet.save(dest)


def generate(name, with_height=False):
    is_new = name in NEW_SPECS
    approved = name.split('_')[0] in ('Folha', 'Folha2', 'Musgo', 'Lona', 'Telhado')
    b = (Brush(name, random.Random('brass-souls:tex01:v1:'+name))
         if approved or is_new else GuidedBrush(name))
    kind = b.kind
    if is_new:
        measures = recipe(b)
    elif kind in ('Reboco', 'RebocoSujo'):
        measures = plaster(b, kind == 'RebocoSujo')
    elif kind in ('Madeira', 'MadeiraClara', 'Tronco', 'Porta', 'PortaEscura'):
        measures = wood(b, kind == 'Tronco', kind.startswith('Porta'))
    elif kind == 'MadeiraQueimada':
        measures = charred(b)
    elif kind.startswith('Pedra'):
        measures = stone(b, kind == 'PedraEscura')
    elif kind == 'Telhado':
        measures = roof(b)
    elif kind in ('Rejunte', 'Terra'):
        measures = ground(b, kind == 'Terra')
    elif kind in ('Musgo', 'Folha', 'Folha2'):
        measures = greenery(b, kind == 'Musgo')
    elif kind == 'Lona':
        measures = canvas(b)
    else:
        measures = metal(b)
    measures['pinceladas'] = b.count
    im = fit_recipe(b) if is_new else calibrate(b.im, rgb(SPECS[name][2]), saturation_limit(name))
    height = b.height - b.depressed.astype(np.float32)
    if approved or is_new:
        im, height = periodic_origin(im, height)
    return (im, measures, height) if with_height else (im, measures)


def validate(name, im):
    n, _, hex_color = SPECS[name]
    kind = name.split('_')[0]
    assert im.mode == 'RGB' and im.size == (n, n), (name, im.mode, im.size)
    a = np.asarray(im).astype(float)
    mean = a.mean(axis=(0, 1))
    delta = ((mean @ LUMA)/(rgb(hex_color) @ LUMA)-1)*100
    luminance = a @ LUMA
    below = float(np.mean(luminance < 255*.15)*100)
    deviation = float(luminance.std())
    assert abs(delta) <= 5, (name, 'media', delta)
    assert below == 0, (name, 'piso', below)
    lo, hi = STD_RANGE[kind]
    assert lo <= deviation <= hi, (name, 'desvio_Y', deviation, (lo, hi))
    seam_x = float(np.abs(a[:, 0]-a[:, -1]).mean())
    seam_y = float(np.abs(a[0]-a[-1]).mean())
    interior_x = float(np.abs(np.diff(a, axis=1)).mean())
    interior_y = float(np.abs(np.diff(a, axis=0)).mean())
    assert seam_x <= 1.5*interior_x, (name, 'emenda_U', seam_x, interior_x)
    assert seam_y <= 1.5*interior_y, (name, 'emenda_V', seam_y, interior_y)
    maximum = a.max(axis=2)
    saturation = np.divide(maximum-a.min(axis=2), maximum,
                           out=np.zeros_like(maximum), where=maximum > 0).mean()
    assert saturation <= saturation_limit(name), (name, 'saturacao', saturation)
    if name != kind:
        delta_a = ((mean @ LUMA)/(rgb(SPECS[kind][2]) @ LUMA)-1)*100
        assert abs(delta_a) <= 3, (name, 'media_vs_A', delta_a)
    return {'material': name, 'px': n,
            'media_sRGB': ', '.join(f'{v:.2f}' for v in mean),
            'delta_Y_pct': f'{delta:+.3f}', 'abaixo_15_pct': f'{below:.3f}',
            'desvio_Y': f'{deviation:.3f}',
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
        sheet = Image.new('RGB', (4*536, math.ceil(len(images)/4)*574+66), (34, 40, 47))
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
                th = 256 if name.split('_')[0] == 'Telhado' else size
                tile = im.resize((size, th), NEAREST)
                text = (f'U = 1.8 m; V = 4 fileiras (altura nao definida)' if name.split('_')[0] == 'Telhado'
                        else f'{n/meters:.1f} px/m | tile {meters:g} m | janela 2 m')
            else:
                tile = im.resize((256, 256), NEAREST)
                text = f'{n} x {n} RGB | '+('4 fileiras x 6 telhas' if name.split('_')[0] == 'Telhado' else f'tile {meters:g} m')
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
    # Comparacao de todos os materiais: 200 px por amostra, sem iluminacao.
    comparison = Image.new('RGB', (3*424, math.ceil(len(images)/3)*250+40), (34,40,47))
    d = ImageDraw.Draw(comparison)
    d.text((12,10), 'Esboco HEAD (antes de calibrate/CONTRAST) | Nova pintura',
           font=font, fill=(241,239,223))
    for i, (name, im) in enumerate(images.items()):
        x, y = (i % 3)*424+12, (i//3)*250+48
        d.text((x,y), name, font=font, fill=(241,239,223))
        d.text((x,y+23), 'Esboco' + (' HSV da A' if '_' in name else ' HEAD'),
               font=small, fill=(182,199,205))
        d.text((x+200,y+23), 'Novo', font=small, fill=(182,199,205))
        if name not in NEW_SPECS:
            comparison.paste(sketch(name).resize((200,200), NEAREST), (x,y+42))
        else:
            d.text((x,y+80), 'Receita direta (sem esboco)', font=small, fill='white')
        comparison.paste(im.resize((200,200), NEAREST), (x+200,y+42))
    comparison_path = ROOT / '.boss' / 'pincel' / 'vila_ab.png'
    comparison_path.parent.mkdir(parents=True, exist_ok=True)
    comparison.save(comparison_path)


def main():
    started = time.perf_counter()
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
        im, measures[name], height = generate(name, with_height=True)
        path = OUT / f'Vil_{name}.png'
        if path.exists():
            with Image.open(path) as source:
                im = source.copy()
        else:
            validate(name, im)
            im.save(path)
        validate(name, im)
        normal, strength, slope = pincel.calibrated_normal(height, normal_limits(name))
        normal.save(OUT / f'Vil_{name}_Normal.png')
        measures[name].update(normal_strength=strength, normal_abs_xy=slope)
    images, rows = {}, []
    print("Luminancia de pintura Y' Rec.709 em sRGB; delta relativo ao alvo.")
    print('Material | tamanho RGB | media sRGB | delta Y (%) | abaixo 15% (%) | desvio_Y')
    for name in SPECS:
        path = OUT / f'Vil_{name}.png'
        if not path.exists():
            continue
        with Image.open(path) as source:
            images[name] = source.copy()
        row = validate(name, images[name])
        rows.append(row)
        print(f"{name:17} | {row['px']} x {row['px']} | {row['media_sRGB']} | {row['delta_Y_pct']} | {row['abaixo_15_pct']} | {row['desvio_Y']}")
    for name, im in images.items():
        kind = name.split('_')[0]
        if kind != name and kind in images:
            a_y = float((np.asarray(images[kind], float) @ LUMA).mean())
            variant_y = float((np.asarray(im, float) @ LUMA).mean())
            assert abs(variant_y/a_y-1) <= .03, (name, 'media_vs_PNG_A', variant_y, a_y)
    with (REVIEW / 'checagem.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for name, stats in measures.items():
        if stats:
            print(name, ' | '.join(f'{k}={v:.3f}' for k, v in stats.items()))
    sheets(images)
    normal_sheet()
    with (REVIEW / 'normais_vila.json').open('w', encoding='utf-8') as f:
        json.dump(measures, f, indent=2)
    print('Revisao:', REVIEW)
    elapsed = time.perf_counter() - started
    assert elapsed < 240, ('tempo total excedido', elapsed)
    print(f'OK: {len(selected)} normais geradas; albedos existentes preservados; {len(rows)} validados; SS={SS}; tempo total {elapsed:.2f} s (< 240 s).')


if __name__ == '__main__':
    main()
