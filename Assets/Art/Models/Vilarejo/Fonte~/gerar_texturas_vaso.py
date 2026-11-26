"""Texturas pintadas determinísticas, sem dependências além de numpy e Pillow.

Uso: python gerar_texturas_vaso.py. Cores em sRGB; folhas em branco + alpha.
Quadrantes UV: 0 gerânio, 1 tufo oval, 2 coração, 3 ramo com cinco folhas.
"""
from pathlib import Path
import math
import random
import numpy as np
from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / 'Materiais'


def wood():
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
            for wrap in (-256, 0, 256):
                for rx, ry, shade in ((18, 7, .86), (12, 5, 1.12), (8, 3, .73), (3, 1, .60)):
                    d.ellipse((x + wrap - rx, y - ry, x + wrap + rx, y + ry), outline=tuple((base * shade).astype(int)), width=1)
        d.rectangle((0, top + 62, 255, top + 63), fill=(65, 43, 30))
        d.line((0, top, 255, top), fill=tuple((base * 1.24).astype(int)))
        for _ in range(9):
            x = rng.randrange(256)
            d.line((x, top + 1, min(255, x + rng.randrange(3, 10)), top + 1), fill=(192, 146, 90))
    return im


def tank_stone():
    """Pedra fria pintada, periódica nos dois eixos; sem ruído de alta frequência."""
    rng = random.Random('roda:pedra-tanque')
    y, x = np.mgrid[:256, :256] / 256
    value = np.zeros((256, 256))
    for _ in range(3):
        cx, cy = rng.random(), rng.random()
        dx = (x - cx + .5) % 1 - .5
        dy = (y - cy + .5) % 1 - .5
        value += rng.uniform(-15, 12) * np.exp(-(dx*dx+dy*dy)/rng.uniform(.025, .07))
    base = np.array((151, 154, 148))
    im = Image.fromarray(np.uint8(np.clip(base + value[..., None], 0, 255)))
    d = ImageDraw.Draw(im)
    def periodic(points, color, width=1):
        for ox in (-256, 0, 256):
            for oy in (-256, 0, 256):
                d.line([(px+ox, py+oy) for px, py in points], fill=color, width=width)
    # Lascas largas próximas das bordas da pedra, sem desenhar uma grade preta.
    for _ in range(12):
        px, py = rng.randrange(256), rng.choice((rng.randrange(9), 248+rng.randrange(8)))
        periodic([(px, py), (px+5, py-2), (px+rng.randrange(9, 20), py)], (184, 187, 178), 2)
    for _ in range(34):
        px, py = rng.randrange(256), rng.randrange(256)
        periodic([(px, py), (px+1, py+1)], (111, 119, 117))
    for _ in range(2):
        px, py = rng.randrange(256), rng.randrange(256)
        points = [(px, py), (px+8, py+9), (px+6, py+18), (px+17, py+27), (px+21, py+38)]
        periodic(points, (112, 121, 121))
        periodic([(a+1, b) for a, b in points], (171, 176, 169))
    return im


def soil():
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


def fabric():
    y, x = np.mgrid[:128, :128]
    gray = 195 + 19*np.cos(x/128*math.tau*3) + 4*np.cos(x/128*math.tau*6)
    gray = gray + ((x % 3 == 0) * 2 - (y % 3 == 0) * 2)
    gray = np.where(y > 113, gray * .77, gray)
    im = Image.fromarray(np.uint8(np.clip(gray, 0, 255))).convert('RGB')
    d = ImageDraw.Draw(im)
    d.line((0, 114, 127, 114), fill=(229, 229, 229))
    for x in range(0, 128, 8):
        d.line((x, 121, x+3, 118, x+6, 121), fill=(226, 226, 226), width=1)
        d.point((x+3, 124), fill=(234, 234, 234))
    return im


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


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    textures = {'Vaso_Madeira.png': wood(), 'Vaso_Terra.png': soil(), 'Cortina_Tecido.png': fabric(),
                'Pedra_Tanque.png': tank_stone()}
    atlas = Image.new('RGBA', (512,512))
    for i in range(4):
        atlas.paste(leaf(i), ((i%2)*256, (1-i//2)*256))
    textures['Folha_Vaso.png'] = atlas
    for name, im in textures.items():
        im.save(OUT / name)
        print(name, im.size, im.mode)
