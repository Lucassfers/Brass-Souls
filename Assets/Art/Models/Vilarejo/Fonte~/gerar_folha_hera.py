"""Atlas 2x2 de folhas de hera (branco + alpha; a cor vem do shader Anime Foliage).

Uso: python gerar_folha_hera.py  ->  ../Materiais/Hera_Folha.png
Cada quadrante: pecíolo saindo do centro de baixo (v = 0.04), folha até v ~ 0.95.
"""
import math, pathlib
import numpy as np
from PIL import Image

OUT = pathlib.Path(__file__).resolve().parent.parent / "Materiais" / "Hera_Folha.png"
CELL, SS = 256, 4  # resolução final por folha e supersampling para a borda suave
N = CELL * SS

# lobos: (ângulo a partir de "cima" em graus, comprimento, meia-largura relativa)
VARIANTS = [
    [(0, 1.00, 0.52), (55, 0.80, 0.48), (-55, 0.80, 0.48), (112, 0.52, 0.44), (-112, 0.52, 0.44)],  # 5 lobos
    [(0, 1.00, 0.60), (64, 0.76, 0.54), (-64, 0.76, 0.54), (125, 0.38, 0.5), (-125, 0.38, 0.5)],                                          # 3 lobos
    [(0, 1.00, 0.85), (118, 0.46, 0.6), (-118, 0.46, 0.6)],                                        # coração
    [(-8, 1.00, 0.54), (52, 0.82, 0.5), (-66, 0.68, 0.48), (118, 0.44, 0.46), (-120, 0.4, 0.46)],                      # assimétrica
]
CENTER, L = np.array([0.5, 0.37]), 0.56


def leaf(lobes):
    y, x = (np.mgrid[0:N, 0:N] + 0.5) / N
    y = 1.0 - y  # v para cima
    qx, qy = x - CENTER[0], y - CENTER[1]
    mask = ((qx ** 2 + qy ** 2) < (0.22 * L) ** 2) & (qy > -0.02)  # miolo sem bolota embaixo
    vein = np.zeros_like(mask)
    for ang, length, width in lobes:
        a = math.radians(ang)
        dx, dy = math.sin(a), math.cos(a)
        along = qx * dx + qy * dy
        across = -qx * dy + qy * dx
        s = along / (L * length)
        profile = np.clip(1 - s, 0, 1) ** 0.6 * np.clip(2.0 * s + 0.5, 0, 1)  # lobo largo e cheio, ponta levemente aguda
        mask |= (s >= 0) & (s <= 1) & (np.abs(across) <= width * L * length * profile)
        vein |= (s > 0.03) & (s < 0.82) & (np.abs(across) < 0.0055 * (1.2 - s))
    stalk = (np.abs(qx) < 0.011) & (y > 0.04) & (y < CENTER[1])
    dist = np.sqrt(qx ** 2 + qy ** 2) / L
    value = np.where(vein, 1.0, 0.86 - 0.08 * np.clip(dist, 0, 1))  # nervuras claras, lâmina escurece na borda
    value = np.where(stalk & ~mask, 0.78, value)
    alpha = (mask | stalk).astype(np.float32)
    rgba = np.stack([value, value, value, alpha], -1).astype(np.float32)
    rgba[..., :3] *= rgba[..., 3:4]  # média pré-multiplicada evita halo escuro na borda
    small = rgba.reshape(CELL, SS, CELL, SS, 4).mean((1, 3))
    small[..., :3] /= np.maximum(small[..., 3:4], 1e-6)
    small[..., :3] = np.where(small[..., 3:4] > 0, small[..., :3], 0.86)  # cor sob o alpha 0 para o mipmap
    return small


atlas = np.zeros((2 * CELL, 2 * CELL, 4), np.float32)
for i, lobes in enumerate(VARIANTS):
    row, col = 1 - i // 2, i % 2  # variante 0 em baixo à esquerda (UV 0..0.5)
    atlas[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL] = leaf(lobes)
img = (np.clip(atlas, 0, 1) * 255 + 0.5).astype(np.uint8)
assert img[..., 3].max() == 255 and img[..., 3].min() == 0
Image.fromarray(img, "RGBA").save(OUT)
print("salvo", OUT)
