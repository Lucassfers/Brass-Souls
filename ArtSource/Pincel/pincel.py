"""Pincel chato opaco e toroidal, em metros; Python 3 + NumPy + Pillow.

Origem no canto inferior esquerdo, y cresce para cima. As coordenadas de
início podem estar fora do tile. Cada Canvas tem uma semente por nome (SHA256),
independente do hash aleatório do Python. Nenhum ruído por pixel ou alpha.

python ArtSource/Pincel/pincel.py --demo .boss/pincel/demo.png
python ArtSource/Pincel/pincel.py --selftest
"""

import argparse
import colorsys
import hashlib
import io
import math
from numbers import Integral
from pathlib import Path
import random
import time
from typing import NamedTuple

import numpy as np
from PIL import Image, ImageDraw


SS = 1


class Stroke(NamedTuple):
    x_m: float
    y_m: float
    angle_deg: float
    length_m: float
    width_m: float
    color: tuple | int


LUMA = np.array((0.2126, 0.7152, 0.0722))
BOX = Image.Resampling.BOX
NEAREST = Image.Resampling.NEAREST


def _rgb(values):
    return tuple(max(0, min(255, round(float(v)))) for v in values)


def _seed(name):
    return int.from_bytes(hashlib.sha256(str(name).encode('utf-8')).digest()[:16], 'big')


def _toward(hue, target, distance):
    delta = (target - hue + 180) % 360 - 180
    return (hue + max(-distance, min(distance, delta))) % 360


def family(base_rgb, steps=7, value_step=0.03, hue_step=3.0, sat_step=0.0) -> list[tuple]:
    """Família HSV: centro exato, sombras rumo a 255°, luzes rumo a 45°.

    Cada índice avança no máximo um value_step, hue_step e sat_step.
    Os extremos de HSV são limitados, sem redistribuir os degraus restantes.
    """
    base_rgb = tuple(int(c) for c in base_rgb)
    if steps < 1 or int(steps) != steps or min(value_step, hue_step) < 0:
        raise ValueError('steps deve ser inteiro positivo; passos V/H não negativos')
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in base_rgb))
    result = []
    for i in range(steps):
        d = i - steps // 2
        hh = _toward(h * 360, 45 if d > 0 else 255, abs(d) * hue_step)
        ss = max(0., min(1., s + d * sat_step))
        vv = max(0., min(1., v + d * value_step))
        result.append(_rgb(c * 255 for c in colorsys.hsv_to_rgb(hh / 360, ss, vv)))
    result[steps // 2] = tuple(base_rgb)
    return result


def lavender(rgb, amount=0.2) -> tuple:
    """Mistura com #9C8FC4 e escurece até 10%, proporcionalmente a amount."""
    rgb = tuple(int(c) for c in rgb)
    if not 0 <= amount <= 1:
        raise ValueError('amount deve estar entre 0 e 1')
    return _rgb((a * (1 - amount) + b * amount) * (1 - .1 * amount)
                for a, b in zip(rgb, (156, 143, 196)))


class Canvas:
    def __init__(self, size_px, tile_m, base_rgb, supersample=SS, seed='...',
                 palette=None, value_step=0.03):
        if (size_px < 1 or int(size_px) != size_px or tile_m <= 0
                or supersample < 1 or int(supersample) != supersample):
            raise ValueError('size_px/ss inteiros positivos e tile_m positivo')
        self.size_px = int(size_px)
        self.tile_m = float(tile_m)
        self.ss = int(supersample)
        self.n = self.size_px * self.ss
        self.scale = self.n / self.tile_m
        base_rgb = tuple(int(c) for c in base_rgb) if not isinstance(base_rgb, Integral) else base_rgb
        self.palette = None if palette is None else [tuple(int(c) for c in rgb) for rgb in palette]
        if self.palette == [] or not math.isfinite(value_step) or value_step < 0:
            raise ValueError('paleta nao vazia e value_step finito e nao negativo')
        self.value_step = value_step
        self._im = Image.new('RGB', (self.n, self.n), self._color(base_rgb)[0])
        self._height = np.zeros((self.n, self.n), dtype=np.float32)
        self.rng = random.Random(_seed(seed))

    def _color(self, color):
        """RGB com paleta usa a entrada mais proxima; indices exigem paleta."""
        if not isinstance(color, Integral):
            color = tuple(int(c) for c in color)
        if isinstance(color, Integral):
            if self.palette is None or not 0 <= color < len(self.palette):
                raise ValueError('indice de cor exige uma entrada valida na paleta')
            index = int(color)
        elif self.palette is not None:
            index = min(range(len(self.palette)), key=lambda i:
                        sum((a - b) ** 2 for a, b in zip(self.palette[i], color)))
        else:
            return tuple(color), None
        return self.palette[index], index

    def _mask(self, mask):
        if mask is not None:
            mask = np.asarray(mask)
            if mask.dtype != np.bool_ or mask.shape != (self.size_px, self.size_px):
                raise ValueError('mask deve ser bool com shape (size_px, size_px)')
        return mask

    def stroke(self, s: Stroke, mask=None):
        """Pinta (x_m, y_m, angle_deg, length_m, width_m, color: RGB ou indice).

        Corpo e fios usam seleção binária. Máscara é consultada apenas nos
        recortes visíveis; a espessura soma inclusive fios que se sobrepõem.
        """
        mask = self._mask(mask)
        x, y, angle, length, width, color = s
        rgb, index = self._color(color)
        if not all(math.isfinite(float(v)) for v in s[:5]) or length <= 0 or width <= 0:
            raise ValueError('geometria deve ser finita; comprimento/largura positivos')
        rng, ss, n = self.rng, self.ss, self.n
        x, y = (x % self.tile_m) * self.scale, ((-y) % self.tile_m) * self.scale
        length, width = length * self.scale, width * self.scale
        a = math.radians(angle)
        dx, dy = math.cos(a), -math.sin(a)
        nx, ny = -dy, dx

        def point(t, lateral):
            return (math.floor(x + dx * length * t + nx * lateral + .5),
                    math.floor(y + dy * length * t + ny * lateral + .5))

        # Entrada reta e laterais constantes; pequenas falhas de um pixel.
        dry_start = rng.uniform(.65, .8)
        sides = []
        segments = max(2, math.ceil(length * dry_start / (6 * ss)))
        for side in (-1, 1):
            edge = []
            for j in range(segments + 1):
                t = dry_start * j / segments
                nick = ss if 0 < j < segments and rng.random() < .18 else 0
                edge.append(point(t, side * (width / 2 - min(nick, width / 4))))
            sides.append(edge)
        body = sides[0] + sides[1][::-1]
        hairs = []
        count = max(1, math.ceil(width / ss))
        h, sat, val = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
        if self.palette is not None:
            neighbors = [i for i in (index - 1, index + 1) if 0 <= i < len(self.palette)]
            tones = [self.palette[i] for i in neighbors] or [rgb]
        else:
            tones = [_rgb(c * 255 for c in colorsys.hsv_to_rgb(
                h, sat, max(0., min(1., val + d * self.value_step)))) for d in (-1, 1)]
        for i in range(count):
            lateral = ((i + .5) / count - .5) * width
            end = rng.uniform(1., 1.25) if rng.random() < .3 else rng.uniform(dry_start, 1.)
            # Fios adjacentes se separam em comprimentos independentes na saida.
            hairs.append(([point(dry_start, lateral), point(end, lateral)], rgb))
            tone = rng.choice(tones) if rng.random() < .4 else rgb
            start = rng.uniform(0, dry_start)
            stop = rng.uniform(start, end)
            hairs.append(([point(start, lateral), point(stop, lateral)], tone))

        # Arredonda uma única vez, antes de transladar: wrap idêntico pixel a pixel.
        points = body + [p for line, _ in hairs for p in line]
        pad = ss + 1
        left = min(p[0] for p in points) - pad
        top = min(p[1] for p in points) - pad
        right = max(p[0] for p in points) + pad + 1
        bottom = max(p[1] for p in points) + pad + 1
        shape = (right - left, bottom - top)
        patch = Image.new('RGB', shape)
        ink = Image.new('L', shape)
        pd, inkd = ImageDraw.Draw(patch), ImageDraw.Draw(ink)
        local_body = [(px - left, py - top) for px, py in body]
        pd.polygon(local_body, fill=tuple(rgb))
        inkd.polygon(local_body, fill=1)
        thickness = np.array(ink, dtype=np.float32)
        # Uma máscara reutilizável por fio; soma +0.5 em cada pixel coberto.
        thread = Image.new('L', shape)
        td = ImageDraw.Draw(thread)
        for line, tone in hairs:
            pts = [(px - left, py - top) for px, py in line]
            pd.line(pts, fill=tone, width=ss)
            inkd.line(pts, fill=1, width=ss)
            td.rectangle((0, 0, shape[0], shape[1]), fill=0)
            td.line(pts, fill=1, width=ss)
            thickness += np.asarray(thread, dtype=np.float32) * .5

        coverage = np.asarray(ink, dtype=bool)
        # Intervalos gerais também suportam pinceladas maiores que um tile.
        for ky in range(math.floor(-bottom / n) + 1, math.ceil((n - top) / n)):
            for kx in range(math.floor(-right / n) + 1, math.ceil((n - left) / n)):
                px, py = left + kx * n, top + ky * n
                x0, y0 = max(0, px), max(0, py)
                x1, y1 = min(n, px + shape[0]), min(n, py + shape[1])
                sx, sy = x0 - px, y0 - py
                crop = (sx, sy, sx + x1 - x0, sy + y1 - y0)
                selected = coverage[crop[1]:crop[3], crop[0]:crop[2]]
                if mask is not None:
                    selected = selected & mask[np.ix_(np.arange(y0, y1) // ss,
                                                      np.arange(x0, x1) // ss)]
                if not selected.any():
                    continue
                self._im.paste(patch.crop(crop), (x0, y0), Image.fromarray(selected))
                self._height[y0:y1, x0:x1] += thickness[crop[1]:crop[3], crop[0]:crop[2]] * selected

    def paint(self, strokes, mask=None):
        """Pinta na ordem fornecida; não reordena por cor ou orientação."""
        mask = self._mask(mask)
        for s in strokes:
            self.stroke(s, mask)

    def image(self) -> Image.Image:
        return self._im.resize((self.size_px, self.size_px), BOX) if self.ss > 1 else self._im.copy()

    def height(self) -> np.ndarray:
        """Espessura acumulada, média BOX e normalização pelo máximo do tile.

        Canvas vazio retorna zero. Resultado independente, float32, size_px².
        """
        h = self._height.copy()
        if self.ss > 1:
            h = h.reshape(self.size_px, self.ss, self.size_px, self.ss).mean(axis=(1, 3))
        peak = float(h.max())
        if peak:
            h /= peak
        return h


def normal_map(height, strength) -> Image.Image:
    """Tangent-space RGB, OpenGL/Unity +Y; central differences with toroidal wrap."""
    height = np.asarray(height, dtype=np.float32)
    if height.ndim != 2 or not np.isfinite(height).all() or not np.isfinite(strength):
        raise ValueError('Expected a finite 2D height and finite strength')
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * .5
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * .5
    nx, ny, nz = -dx * strength, dy * strength, np.ones_like(height)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal = np.stack([nx / length, ny / length, nz / length], -1)
    return Image.fromarray(np.round((normal * .5 + .5) * 255).astype(np.uint8))


def periodic_height(height):
    """Bridge the two boundary samples on each axis, retaining all interior relief.

    A linear continuation across the tile cut avoids a central-difference spike
    when the cut runs along a structural groove. Albedo coordinates stay fixed.
    """
    h = np.array(height, dtype=np.float32, copy=True)
    for axis in (0, 1):
        a = np.moveaxis(h, axis, 0)
        left, right = a[-2].copy(), a[1].copy()
        a[-1] = (2*left+right)/3
        a[0] = (left+2*right)/3
    return h


def calibrated_normal(height, limits):
    """Fit mean absolute tangent slope (both channels together), after RGB encoding."""
    height = periodic_height(height)
    lo, hi = 0., 256.
    target = sum(limits) / 2
    for _ in range(24):
        strength = (lo + hi) / 2
        im = normal_map(height, strength)
        slope = float(np.abs(np.asarray(im, float)[..., :2] / 127.5 - 1).mean())
        if slope < target:
            lo = strength
        else:
            hi = strength
    assert limits[0] <= slope <= limits[1], (slope, limits)
    a = np.asarray(im, float)
    decoded = a / 127.5 - 1
    assert im.mode == 'RGB' and np.max(np.abs(np.linalg.norm(decoded, axis=2)-1)) < .015
    for axis in (0, 1):
        seam = np.abs(np.take(a, 0, axis)-np.take(a, -1, axis)).mean()
        inside = np.abs(np.diff(a, axis=axis)).mean()
        assert seam <= 1.5*inside, ('normal seam', axis, seam, inside)
    return im, strength, slope


def scatter(rng, tile_m, palette, base_index, coverage, angle, angle_jitter, length, width,
            cross_frac=0.08, cross_length=None, region=None) -> list[Stroke]:
    """Posições uniformes e cores vizinhas; aceita random.Random ou Generator.

    Quantidade arredondada a partir de L médio * W médio (área nominal do
    pincel chato), incluindo o comprimento médio das pinceladas atravessadas.
    region limita os inícios, não recorta a extensão das pinceladas.
    """
    if tile_m <= 0 or coverage < 0 or not 0 <= cross_frac <= 1:
        raise ValueError('tile_m > 0, coverage >= 0 e cross_frac entre 0 e 1')
    if not palette or not 0 <= base_index < len(palette):
        raise ValueError('paleta vazia ou base_index inválido')
    for bounds in (length, width):
        if not 0 < bounds[0] <= bounds[1]:
            raise ValueError('intervalos devem satisfazer 0 < min <= max')
    cross = tuple(v * .4 for v in length) if cross_length is None else cross_length
    if isinstance(cross, (int, float)):
        cross = (cross, cross)
    if not 0 < cross[0] <= cross[1]:
        raise ValueError('cross_length deve ser positivo e ordenado')
    x0, y0, x1, y1 = (0, 0, tile_m, tile_m) if region is None else region
    if not (0 <= x0 < x1 <= tile_m and 0 <= y0 < y1 <= tile_m):
        raise ValueError('region deve ser um bbox não vazio dentro do tile')
    mean_length = (1 - cross_frac) * sum(length) / 2 + cross_frac * sum(cross) / 2
    count = round(coverage * (x1 - x0) * (y1 - y0) / (mean_length * sum(width) / 2))
    result = []
    for _ in range(count):
        crossed = rng.random() < cross_frac
        bounds = cross if crossed else length
        a = angle - 90 + rng.uniform(-15, 15) if crossed else angle + rng.uniform(-angle_jitter, angle_jitter)
        d = int(rng.choice((0,) * 8 + (-1,) * 5 + (1,) * 5 + (-2, 2)))
        index = max(0, min(len(palette) - 1, base_index + d))
        result.append(Stroke(rng.uniform(x0, x1), rng.uniform(y0, y1), a,
                             rng.uniform(*bounds), rng.uniform(*width), index))
    return result


def recolor(strokes, guide, tile_m, families, rng, weights=(0.25, 0.5, 0.25)) -> list[Stroke]:
    """Amostra o ponto medio toroidal; sorteia vizinha na mesma familia RGB.

    Aceita random.Random e numpy.random.Generator. Nao altera entradas.
    A origem das pinceladas e inferior esquerda; a do guide e superior esquerda.
    """
    guide = np.asarray(guide)
    if guide.dtype != np.uint8 or guide.ndim != 3 or guide.shape[2] != 3 or not all(guide.shape[:2]):
        raise ValueError('guide deve ser uint8 (H,W,3) nao vazio')
    if not math.isfinite(tile_m) or tile_m <= 0 or not families or any(not f for f in families):
        raise ValueError('tile_m positivo e familias nao vazias')
    if len(weights) != 3 or any(not math.isfinite(w) or w < 0 for w in weights) or sum(weights) <= 0:
        raise ValueError('weights exige tres pesos nao negativos com soma positiva')
    colors = np.array([rgb for f in families for rgb in f], dtype=float)
    owners = [(f, i) for f in families for i in range(len(f))]
    h, w = guide.shape[:2]
    result = []
    for stroke in strokes:
        s = Stroke(*stroke)
        angle = math.radians(s.angle_deg)
        x = (s.x_m + .5 * s.length_m * math.cos(angle)) % tile_m
        y = (s.y_m + .5 * s.length_m * math.sin(angle)) % tile_m
        sample = guide[int((-y % tile_m) / tile_m * h) % h, int(x / tile_m * w) % w]
        f, index = owners[int(np.argmin(np.sum((colors - sample) ** 2, axis=1)))]
        draw = rng.random() * sum(weights)
        delta = -1 if draw < weights[0] else (0 if draw < weights[0] + weights[1] else 1)
        rgb = tuple(int(c) for c in f[max(0, min(len(f) - 1, index + delta))])
        result.append(s._replace(color=rgb))
    return result


def _demo(path):
    base = (227, 214, 185)
    palette = family(base)
    strokes = scatter(random.Random(_seed('reboco-scatter')), 3., palette, 3,
                      2.4, 38, 4, (.3, .8), (.05, .11))
    start = time.perf_counter()
    canvas = Canvas(512, 3., base, supersample=1, seed='reboco-cerdas', palette=palette)
    canvas.paint(strokes)
    tile = canvas.image()
    print(f'Pinceladas: {len(strokes)}')
    print(f"ss=1: {time.perf_counter() - start:.3f} s; desvio padrao Y': "
          f'{np.std(np.asarray(tile) @ LUMA):.3f} (alvo 6-11)')

    sheet = Image.new('RGB', (1080, 2090), (36, 35, 39))
    draw = ImageDraw.Draw(sheet)
    draw.text((20, 14), '(a) Reboco 512 px / 3 m - ss=1', fill='white')
    sheet.paste(tile, (20, 38))
    draw.text((548, 14), 'Mesmo tile a 50% - NEAREST (~8 m)', fill='white')
    sheet.paste(tile.resize((256, 256), NEAREST), (548, 38))
    draw.text((20, 570), '(b) ss=1 repetido 2x2 - emendas', fill='white')
    for row in range(2):
        for col in range(2):
            sheet.paste(tile, (20 + col * 512, 596 + row * 512))
    draw.text((20, 1640), '(c) Pincel chato: 1.2 m x 0.3 m - ss=1, NEAREST 3x', fill='white')
    single = Canvas(320, 2., base, supersample=1, seed='pincel-isolado', palette=palette)
    single.stroke(Stroke(.2, 1., 0, 1.2, .3, 1))
    sample = single.image().crop((0, 113, 320, 208)).resize((960, 285), NEAREST)
    sheet.paste(sample, (20, 1665))
    draw.text((20, 1970), '(d) family - indice 3 = base #E3D6B9', fill='white')
    for i, rgb in enumerate(palette):
        x = 20 + i * 148
        draw.rectangle((x, 1994, x + 135, 2044), fill=rgb)
        draw.text((x, 2054), f'{i}: #{rgb[0]:02X}{rgb[1]:02X}{rgb[2]:02X}', fill='white')
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    print(f'PNG: {path} ({sheet.width}x{sheet.height})')


def _png(im):
    stream = io.BytesIO()
    im.save(stream, format='PNG')
    return stream.getvalue()


def _selftest():
    flat = normal_map(np.ones((16,16)), 3.)
    assert flat.mode == 'RGB' and np.all(np.asarray(flat) == (128,128,255))
    h = np.random.default_rng(17).random((16,16))
    assert np.array_equal(np.asarray(normal_map(np.roll(h,3,axis=0),2)),
                          np.roll(np.asarray(normal_map(h,2)),3,axis=0))
    assert np.asarray(normal_map(np.tile(np.arange(16),(16,1)).T,1))[5,5,1] > 128
    print('OK: normal_map constante (128,128,255), +Y e wrap')
    base = (227, 214, 185)
    palette = family(base)
    assert palette[3] == base
    values = np.array([colorsys.rgb_to_hsv(*(c / 255 for c in rgb))[2] for rgb in palette])
    assert np.all(np.diff(values) >= 0) and np.max(np.abs(np.diff(values))) <= .03 + 1 / 255
    assert lavender(base, 0) == base
    print('OK: family, degraus HSV e lavender')

    strokes = scatter(random.Random(_seed('selftest-scatter')), 3, palette, 3,
                      4., 38, 5, (.25, .6), (.07, .16))
    for ss in (1, 2):
        c = Canvas(128, 3, base, ss, seed='selftest', palette=palette)
        c.paint(strokes)
        im = c.image()
        assert im.mode == 'RGB' and im.size == (128, 128)
        if ss == 1:
            colors = set(map(tuple, np.asarray(im).reshape(-1, 3)))
            assert len(colors) <= len(palette) and colors <= set(palette)
            print(f'OK: ss=1 usa apenas {len(colors)} cores da paleta')
        a = np.asarray(im).astype(float)
        for axis in (0, 1):
            edge = np.abs(np.take(a, 0, axis=axis) - np.take(a, -1, axis=axis)).mean()
            interior = np.abs(np.diff(a, axis=axis)).mean()
            assert edge <= 1.5 * interior, (ss, axis, edge, interior)
            print(f'OK: emenda ss={ss}, eixo={axis}: {edge:.3f} <= 1.5 x {interior:.3f}')
        clone = Canvas(128, 3, base, ss, seed='selftest', palette=palette)
        clone.paint(strokes)
        assert _png(im) == _png(clone.image())
        assert np.array_equal(c.height(), clone.height())
        h = c.height()
        assert h.shape == (128, 128) and h.dtype == np.float32
        assert h.min() >= 0 and h.max() == 1

        blank = Canvas(64, 1, base, ss, seed='mask')
        assert not blank.height().any()
        mask = np.zeros((64, 64), dtype=bool)
        mask[12:50, 21:45] = True
        s = (.85, .5, 0, .8, .8, (80, 70, 60))
        blank.stroke(s, mask)
        pixels = np.asarray(blank.image())
        assert np.all(pixels[~mask] == base)
        assert np.any(pixels[mask] != base)
        assert not blank.height()[~mask].any()
        wrap = Canvas(64, 1, base, ss, seed='wrap')
        wrap.stroke((.9, .5, 0, .3, .15, (90, 70, 60)))
        assert np.any(np.asarray(wrap.image())[:, 0] != base)
        assert np.any(np.asarray(wrap.image())[:, -1] != base)
        print(f'OK: RGB/tamanho, PNG deterministico, height, mask e wrap ss={ss}')

    # RGB e indice da mesma paleta produzem exatamente as mesmas cerdas.
    indexed = Canvas(200, 2, base, palette=palette, seed='flat-brush')
    direct = Canvas(200, 2, base, palette=palette, seed='flat-brush')
    indexed.stroke(Stroke(.2, 1, 0, 1.2, .3, 1))
    direct.stroke(Stroke(.2, 1, 0, 1.2, .3, palette[1]))
    assert _png(indexed.image()) == _png(direct.image())
    # Subtracao uint8 (inclusive quadrados >255) nao pode decidir a paleta.
    for typed in (False, True):
        uint_base = np.array(base, dtype=np.uint8)
        uint_palette = np.array(palette, dtype=np.uint8) if typed else palette
        safe = Canvas(200, 2, uint_base, palette=uint_palette, seed='flat-brush')
        with np.errstate(over='raise', invalid='raise'):
            safe.stroke(Stroke(.2, 1, 0, 1.2, .3, np.array(palette[1], dtype=np.uint8)))
            assert family(uint_base) == palette
            assert lavender(uint_base) == lavender(base)
        assert _png(safe.image()) == _png(indexed.image())
    bare = Canvas(32, 1, uint_base, seed='uint8')
    plain = Canvas(32, 1, base, seed='uint8')
    bare.stroke((.1, .5, 90, .3, .1, np.array((20, 210, 100), dtype=np.uint8)))
    plain.stroke((.1, .5, 90, .3, .1, (20, 210, 100)))
    assert _png(bare.image()) == _png(plain.image())
    print('OK: RGB uint8 em Canvas/stroke/family/lavender sem overflow')
    painted = np.any(np.asarray(indexed.image()) != base, axis=2)
    # Entrada ocupa toda a largura; saida tem comprimentos variados e extensoes.
    assert painted[86:115, 20].all() and not painted[:, :20].any()
    ends = np.where(painted, np.arange(200), -1).max(axis=1)[86:115]
    assert len(set(ends)) > 5 and ends.min() < 140 < ends.max() <= 170
    print('OK: RGB/indice equivalentes, entrada reta e fim em fios assimetricos')

    # Ângulo positivo sobe; extremos e máscaras não dependem da redução BOX.
    direction = Canvas(100, 1, base, 1, seed='direction')
    direction.stroke((.2, .2, 45, .5, .05, (50, 60, 70)))
    changed = np.any(np.asarray(direction.image()) != base, axis=2)
    assert changed[:70, 35:].any() and not changed[85:, :].any()
    region = scatter(np.random.default_rng(4), 3, palette, 3, 2, 0, 2,
                     (.1, .2), (.02, .04), region=(1, 1, 2, 2))
    assert all(1 <= s[0] <= 2 and 1 <= s[1] <= 2 for s in region)
    print('OK: angulo positivo sobe; scatter aceita numpy e respeita region')
    guide = np.zeros((16, 16, 3), dtype=np.uint8)
    guide[:, 8:] = 255
    dark, light = family((20, 20, 20)), family((235, 235, 235))
    marks = [Stroke(x, y, 0, .1, .02, 0) for x in (.1, .6, 1.1, -.4) for y in (.2, 1.2)]
    original = list(marks)
    for rng in (random.Random(2), np.random.default_rng(2)):
        colored = recolor(marks, guide, 1., [dark, light], rng)
        assert all(s.color in (dark if s.x_m % 1 < .5 else light) for s in colored)
        assert marks == original and not guide[:, :8].any()
        assert all(a[:5] == b[:5] for a, b in zip(marks, colored))
    # O inicio esta no escuro, mas o meio cruza a divisao; pesos fixos.
    crossing = Stroke(.45, .2, 0, .2, .02, 0)
    assert recolor([crossing], guide, 1., [dark, light], random.Random(0),
                   weights=(0, 1, 0))[0].color in light
    vertical = np.zeros((16, 16, 3), dtype=np.uint8)
    vertical[:8] = 255
    assert recolor([Stroke(.2,.6,90,.1,.02,0)], vertical, 1.,
                   [dark,light], random.Random(0))[0].color in light
    print('OK: recolor por ponto medio, wrap, familias separadas e entradas preservadas')

    print('SELFTEST PASSOU')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--demo', metavar='PNG', help='gravar folha de revisão')
    parser.add_argument('--selftest', action='store_true', help='executar asserts sem gravar arquivos')
    args = parser.parse_args()
    if args.selftest:
        _selftest()
    if args.demo:
        _demo(args.demo)
    if not (args.selftest or args.demo):
        parser.print_help()


if __name__ == '__main__':
    main()
