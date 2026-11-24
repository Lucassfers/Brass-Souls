"""Generate the shared, grayscale leaf tuft using system Python + NumPy/Pillow.

Run from any directory: python ArtSource/Trees/generate_leaf_texture.py
No downloads, external source images or random state are needed.
"""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

SIZE = 512
SUPERSAMPLE = 4
BACKGROUND_GRAY = 224
OUTPUT = Path(__file__).resolve().parents[2] / "Assets/Art/Environment/Trees/Textures/Leaf_Cluster.png"
# Six overlapping broad leaves, rounded shoulders and gently pointed tips.
# Tuft spans about 85% of the card in both directions, with transparent margin.
LEAVES = [
    ((.50, .57), (.09, .25), .174, 226),
    ((.49, .56), (.40, .075), .185, 229),
    ((.51, .55), (.84, .14), .180, 228),
    ((.51, .56), (.925, .55), .178, 227),
    ((.48, .52), (.68, .925), .188, 226),
    ((.49, .53), (.13, .83), .185, 227),
]


def generate():
    resolution = SIZE * SUPERSAMPLE
    alpha = Image.new("L", (resolution, resolution), 0)
    gray = Image.new("L", (resolution, resolution), BACKGROUND_GRAY)
    mask_draw, color_draw = ImageDraw.Draw(alpha), ImageDraw.Draw(gray)
    for base, tip, width, value in LEAVES:
        base, tip = np.array(base), np.array(tip)
        axis = tip - base
        side = np.array([-axis[1], axis[0]]) / np.linalg.norm(axis)
        t = np.linspace(0, 1, 65)
        # Smooth pointed oval, a gently curved midrib, no saw-tooth outline.
        midrib = base + t[:, None] * axis + (np.sin(np.pi * t) * .018)[:, None] * side
        half = (np.sin(np.pi * t) ** .70 * width)[:, None] * side
        outline = np.concatenate([midrib + half, (midrib - half * .91)[::-1]])
        points = [tuple(p * resolution) for p in outline]
        mask_draw.polygon(points, fill=255)
        color_draw.polygon(points, fill=value)
        vein = [tuple(p * resolution) for p in midrib[8:56]]
        color_draw.line(vein, fill=value - 5, width=SUPERSAMPLE, joint="curve")

    alpha = np.array(alpha.resize((SIZE, SIZE), Image.Resampling.LANCZOS))
    gray = np.array(gray.resize((SIZE, SIZE), Image.Resampling.LANCZOS))
    # Limit the AA fringe to roughly one pixel; keep transparent RGB light.
    alpha[alpha < 12] = 0
    alpha[alpha > 243] = 255
    gray[alpha == 0] = round(float(gray[alpha == 255].mean()))
    rgba = np.dstack([gray, gray, gray, alpha]).astype(np.uint8)
    assert not np.any(alpha[[0, -1], :]) and not np.any(alpha[:, [0, -1]])
    assert np.array_equal(rgba[:, :, 0], rgba[:, :, 1])
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba).save(OUTPUT)
    print(f"TEXTURE {OUTPUT}: {SIZE}x{SIZE} RGBA; 6 leaves; coverage={(alpha > 127).mean():.1%}")


if __name__ == "__main__":
    generate()
