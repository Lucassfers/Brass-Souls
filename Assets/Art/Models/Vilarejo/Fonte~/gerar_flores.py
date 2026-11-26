"""Atlas RGBA 2x2 de flores coloridas, 256 px por célula e borda recortada.

Uso: python gerar_flores.py -> ../Materiais/Flor_Atlas.png
Quadrantes UV: 0 roxa, 1 margarida branca, 2 trio amarelo, 3 rosa.
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parent.parent / "Materiais/Flor_Atlas.png"
CELL, SS = 256, 4
N = CELL * SS


def flower_cell(kind):
    y, x = (np.mgrid[:N, :N] + 0.5) / N
    y = 1 - y
    mask = np.zeros((N, N), dtype=bool)
    edge_distance = np.zeros((N, N), dtype=np.float32)
    rgba = np.zeros((N, N, 4), dtype=np.float32)
    palette = ((0.57, 0.33, 0.86), (0.97, 0.97, 0.92), (1.0, 0.82, 0.18), (0.96, 0.40, 0.62))
    color = np.array(palette[kind], dtype=np.float32)
    centers = [(0.5, 0.5, 1.0, 0.0)] if kind != 2 else [
        (0.33, 0.64, 0.55, 0.10), (0.69, 0.56, 0.52, 0.55), (0.46, 0.27, 0.49, -0.20)]
    for cx, cy, scale, rotation in centers:
        petal_mask = np.zeros_like(mask)
        distance = np.zeros_like(edge_distance)
        petals = 9 if kind == 1 else 5
        # Elipses superpostas: pétalas largas, arredondadas, sem talo comprido.
        for i in range(petals):
            angle = rotation + math.pi / 2 + i * math.tau / petals
            dx, dy = math.cos(angle), math.sin(angle)
            qx, qy = (x - cx) / scale, (y - cy) / scale
            along, across = qx * dx + qy * dy, -qx * dy + qy * dx
            r = np.sqrt(((along - 0.21) / 0.235)**2 + (across / (0.105 if kind == 1 else 0.155))**2)
            petal_mask |= r <= 1
            distance = np.maximum(distance, np.clip((1 - r) / 0.12, 0, 1))
        light = 0.80 + 0.20 * distance
        light += 0.025 * np.clip((y - cy) / scale, -0.4, 0.4)
        rgba[petal_mask, :3] = (color[None, None, :] * light[..., None])[petal_mask]
        mask |= petal_mask
        rr = np.sqrt(((x - cx) / scale)**2 + ((y - cy) / scale)**2)
        core = rr < (0.125 if kind == 1 else 0.105)
        ring = (rr < (0.139 if kind == 1 else 0.119)) & ~core
        rgba[ring, :3] = (0.79, 0.53, 0.12)
        rgba[core, :3] = (1.0, 0.81, 0.18) if kind != 2 else (0.90, 0.55, 0.11)
        mask |= core | ring
    rgba[..., 3] = mask
    # Média premultiplicada, como Hera_Folha: evita halo escuro no alpha/mipmap.
    rgba[..., :3] *= rgba[..., 3:4]
    small = rgba.reshape(CELL, SS, CELL, SS, 4).mean((1, 3))
    small[..., :3] /= np.maximum(small[..., 3:4], 1e-6)
    small[..., :3] = np.where(small[..., 3:4] > 0, small[..., :3], color)
    return small


if __name__ == "__main__":
    atlas = np.zeros((2 * CELL, 2 * CELL, 4), dtype=np.float32)
    for i in range(4):
        row, col = 1 - i // 2, i % 2
        atlas[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL] = flower_cell(i)
    pixels = (np.clip(atlas, 0, 1) * 255 + 0.5).astype(np.uint8)
    assert pixels[..., 3].min() == 0 and pixels[..., 3].max() == 255
    OUT.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(pixels, "RGBA").save(OUT)
    print("salvo", OUT)
