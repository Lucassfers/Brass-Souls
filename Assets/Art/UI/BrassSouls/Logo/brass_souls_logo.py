"""
Procedural Brass Souls title logo, drawn in layers so the title screen can animate it.

    logo-back.png        clock dial (numerals, minute track)            static; the banner Image
    logo-gear.png        gear ring, square, centred on the pivot         turns slowly
    logo-hand-hour.png   \
    logo-hand-minute.png  > hands pointing to 12, square, centred        follow the local time
    logo-hand-second.png /
    logo-front.png       sword, ether, arc finials and wordmark         static, above the clockwork
    logo-layout.json     geometry read by the Unity builder (BrassLogoBuilder)
    brass-souls-logo.png still composite at 11:05:20, for use outside the game

The gear hides behind the wordmark band (|y - centre| < band), as if the nameplate covered it; its lower
copy is shaded darker in Unity to keep "light from above". The hands are not cut by the band (they would
vanish for hours): they pass behind the letters themselves and are shaded by the direction they point.
Moving layers use rotation-invariant shading and centred shadows, so their light does not turn with them.

Usage (any folder; Python 3 with Pillow and numpy):
    python brass_souls_logo.py            -> writes every file above next to this script
    python brass_souls_logo.py --preview  -> also writes brass-souls-logo-preview.png on black
See design.md ("Logo") for the rules behind the numbers.
"""
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 900, 520          # logical units; the Title Screen Banner shows them at 1000/900 scale
S = 3                    # output pixels per unit (3x covers 4K)
SS = 2                   # supersampling for anti-aliased masks
FONT = os.path.join(HERE, "..", "Fonts", "Cinzel-Regular.ttf")

CX, CY = 450, 262        # emblem centre and clock pivot
OUT_W, OUT_H = W * S, H * S
LOWER_SHADE = 0.8        # moving parts below the wordmark are this much darker (light from above)

GEAR = dict(r_out=186, band=6.5, teeth=48, tooth_h=7, tooth_w=8, inner_gap=7, inner_w=1.6)
HOUR = dict(base_w=6.5, neck_w=3.2, neck=58, eye_len=32, eye_w=17, hole=0.5, tip=9)
MINUTE = dict(base_w=4.8, neck_w=2.4, neck=92, eye_len=24, eye_w=12, hole=0.46, tip=12)
SECOND = dict(length=134, tail=30, width=1.3, weight_len=16, weight_w=9, hole=0.45)
STILL_TIME = (11, 5, 20)  # pose of the still composite: both hands rise in a V above the wordmark

BANDS = ["#cfa25a", "#a8783a", "#5e3f1d", "#a07438", "#c39552", "#553a1b"]  # reflection bands


def u(v):
    return int(round(v * S * SS))


def canvas():
    return Image.new("L", (W * S * SS, H * S * SS), 0)


def to_mask(img):
    return np.asarray(img.resize((OUT_W, OUT_H), Image.LANCZOS), dtype=np.float32) / 255.0


def blur(m, radius):
    img = Image.fromarray(np.clip(m * 255, 0, 255).astype(np.uint8))
    return np.asarray(img.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) / 255.0


def hexcol(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def polar(theta_deg, r):
    """Point at clock angle theta (degrees clockwise from 12) and radius r around the pivot."""
    t = math.radians(theta_deg)
    return CX + math.sin(t) * r, CY - math.cos(t) * r


# ---------------------------------------------------------------- geometry

def draw_wordmark(size, tracking, gap, weight):
    font = ImageFont.truetype(FONT, u(size))
    cap_h = -font.getbbox("H", anchor="ls")[1]
    baseline = u(CY) + cap_h / 2

    def word_image(word):
        layer = canvas()
        d = ImageDraw.Draw(layer)
        x = float(u(20))  # any origin works: the ink box is measured afterwards
        for ch in word:
            d.text((x, baseline), ch, font=font, anchor="ls", fill=255, stroke_width=u(weight), stroke_fill=255)
            x += font.getlength(ch) + u(tracking)
        return layer

    # Align the visible ink, not the advance widths, so the blade sits in an even gap.
    left, right = word_image("BRASS"), word_image("SOULS")
    a = left.transform(left.size, Image.AFFINE, (1, 0, left.getbbox()[2] - u(CX - gap / 2), 0, 1, 0))
    b = right.transform(right.size, Image.AFFINE, (1, 0, right.getbbox()[0] - u(CX + gap / 2), 0, 1, 0))
    img = Image.fromarray(np.maximum(np.asarray(a), np.asarray(b)))
    return img, (baseline - cap_h) / (S * SS), baseline / (S * SS)


POMMEL = [(CX, 22), (CX + 9, 33), (CX, 44), (CX - 9, 33)]
GRIP = [(CX - 5, 44), (CX + 5, 44), (CX + 5, 104), (CX - 5, 104)]
WRAPS = [[(CX - 7.5, y - 2), (CX + 7.5, y - 2), (CX + 7.5, y + 2), (CX - 7.5, y + 2)] for y in (58, 74, 90)]
GUARD = [(CX - 66, 110), (CX - 52, 103), (CX + 52, 103), (CX + 66, 110), (CX + 52, 117), (CX - 52, 117)]
BOSS = [(CX, 102), (CX + 8, 110), (CX, 118), (CX - 8, 110)]
BLADE = [(CX - 11, 118), (CX + 11, 118), (CX + 7, 452), (CX, 500), (CX - 7, 452)]

# Ether: gems set into the pommel and the guard boss, and a thin inlay along the blade ridge.
POMMEL_GEM = [(CX, 26.5), (CX + 5.5, 33), (CX, 39.5), (CX - 5.5, 33)]
BOSS_GEM = [(CX, 105.5), (CX + 4.5, 110), (CX, 114.5), (CX - 4.5, 110)]
# Runs almost to the point (the blade tip is at y 500; at 488 the blade is still ~3.5 wide).
INLAY = [(CX - 0.9, 126), (CX + 0.9, 126), (CX + 0.45, 462), (CX, 488), (CX - 0.45, 462)]
INLAY_FADE = (445, 488)   # the inlay dims out over its last stretch, right before the tip
ETHER_REGION = (72, 505, -43)  # soul smoke area: half width, lowest (below the tip) and highest logical y

# Clock face. XII, III, VI and IX are omitted: the sword holds the 12-6 axis, the wordmark the 3-9 axis.
# IIII rather than IV is the traditional clock-dial form.
NUMERALS = {1: "I", 2: "II", 4: "IIII", 5: "V", 7: "VII", 8: "VIII", 10: "X", 11: "XI"}


def draw_polys(polys, outline=0):
    img = canvas()
    d = ImageDraw.Draw(img)
    for poly in polys:
        d.polygon([(u(x), u(y)) for x, y in poly], fill=255,
                  outline=255 if outline else None, width=u(outline) if outline else 1)
    return img


def draw_band(half):
    img = canvas()
    ImageDraw.Draw(img).rectangle([0, u(CY - half), u(W), u(CY + half)], fill=255)
    return img


def draw_gear(r_out, band, teeth, tooth_h, tooth_w, inner_gap, inner_w):
    """Whole gear ring with every tooth; the band masks in Unity hide what passes behind the wordmark."""
    img = canvas()
    d = ImageDraw.Draw(img)
    def circle(r, fill):
        d.ellipse([u(CX - r), u(CY - r), u(CX + r), u(CY + r)], fill=fill)
    circle(r_out, 255)
    circle(r_out - band, 0)
    circle(r_out - band - inner_gap, 255)
    circle(r_out - band - inner_gap - inner_w, 0)
    for i in range(teeth):
        a = 360.0 * i / teeth
        t = math.radians(a)
        px, py = math.cos(t), math.sin(t)
        b0, b1 = polar(a, r_out - 1), polar(a, r_out + tooth_h)
        w0, w1 = tooth_w / 2, tooth_w * 0.72 / 2
        pts = [(b0[0] - px * w0, b0[1] - py * w0), (b1[0] - px * w1, b1[1] - py * w1),
               (b1[0] + px * w1, b1[1] + py * w1), (b0[0] + px * w0, b0[1] + py * w0)]
        d.polygon([(u(x), u(y)) for x, y in pts], fill=255)
    return img


def draw_finials(r_mid, half, k):
    """A diamond where each gear arc meets the wordmark band; they also hide the arcs' cut ends."""
    img = canvas()
    d = ImageDraw.Draw(img)
    x = math.sqrt(r_mid * r_mid - half * half)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = CX + sx * x, CY + sy * half
            d.polygon([(u(cx), u(cy - k)), (u(cx + k), u(cy)), (u(cx), u(cy + k)), (u(cx - k), u(cy))], fill=255)
    return img


def draw_dial(r_numerals, size, weight, r_track, tick):
    """Radial Roman numerals and a minute track inside the gear. Upper half: tops face out, as on a tower
    clock. Lower half: turned 180 degrees so they still read upright, as on a seal (VIII never reads IIIV)."""
    img = canvas()
    font = ImageFont.truetype(FONT, u(size))
    for hour, numeral in NUMERALS.items():
        glyph = Image.new("L", (u(size * 4), u(size * 2)), 0)
        ImageDraw.Draw(glyph).text((glyph.width / 2, glyph.height / 2), numeral, font=font, anchor="mm",
                                   fill=255, stroke_width=u(weight), stroke_fill=255)
        turn = hour * 30 if not 3 < hour < 9 else hour * 30 - 180
        glyph = glyph.rotate(-turn, resample=Image.BICUBIC, expand=True)
        x, y = polar(hour * 30, r_numerals)
        img.paste(255, (int(u(x) - glyph.width / 2), int(u(y) - glyph.height / 2)), glyph)
    d = ImageDraw.Draw(img)
    for minute in range(60):
        major = minute % 5 == 0
        length, width = (tick * 1.9, 1.7) if major else (tick, 1.1)
        theta = minute * 6
        a0, a1 = polar(theta, r_track - length), polar(theta, r_track)
        t = math.radians(theta)
        px, py = math.cos(t) * width / 2, math.sin(t) * width / 2
        pts = [(a0[0] - px, a0[1] - py), (a0[0] + px, a0[1] + py), (a1[0] + px, a1[1] + py), (a1[0] - px, a1[1] - py)]
        d.polygon([(u(x), u(y)) for x, y in pts], fill=255)
    return img


def hand_frame(theta_deg):
    t = math.radians(theta_deg)
    dx, dy, px, py = math.sin(t), -math.cos(t), math.cos(t), math.sin(t)
    return lambda x, y: (u(CX + px * x + dx * y), u(CY + py * x + dy * y))


def draw_hand(theta_deg, base_w, neck_w, neck, eye_len, eye_w, hole, tip):
    """Lozenge ("diamond-eye") clock hand: tapered shaft, hollow lozenge, short point."""
    img = canvas()
    P = hand_frame(theta_deg)
    d = ImageDraw.Draw(img)
    mid = neck + eye_len / 2
    d.polygon([P(-base_w / 2, 0), P(base_w / 2, 0), P(neck_w / 2, neck), P(-neck_w / 2, neck)], fill=255)
    d.polygon([P(0, neck), P(eye_w / 2, mid), P(0, neck + eye_len), P(-eye_w / 2, mid)], fill=255)
    d.polygon([P(0, mid - eye_len / 2 * hole), P(eye_w / 2 * hole, mid), P(0, mid + eye_len / 2 * hole),
               P(-eye_w / 2 * hole, mid)], fill=0)
    d.polygon([P(-neck_w / 2, neck + eye_len - 1), P(neck_w / 2, neck + eye_len - 1), P(0, neck + eye_len + tip)], fill=255)
    return img


def draw_second_hand(theta_deg, length, tail, width, weight_len, weight_w, hole):
    """Needle with a hollow lozenge counterweight on the tail, as on a station clock."""
    img = canvas()
    P = hand_frame(theta_deg)
    d = ImageDraw.Draw(img)
    d.polygon([P(-width / 2, -tail), P(width / 2, -tail), P(width * 0.3, length), P(-width * 0.3, length)], fill=255)
    mid = -tail + weight_len / 2 + 2
    d.polygon([P(0, mid - weight_len / 2), P(weight_w / 2, mid), P(0, mid + weight_len / 2), P(-weight_w / 2, mid)], fill=255)
    d.polygon([P(0, mid - weight_len / 2 * hole), P(weight_w / 2 * hole, mid), P(0, mid + weight_len / 2 * hole),
               P(-weight_w / 2 * hole, mid)], fill=0)
    return img


# ---------------------------------------------------------------- material

LIGHT = np.array([-0.35, -0.75, 0.56], dtype=np.float32)
LIGHT /= np.linalg.norm(LIGHT)


def metal(mask, y0, y1, stops, bevel, depth):
    """Static parts: vertical reflection bands between y0..y1 (logical), lit by a soft bevel from one light."""
    h, w = mask.shape
    yy = (np.arange(h, dtype=np.float32) / S)[:, None]
    t = np.broadcast_to(np.clip((yy - y0) / max(1e-3, y1 - y0), 0, 1), (h, w))
    cols = np.stack([hexcol(c) for c in stops])
    seg = t * (len(cols) - 1)
    i = np.clip(seg.astype(int), 0, len(cols) - 2)
    f = (seg - i)[..., None]
    base = cols[i] * (1 - f) + cols[i + 1] * f

    height = blur(mask, bevel * S)
    gy, gx = np.gradient(height)
    nx, ny, nz = -gx * depth, -gy * depth, np.ones_like(gx)
    norm = np.sqrt(nx * nx + ny * ny + nz * nz)
    diffuse = (nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]) / norm
    light = 1.0 + (diffuse - LIGHT[2]) * 1.6
    # Edges turned to the light catch a pale-gold glint; that is the only near-white in the logo.
    spec = np.clip((diffuse - 0.86) * 5.0, 0, 1)
    rgb = base * light[..., None]
    rgb = rgb + (hexcol("#fff0c4") - rgb) * (spec * 0.7)[..., None]
    return np.clip(rgb, 0, 1)


def turned(mask, ridge, edge, bevel):
    """Moving parts: rotation-invariant metal, bright along each part's ridge and darker at its edges."""
    t = np.clip(blur(mask, bevel * S) * 1.3, 0, 1)
    t = t * t * (3 - 2 * t)
    rgb = hexcol(edge) + (hexcol(ridge) - hexcol(edge)) * t[..., None]
    spec = np.clip((t - 0.93) * 10, 0, 1) * 0.35
    return np.clip(rgb + (hexcol("#fff0c4") - rgb) * spec[..., None], 0, 1)


def facets(shape_mask, axis, centre, lit=1.12, shade=0.70, soft=0.6):
    """Forged ridge: the side facing the light (left/top) is brighter, the other darker."""
    h, w = shape_mask.shape
    coord = (np.arange(w if axis == "x" else h, dtype=np.float32) / S) - centre
    side = np.clip(coord / soft, -1, 1)
    side = side[None, :] if axis == "x" else side[:, None]
    factor = np.where(side < 0, 1 + (lit - 1) * -side, 1 - (1 - shade) * side)
    return 1 + (np.broadcast_to(factor, (h, w)) - 1) * shape_mask


def over(dst_rgb, dst_a, src_rgb, src_a):
    a = src_a + dst_a * (1 - src_a)
    rgb = (src_rgb * src_a[..., None] + dst_rgb * (dst_a * (1 - src_a))[..., None]) / np.maximum(a, 1e-6)[..., None]
    return rgb, a


def layer(parts, shadow_drop):
    """Parts [(mask, rgb)] over a soft shadow and a dark rim. Moving layers use shadow_drop=0 (centred)."""
    union = np.max(np.stack([m for m, _ in parts if m is not None]), axis=0)
    rgb = np.zeros((OUT_H, OUT_W, 3), np.float32)
    a = np.zeros((OUT_H, OUT_W), np.float32)
    cast = np.roll(union, int(shadow_drop * S), axis=0) if shadow_drop else union
    rgb, a = over(rgb, a, np.zeros_like(rgb), blur(cast, 5 * S) * 0.75)
    rgb, a = over(rgb, a, np.broadcast_to(hexcol("#140d06"), rgb.shape), np.clip(blur(union, 1.2 * S) * 3.0, 0, 1))
    for mask, col in parts:
        rgb, a = over(rgb, a, np.broadcast_to(col, rgb.shape), mask)
    return rgb, a


def save(rgb, a, path, half=None):
    """Writes RGBA; with `half` (logical units) crops a square centred on the pivot."""
    img = Image.fromarray(np.clip(np.dstack([rgb, a]) * 255 + 0.5, 0, 255).astype(np.uint8), "RGBA")
    if half:
        r = int(round(half * S))
        img = img.crop((CX * S - r, CY * S - r, CX * S + r, CY * S + r))
    img.save(path)


# ---------------------------------------------------------------- build

def build(out_dir, preview=False):
    text_img, text_top, text_bottom = draw_wordmark(size=82, tracking=12, gap=62, weight=1.0)
    text = to_mask(text_img)
    band_half = max(CY - text_top, text_bottom - CY) + 18
    behind_band = 1 - to_mask(draw_band(band_half))
    upper = (np.arange(OUT_H, dtype=np.float32)[:, None] / S < CY).astype(np.float32)
    shade = upper + (1 - upper) * LOWER_SHADE   # what the Unity band masks do with the lower copies

    sword_polys = [POMMEL, GRIP, *WRAPS, GUARD, BOSS, BLADE]
    sword = to_mask(draw_polys(sword_polys))
    sword_clear = to_mask(draw_polys(sword_polys, outline=7))

    # Back: static dial, cut by the band and kept clear of the sword.
    dial = to_mask(draw_dial(r_numerals=145, size=22, weight=0.5, r_track=166, tick=3.4)) * behind_band * (1 - sword_clear)
    back = layer([(dial, metal(dial, 20, 500, BANDS, bevel=0.6, depth=6) * 0.9)], shadow_drop=2)
    save(*back, os.path.join(out_dir, "logo-back.png"))

    # Moving parts, drawn upright and cropped square around the pivot.
    gear = to_mask(draw_gear(**GEAR))
    gear_rgb = turned(gear, "#c79a55", "#6e4c25", bevel=1.0)
    moving = {
        "gear": (gear, gear_rgb, GEAR["r_out"] + GEAR["tooth_h"] + 6),
    }
    hands = {
        "hour": (lambda th: draw_hand(th, **HOUR), "#b78c4c", "#5e4220", HOUR["neck"] + HOUR["eye_len"] + HOUR["tip"] + 6),
        "minute": (lambda th: draw_hand(th, **MINUTE), "#b78c4c", "#5e4220", MINUTE["neck"] + MINUTE["eye_len"] + MINUTE["tip"] + 6),
        "second": (lambda th: draw_second_hand(th, **SECOND), "#dcbf86", "#7d5f34", max(SECOND["length"], SECOND["tail"]) + 6),
    }
    for name, (draw, ridge, edge, half) in hands.items():
        m = to_mask(draw(0))
        moving[name] = (m, turned(m, ridge, edge, bevel=0.5), half)
    sizes = {}
    for name, (m, col, half) in moving.items():
        file = "logo-gear.png" if name == "gear" else "logo-hand-%s.png" % name
        save(*layer([(m, col)], shadow_drop=0), os.path.join(out_dir, file), half=half)
        sizes[name] = 2 * half

    # Front: sword with ether, finials and wordmark.
    r_mid = GEAR["r_out"] - GEAR["band"] / 2
    finials = to_mask(draw_finials(r_mid, band_half, GEAR["band"] * 1.25))
    steel = np.maximum(sword, finials)
    bronze = metal(steel, 20, 500, BANDS, bevel=1.0, depth=9)
    blade, guard = to_mask(draw_polys([BLADE])), to_mask(draw_polys([GUARD]))
    pommel, boss, grip = to_mask(draw_polys([POMMEL])), to_mask(draw_polys([BOSS])), to_mask(draw_polys([GRIP]))
    # The boss sits on the guard, so it inherits the guard's top/bottom split and adds its own left/right one.
    lit = (facets(np.maximum(blade, grip), "x", CX) * facets(guard, "y", 110) * facets(boss, "x", CX)
           * facets(pommel, "x", CX) * facets(pommel, "y", 33, 1.08, 0.85))
    bronze = np.clip(bronze * lit[..., None], 0, 1)

    # Ether: the only colour besides metal, and the only element allowed a faint glow (it is energy).
    pommel_gem, boss_gem = to_mask(draw_polys([POMMEL_GEM])), to_mask(draw_polys([BOSS_GEM]))
    gems = np.maximum(pommel_gem, boss_gem)
    yy = (np.arange(OUT_H, dtype=np.float32) / S)[:, None]
    inlay = to_mask(draw_polys([INLAY])) * np.clip((INLAY_FADE[1] - yy) / (INLAY_FADE[1] - INLAY_FADE[0]), 0, 1) * 0.8
    glow = blur(np.maximum(gems, inlay), 3.0 * S) * 0.35
    gem_lit = (facets(gems, "x", CX, 1.45, 0.55) * facets(pommel_gem, "y", 33, 1.25, 0.7)
               * facets(boss_gem, "y", 110, 1.25, 0.7))
    letters = metal(text, text_top - 4, text_bottom + 4, ["#f4ead0", "#d9c08e", "#a68551", "#c9ab73"], bevel=1.2, depth=6)
    front = layer([(steel, bronze), (glow, hexcol("#4aa3ff")),
                   (gems, np.clip(hexcol("#3d8fe8") * gem_lit[..., None], 0, 1)),
                   (inlay, hexcol("#5fa9ee")), (text, letters)], shadow_drop=2)
    save(*front, os.path.join(out_dir, "logo-front.png"))

    up = lambda y: CY - y  # logical y (down) -> Unity offset from the pivot (up)
    layout = {
        "width": W, "height": H, "centerX": CX, "centerY": CY, "band": round(band_half, 2),
        "lowerShade": LOWER_SHADE, "gearSize": sizes["gear"], "hourSize": sizes["hour"],
        "minuteSize": sizes["minute"], "secondSize": sizes["second"],
        # Soul smoke is simulated at runtime (BrassSoulSmoke); it is emitted by the blue inlay itself.
        "ether": {"left": -ETHER_REGION[0], "right": ETHER_REGION[0],
                  "bottom": up(ETHER_REGION[1]), "top": up(ETHER_REGION[2]),
                  "lineX": 0, "lineTop": up(INLAY[0][1]), "lineBottom": up(INLAY[3][1]), "fadeFrom": up(INLAY_FADE[0])},
    }
    with open(os.path.join(out_dir, "logo-layout.json"), "w", encoding="utf-8") as f:
        json.dump(layout, f, indent=2)

    # Still composite, exactly as the title screen shows it at STILL_TIME with the gear at rest.
    h, m, s = STILL_TIME
    angles = {"gear": 0, "hour": (h % 12 + m / 60) * 30, "minute": (m + s / 60) * 6, "second": s * 6}
    rgb, a = back
    for name in ("gear", "hour", "minute", "second"):
        if name == "gear":
            part_rgb, part_a = layer([moving["gear"][:2]], shadow_drop=0)
            rgb, a = over(rgb, a, part_rgb * shade[..., None], part_a * behind_band)
        else:
            draw, ridge, edge, _ = hands[name]
            mask = to_mask(draw(angles[name]))
            part_rgb, part_a = layer([(mask, turned(mask, ridge, edge, bevel=0.5))], shadow_drop=0)
            light = LOWER_SHADE + (1 - LOWER_SHADE) * (math.cos(math.radians(angles[name])) + 1) / 2
            rgb, a = over(rgb, a, part_rgb * light, part_a)
    rgb, a = over(rgb, a, *front)
    still = os.path.join(out_dir, "brass-souls-logo.png")
    save(rgb, a, still)
    if preview:
        sheet = Image.new("RGBA", (OUT_W, OUT_H), (0, 0, 0, 255))
        sheet.alpha_composite(Image.open(still))
        sheet.convert("RGB").resize((OUT_W // 2, OUT_H // 2), Image.LANCZOS).save(still.replace(".png", "-preview.png"))


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    build(args[0] if args else HERE, "--preview" in sys.argv)
