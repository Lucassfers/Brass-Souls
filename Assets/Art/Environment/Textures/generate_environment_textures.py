"""Gera as texturas de pedra e terra do mundo do Brass Souls.

Todas são tileáveis e saem em pares albedo + normal, no tom do "Crepúsculo de bronze":
pedra cinza quente e fria, pouca cor, com manchas de líquen e de ocre.

Uso:  python Assets/Art/Environment/Textures/generate_environment_textures.py
Requer Python 3 com numpy e Pillow. Edite este script, nunca os PNGs.
"""
from pathlib import Path

import numpy as np
from PIL import Image

SIZE = 1024
OUT = Path(__file__).parent


def tile_noise(beta, seed, sx=1.0, sy=1.0):
    """Ruído 1/f^beta tileável em 0..1, com média 0,5. sx/sy > 1 alisam o ruído naquele eixo."""
    rng = np.random.default_rng(seed)
    spectrum = np.fft.fft2(rng.standard_normal((SIZE, SIZE)))
    fy = np.fft.fftfreq(SIZE)[:, None] * sy
    fx = np.fft.fftfreq(SIZE)[None, :] * sx
    radius = np.sqrt(fx * fx + fy * fy)
    radius[0, 0] = 1.0
    spectrum /= radius ** beta
    spectrum[0, 0] = 0.0
    noise = np.real(np.fft.ifft2(spectrum))
    noise = 0.5 + 0.2 * (noise - noise.mean()) / noise.std()
    return np.clip(noise, 0.0, 1.0).astype(np.float32)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def rgb(r, g, b):
    return np.array([r, g, b], np.float32) / 255.0


def blend(base, color, amount):
    """Mistura uma cor sobre a imagem; amount é um mapa 0..1."""
    return base + (color[None, None, :] - base) * amount[..., None]


def normal_from_height(height, strength):
    """Normal em espaço tangente (convenção da Unity: +Y aponta para cima na textura)."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5
    nx, ny, nz = -dx * strength, dy * strength, np.ones_like(height)
    length = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal = np.stack([nx / length, ny / length, nz / length], -1)
    return np.round((normal * 0.5 + 0.5) * 255.0).astype(np.uint8)


def save(name, albedo, height, normal_strength):
    Image.fromarray(np.round(np.clip(albedo, 0.0, 1.0) * 255.0).astype(np.uint8)).save(OUT / f"{name}_Albedo.png")
    Image.fromarray(normal_from_height(height, normal_strength)).save(OUT / f"{name}_Normal.png")
    print(f"  {name}_Albedo.png, {name}_Normal.png")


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
    """Para cada pixel: distância até a borda da pedra e três sorteios por pedra."""
    rng = np.random.default_rng(seed)
    dist = np.full((SIZE, SIZE), -1000.0, np.float32)
    tone = np.zeros((SIZE, SIZE), np.float32)
    value = np.ones((SIZE, SIZE), np.float32)
    lift = np.zeros((SIZE, SIZE), np.float32)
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
        value[rows, cols] = rng.uniform(0.86, 1.12)
        tilt_x, tilt_y = rng.uniform(-0.12, 0.12, 2)
        lift[rows, cols] = rng.uniform(0.0, 0.35) + (lx / half_w) * tilt_x + (ly / half_h) * tilt_y
    return dist, tone, value, lift


def build_stone(name, rects, gap, radius, bevel, warm, cool, grout, seed, wall):
    dist, tone, value, lift = raster_slabs(rects, gap, radius, seed)
    fine = tile_noise(1.0, seed + 1)
    mid = tile_noise(1.8, seed + 2)
    low = tile_noise(2.6, seed + 3)
    low2 = tile_noise(2.6, seed + 4)

    # Borda lascada: o ruído empurra o contorno para dentro e para fora.
    edge = dist + (mid - 0.5) * bevel * 1.6 + (fine - 0.5) * bevel * 0.5
    mask = smoothstep(0.0, bevel, edge)

    # Rachaduras: curvas de nível de um ruído largo, só em parte das pedras.
    ridge = np.abs(low2 - 0.5 + (mid - 0.5) * 0.05)
    cracks = smoothstep(0.006, 0.0015, ridge) * (tone < 0.22) * smoothstep(bevel, bevel * 2.5, edge)

    # Desgaste: pequenas cavidades na face da pedra.
    pits = smoothstep(0.66, 0.80, tile_noise(1.5, seed + 6)) * mask

    height = mask * (0.55 + lift * 0.45 + (mid - 0.5) * 0.30 + (fine - 0.5) * 0.10)
    height += (1.0 - mask) * fine * 0.05
    height -= cracks * 0.3 + pits * 0.10

    stone = warm[None, None, :] * (1.0 - tone[..., None]) + cool[None, None, :] * tone[..., None]
    stone *= (value * (0.84 + 0.32 * low) * (0.90 + 0.20 * mid) * (0.94 + 0.12 * fine))[..., None]
    stone *= (1.0 - 0.22 * pits)[..., None]
    # Aresta gasta um pouco mais clara, logo depois da junta.
    stone *= (1.0 + 0.09 * smoothstep(bevel * 2.2, bevel, edge) * mask)[..., None]

    lichen = smoothstep(0.58, 0.72, low2) * (0.35 + 0.65 * smoothstep(bevel * 6.0, 0.0, edge))
    stone = blend(stone, rgb(96, 100, 82), lichen * 0.34)
    ochre = smoothstep(0.62, 0.78, 1.0 - low)
    stone = blend(stone, rgb(132, 106, 70), ochre * 0.22)

    if wall:
        # Escorridos verticais e a base mais escura e úmida, junto ao chão.
        streaks = tile_noise(2.0, seed + 5, sx=1.0, sy=8.0)
        stone *= (0.90 + 0.20 * streaks)[..., None]
        v = 1.0 - (np.arange(SIZE, dtype=np.float32)[:, None] + 0.5) / SIZE
        base = 1.0 - smoothstep(0.0, 0.24, v)
        stone *= (1.0 - 0.20 * base)[..., None]
        stone = blend(stone, rgb(74, 80, 60), np.broadcast_to(base, (SIZE, SIZE)) * (0.10 + 0.25 * low2))

    joint = grout[None, None, :] * (0.75 + 0.5 * fine)[..., None]
    joint = blend(joint, rgb(62, 66, 46), smoothstep(0.5, 0.7, low2) * 0.6)

    albedo = joint + (stone - joint) * mask[..., None]
    albedo *= (1.0 - 0.55 * cracks)[..., None]
    save(name, albedo, height, 9.0)


def build_soil(name, seed):
    rng = np.random.default_rng(seed)
    fine = tile_noise(1.0, seed + 1)
    mid = tile_noise(1.8, seed + 2)
    low = tile_noise(2.6, seed + 3)

    height = low * 0.5 + mid * 0.35 + fine * 0.15
    albedo = rgb(78, 69, 58)[None, None, :] * (0.74 + 0.5 * (low * 0.5 + mid * 0.5))[..., None]
    albedo = blend(albedo, rgb(70, 74, 54), smoothstep(0.55, 0.75, low) * 0.45)
    albedo *= (0.93 + 0.14 * fine)[..., None]

    # Seixos espalhados.
    pebble_mask = np.zeros((SIZE, SIZE), np.float32)
    pebble_height = np.zeros((SIZE, SIZE), np.float32)
    pebble_value = np.ones((SIZE, SIZE), np.float32)
    for _ in range(320):
        cx, cy = rng.integers(0, SIZE, 2)
        rx = rng.uniform(4.0, 15.0)
        ry = rx * rng.uniform(0.6, 1.0)
        angle = rng.uniform(0.0, np.pi)
        reach = int(np.ceil(rx)) + 1
        offs = np.arange(-reach, reach + 1, dtype=np.float32)
        ox, oy = offs[None, :], offs[:, None]
        px = (ox * np.cos(angle) + oy * np.sin(angle)) / rx
        py = (-ox * np.sin(angle) + oy * np.cos(angle)) / ry
        d = np.sqrt(px * px + py * py)
        rows = ((cy + np.arange(-reach, reach + 1)) % SIZE)[:, None]
        cols = ((cx + np.arange(-reach, reach + 1)) % SIZE)[None, :]
        shape = smoothstep(1.0, 0.75, d)
        bump = np.sqrt(np.clip(1.0 - d * d, 0.0, 1.0))
        inside = shape > pebble_mask[rows, cols]
        pebble_mask[rows, cols] = np.where(inside, shape, pebble_mask[rows, cols])
        pebble_height[rows, cols] = np.where(inside, bump, pebble_height[rows, cols])
        pebble_value[rows, cols] = np.where(inside, rng.uniform(0.8, 1.15), pebble_value[rows, cols])

    pebbles = rgb(112, 106, 98)[None, None, :] * (pebble_value * (0.9 + 0.2 * fine))[..., None]
    albedo = albedo + (pebbles - albedo) * pebble_mask[..., None]
    height = height * (1.0 - pebble_mask * 0.5) + pebble_height * pebble_mask * 0.6
    save(name, albedo, height, 7.0)


def main():
    print("Gerando texturas em", OUT)

    # Piso: lajes de tamanhos variados. A textura cobre 4 m, então as fiadas têm de 0,75 a 1,25 m.
    floor_rows = [256, 192, 320, 256]
    build_stone("Stone_Floor", slab_layout(floor_rows, 200, 460, seed=11), gap=9, radius=14, bevel=11,
                warm=rgb(122, 113, 100), cool=rgb(103, 107, 111), grout=rgb(46, 42, 37), seed=20, wall=False)

    # Parede: silhares em quatro fiadas de 0,5 m. A textura cobre 2 m, a altura da parede.
    wall_rows = [256, 256, 256, 256]
    build_stone("Stone_Wall", slab_layout(wall_rows, 250, 520, seed=31), gap=8, radius=8, bevel=10,
                warm=rgb(112, 105, 95), cool=rgb(94, 98, 103), grout=rgb(40, 37, 34), seed=40, wall=True)

    # Terra seca do entorno. A textura cobre 6 m.
    build_soil("Soil", seed=60)


if __name__ == "__main__":
    main()
