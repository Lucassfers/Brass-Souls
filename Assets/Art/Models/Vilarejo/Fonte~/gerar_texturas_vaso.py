"""Texturas pintadas determinísticas, sem dependências além de numpy e Pillow.

Uso: python gerar_texturas_vaso.py. Cores em sRGB; folhas em branco + alpha.
Quadrantes UV: 0 gerânio, 1 tufo oval, 2 coração, 3 ramo com cinco folhas.
"""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import json
import math
import random
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'ArtSource' / 'Pincel'))
from pincel import Canvas, family, lavender, scatter, recolor, Stroke, calibrated_normal
sys.path.insert(0, str(ROOT / 'Assets' / 'Art' / 'Environment' / 'Textures'))
from generate_anime_textures import REFERENCE, LUMA, calibrate, report, detail_mask, detail_pass

OUT = Path(__file__).resolve().parent.parent / 'Materiais'


def surface(name, n=256, value_step=.04):
    base = tuple(round(v) for v in REFERENCE[name])
    palette = family(base, value_step=value_step)
    # Um tile UV como antes; nenhuma escala de material/mesh e modificada.
    return Canvas(n, 1., base, seed=name, palette=palette), palette, random.Random(name)


def esboco_vaso_madeira(return_knots=False):
    knots = []
    rng = random.Random('det03:madeira-pintada')
    im = Image.new('RGB', (256, 256))
    d = ImageDraw.Draw(im)
    for board in range(4):
        top = board * 64
        base = np.array((153, 106, 61)) * rng.uniform(.92, 1.08)
        for y in range(64):
            shade = 1 + .025 * math.cos(y / 64 * math.tau)
            d.line((0, top + y, 255, top + y), fill=tuple((base * shade).astype(int)))
        for line in range(9):
            y = top + 6 + line * 6
            phase = rng.uniform(0, math.tau)
            pts = [(x, y + 2 * math.sin(x / 256 * math.tau + phase) + math.sin(x / 256 * math.tau * 2 + phase)) for x in range(257)]
            d.line(pts, fill=tuple((base * rng.uniform(.78, .88)).astype(int)), width=1 if line % 3 else 2)
            if line % 3 == 0:
                d.line([(x, yy - 1) for x, yy in pts], fill=tuple((base * 1.09).astype(int)), width=1)
        for _ in range(1 + board % 2):
            x, y = rng.randrange(256), top + rng.randrange(16, 49)
            knots.append((x,y))
            for wrap in (-256, 0, 256):
                for rx, ry, shade in ((18, 7, .86), (12, 5, 1.12), (8, 3, .73), (3, 1, .60)):
                    d.ellipse((x + wrap - rx, y - ry, x + wrap + rx, y + ry), outline=tuple((base * shade).astype(int)), width=1)
        d.rectangle((0, top + 62, 255, top + 63), fill=(65, 43, 30))
        d.line((0, top, 255, top), fill=tuple((base * 1.24).astype(int)))
        for _ in range(9):
            x = rng.randrange(256)
            d.line((x, top + 1, min(255, x + rng.randrange(3, 10)), top + 1), fill=(192, 146, 90))
    return (im, knots) if return_knots else im

def esboco_vaso_terra():
    rng = random.Random('det03:terra-umida')
    im = Image.new('RGB', (256, 256), (60, 40, 31))
    d = ImageDraw.Draw(im)
    # Todas as marcas atravessam as bordas com cópias periódicas nos dois eixos.
    for _ in range(140):
        x, y = rng.randrange(256), rng.randrange(256)
        rx, ry = rng.randrange(3, 12), rng.randrange(2, 7)
        kind = rng.randrange(10)
        color = rng.choice(((83, 57, 41), (94, 64, 44), (72, 48, 35))) if kind < 7 else ((100, 113, 123) if kind == 7 else (69, 94, 43))
        for dx in (-256, 0, 256):
            for dy in (-256, 0, 256):
                xx, yy = x + dx, y + dy
                d.ellipse((xx-rx, yy-ry, xx+rx, yy+ry), fill=color)
                d.arc((xx-rx+1, yy-ry, xx+rx-1, yy+ry), 195, 310, fill=tuple(min(255, c+13) for c in color), width=1)
    for _ in range(13):
        x, y = rng.randrange(256), rng.randrange(256)
        pts = [(x+i*3, y+int(3*math.sin(i*.6))) for i in range(7)]
        for dx in (-256, 0, 256):
            for dy in (-256, 0, 256):
                d.line([(xx+dx, yy+dy) for xx, yy in pts], fill=(127, 96, 64), width=1)
    return im


def wood(with_height=False):
    sketch, knots = esboco_vaso_madeira(return_knots=True)
    guide = np.roll(np.array(sketch), -32, axis=0)
    base = tuple(round(v) for v in REFERENCE['Vaso_Madeira'])
    families = [family((153,106,61), value_step=.035),
                family(lavender((65,43,30), .18), value_step=.02)]
    palette, rng = families[0], random.Random('Vaso_Madeira')
    canvas = Canvas(256, 1., base, seed='Vaso_Madeira')
    yy = np.indices((256,256))[0]
    phase = (yy+32) % 256
    solid = phase % 64 < 62
    for board in range(4):
        mask = solid & (phase//64 == board)
        strokes = scatter(rng, 1., palette, 3, 2.8, 0, 3,
                          (.15,.45), (.012,.025), cross_frac=0,
                          region=(0, board/4, 1, (board+1)/4))
        strokes = [s._replace(y_m=1-s.y_m+32/256) for s in strokes]
        canvas.paint(recolor(strokes, guide, 1., families[:1], rng), mask)
    # A segunda passada segue veios e aneis dos nos do esboco.
    detail_pass(canvas, guide, families[:1], rng, mask=solid,
                length=(.012,.035), width=(.0039,.0078), coverage=3.)
    # Aneis curtos tangentes preservam os nos, sem copiar pixels do esboco.
    knot_families = [families[0], family((110,76,44), value_step=.025)]
    knot_detail = detail_mask(guide, threshold=8) & solid
    marks = []
    for cx,cy in knots:
        for rx,ry in ((18,7), (12,5), (8,3), (3,1)):
            for t in np.linspace(0, math.tau, max(12,rx*6), endpoint=False):
                px,py = cx+rx*math.cos(t), (cy-32+ry*math.sin(t)) % 256
                angle = math.atan2(-ry*math.cos(t), -rx*math.sin(t))
                length = .009
                marks.append(Stroke(px/256-.5*length*math.cos(angle),
                                    1-py/256-.5*length*math.sin(angle),
                                    math.degrees(angle), length, 1/256, 0))
    canvas.paint(recolor(marks, guide, 1., knot_families, rng), knot_detail)
    joints = [Stroke(0, 1-y/256, 0, 1., 2/256, families[1][3]) for y in range(31,256,64)]
    canvas.paint(joints, ~solid)
    depressed = ~solid
    y, x = np.mgrid[:256,:256]
    for cx, cy in knots:
        dx = (x-cx+128)%256-128
        dy = (y-(cy-32)+128)%256-128
        depressed |= (dx/8)**2+(dy/3)**2 < 1
    im = calibrate(canvas.image(), REFERENCE['Vaso_Madeira'])
    height = canvas.height()-depressed.astype(float)
    return (im,height) if with_height else im


def tank_stone(with_height=False):
    """Um bloco de pedra fria; lascas na borda e duas fissuras, sem grade nova."""
    canvas, palette, rng = surface('Pedra_Tanque', value_step=.043)
    strokes = scatter(rng, 1., palette, 3, 2., rng.uniform(0, 180), 12,
                      (.08, .25), (.03, .07), cross_frac=0)
    canvas.paint([s._replace(color=rng.choice((4, 5))) if s.y_m > 2/3 else s for s in strokes])
    for region in ((0, 0, 1, .035), (0, .965, 1, 1)):
        chips = scatter(rng, 1., palette, 5, .8, 10, 20,
                        (.035, .08), (.008, .016), cross_frac=0, region=region)
        canvas.paint(chips)
    im = canvas.image()
    cracks = Image.new('L', im.size)
    crack_draw = ImageDraw.Draw(cracks)
    d = ImageDraw.Draw(im)
    for _ in range(2):
        px, py = rng.randrange(256), rng.randrange(256)
        points = [(px, py), (px+8, py+9), (px+6, py+18), (px+17, py+27), (px+21, py+38)]
        for ox in (-256, 0, 256):
            for oy in (-256, 0, 256):
                d.line([(x+ox, y+oy) for x,y in points], fill=lavender((112,121,121), .2))
                crack_draw.line([(x+ox,y+oy) for x,y in points], fill=255)
    im = calibrate(im, REFERENCE['Pedra_Tanque'])
    height = canvas.height()-np.asarray(cracks).astype(bool)
    return (im,height) if with_height else im


def soil(with_height=False):
    guide = np.array(esboco_vaso_terra())
    families = [family((66,44,32), value_step=.018),
                family((94,106,115), value_step=.015),
                family((66,89,42), value_step=.015)]
    canvas = Canvas(256, 1., (60,40,31), seed='Vaso_Terra')
    rng = random.Random('Vaso_Terra')
    # Detalhes tem familias proprias e ficam reservados para a passada curta.
    pebble = (guide[:,:,2] > guide[:,:,0])
    leaves = (guide[:,:,1] > guide[:,:,0]+10)
    detail = detail_mask(guide, threshold=12, radius=12) & (pebble | leaves)
    ground = ~(pebble | leaves)
    strokes = scatter(rng, 1., families[0], 3, 2.2, 10, 20,
                      (.04,.12), (.015,.04), cross_frac=0)
    canvas.paint(recolor(strokes, guide, 1., families[:1], rng), ground)
    # Componentes periodicos: cada pedrinha/folha recebe 2-4 marcas curtas.
    seen = np.zeros((256,256), bool)
    for material, mask in ((families[1],pebble), (families[2],leaves)):
        for y,x in zip(*np.where(mask & detail)):
            if seen[y,x]:
                continue
            stack, points = [(y,x)], []
            seen[y,x] = True
            while stack:
                py,px = stack.pop()
                points.append((py,px))
                for ny,nx in (((py-1)%256,px),((py+1)%256,px),(py,(px-1)%256),(py,(px+1)%256)):
                    if mask[ny,nx] and not seen[ny,nx]:
                        seen[ny,nx] = True
                        stack.append((ny,nx))
            if len(points) < 3:
                continue
            component = np.zeros_like(mask)
            rows,cols = np.array(points).T
            component[rows,cols] = True
            # Duas a quatro bandas curtas recortadas pelo detalhe original.
            marks = []
            for band in np.array_split(np.array(sorted(points)), min(4,max(2,len(points)//24))):
                py,px = band[len(band)//2]
                marks.append(Stroke(px/256-.012, 1-py/256, 0, .024, .012, 0))
            canvas.paint(recolor(marks, guide, 1., [material], rng), component & detail)
    im = calibrate(canvas.image(), REFERENCE['Vaso_Terra'])
    return (im,canvas.height()) if with_height else im


def fabric(with_height=False):
    canvas, palette, rng = surface('Cortina_Tecido', n=128, value_step=.025)
    yy, xx = np.mgrid[:128, :128]
    # Conserva tres dobras e barra inferior; toda a trama agora e tinta.
    folds = np.rint(2*np.cos(xx/128*math.tau*3)+.5*np.cos(xx/128*math.tau*6)).astype(int)
    hem = np.abs((yy-114+64) % 128-64) <= 7
    levels = np.clip(3+folds-hem*2, 0, 6)
    for angle in (0, 90):
        strokes = scatter(rng, 1., palette, 3, 1.5, angle, 2,
                          (.05, .16), (.008, .016), cross_frac=0)
        # Mascara por nivel conserva a dobra por baixo das duas passadas cruzadas.
        for index in range(7):
            canvas.paint([s._replace(color=index) for s in strokes], levels == index)
    im = canvas.image()
    d = ImageDraw.Draw(im)
    for x in range(0,128,8):
        d.line((x,118,x+3,115,x+6,118), fill=palette[6])
        d.point((x+3,121), fill=palette[6])
    im = calibrate(im, REFERENCE['Cortina_Tecido'])
    return (im,canvas.height()) if with_height else im


def leaf(kind):
    n = 512  # 2x supersampling por célula
    y, x = (np.mgrid[:n, :n] + .5) / n
    y = 1-y
    mask = np.zeros((n, n), bool)
    veins = mask.copy()
    if kind == 0:
        qx, qy = x-.5, y-.56
        angle = np.arctan2(qy, qx)
        r = np.sqrt(qx*qx + qy*qy)
        edge = .33 * (1 + .11*np.cos(7*angle) + .025*np.cos(21*angle))
        mask = r < edge
        for a in np.linspace(0, math.tau, 7, endpoint=False):
            along, across = qx*np.cos(a)+qy*np.sin(a), -qx*np.sin(a)+qy*np.cos(a)
            veins |= (along > 0) & (along < .29) & (np.abs(across) < .004)
        mask |= (np.abs(x-.5) < .009) & (y > .07) & (y < .48)
    elif kind == 2:
        qx, qy = (x-.5)/.35, (y-.56)/.34
        mask = (qx*qx + qy*qy - 1)**3 - qx*qx*qy**3 < 0
        mask &= y > .2
        veins = np.abs(x-.5) < .005
        for sign in (-1, 1):
            for level in (.39, .50, .62):
                veins |= (np.abs(y-level-sign*(x-.5)*.55)<.004) & (sign*(x-.5)>0)
        mask |= (np.abs(x-.5)<.009) & (y>.06) & (y<.35)
    else:
        # Tufo compacto de ovais e ramo pendente: 5 lâminas e pecíolos ligados.
        centers = [(.32,.40,-.65),(.68,.42,.65),(.31,.65,-.8),(.69,.67,.8),(.5,.82,0)] if kind == 1 else [(.34,.24,-.65),(.66,.39,.65),(.34,.53,-.65),(.66,.68,.65),(.5,.84,0)]
        mask |= (np.abs(x-.5)<.009) & (y>.05) & (y<.87)
        for cx, cy, a in centers:
            dx, dy = x-cx, y-cy
            along, across = dx*np.sin(a)+dy*np.cos(a), dx*np.cos(a)-dy*np.sin(a)
            oval = (along/.14)**2+(across/.085)**2 < 1
            mask |= oval
            veins |= oval & (np.abs(across)<.004)
            # Pecíolo até o eixo central.
            if cx != .5:
                t = (x-.5)/(cx-.5)
                mask |= (t>=0)&(t<=1)&(np.abs(y-(cy-.07+t*.07))<.006)
    # Margem transparente de 8 pixels na resolu??o final de cada c?lula.
    mask &= (x >= 8/256) & (x < 248/256) & (y >= 8/256) & (y < 248/256)
    gray = .87 + .055*y - .035*np.cos(x*math.tau)
    gray = np.where(veins, .98, gray)
    rgba = np.stack([gray, gray, gray, mask.astype(float)], -1)
    rgba[..., :3] *= rgba[..., 3:4]
    rgba = rgba.reshape(256,2,256,2,4).mean((1,3))
    rgba[..., :3] /= np.maximum(rgba[..., 3:4], 1e-6)
    rgba[..., :3] = np.where(rgba[..., 3:4]>0, rgba[..., :3], .9)
    return Image.fromarray(np.uint8(np.clip(rgba,0,1)*255+.5))


def main():
    from gerar_texturas_vila import normal_sheet
    OUT.mkdir(parents=True, exist_ok=True)
    stats = {}
    for name, generate in (('Vaso_Madeira',wood), ('Vaso_Terra',soil),
                           ('Cortina_Tecido',fabric), ('Pedra_Tanque',tank_stone)):
        im, height = generate(with_height=True)
        path = OUT / (name+'.png')
        if path.exists():
            with Image.open(path) as source:
                im = source.copy()
        else:
            im.save(path)
        a = np.asarray(im, float)
        y = a @ LUMA
        target = np.array(REFERENCE[name]) @ LUMA
        assert im.mode == 'RGB' and im.size == ((128,128) if name == 'Cortina_Tecido' else (256,256))
        assert abs(y.mean()/target-1) <= .05, (name, 'media')
        for axis in (0,1):
            seam = np.abs(np.take(a,0,axis)-np.take(a,-1,axis)).mean()
            assert seam <= 1.5*np.abs(np.diff(a,axis=axis)).mean(), (name,'emenda',axis)
        if name in ('Pedra_Tanque','Vaso_Terra'):
            limits = (10,18) if name == 'Pedra_Tanque' else (6,12)
            assert limits[0] <= y.std() <= limits[1], (name,y.std())
        limits = (.06,.15) if name == 'Cortina_Tecido' else (.10,.25)
        normal, strength, slope = calibrated_normal(height,limits)
        normal.save(OUT / (name+'_Normal.png'))
        stats[name] = dict(normal_strength=strength, normal_abs_xy=slope, desvio_Y=float(y.std()))
        print(name, stats[name], flush=True)
    review = ROOT/'.boss/tex'
    review.mkdir(parents=True,exist_ok=True)
    (review/'normais_vaso.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
    normal_sheet()


if __name__ == '__main__':
    main()
