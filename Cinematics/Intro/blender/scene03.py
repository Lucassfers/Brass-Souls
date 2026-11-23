"""scene03: ink and watercolor, shared screen-fixed paper, 30 fps.
Blender: -b --python scene03.py -- [--preview] [--frames N-N].
"""
from pathlib import Path
import sys

ETHER = dict(hue=(0.55, 0.62), saturation=0.5, value=0.6, period=2.5, amplitude=0.25)
CONFIG = dict(resolution=(1920, 1080), fps=30, frame_width=16.0,
              paper_grain=0.25, ink_color="1F2B36")
CONFIG.update(dict(name="scene03", duration=10.0, push_in=0.0, pan=0.0, pan_y=0.95, out_start=9.0, out_end=10.0,
    layers=[
        # 2.30 frame widths preserve this landscape PNG's aspect while giving
        # almost two frame heights: the camera starts over the city, ends below.
        dict(name="L1_bg", pos=(0.5, 0.0), width=2.30, ink_start=0.2, ink_end=3.0, color_start=1.5, color_end=4.5, ether=ETHER),
        # The builder's alpha smoothstep maps a fully opaque pixel to ~0.85.
        dict(name="L2_souls", pos=(0.5, 0.62), width=0.55, alpha=(0.0, 1.325), ink_start=None, color_start=3.6, color_end=5.6, move=(0, -0.10), bob=(0.004, 4.0), glow_pulse=(2.0, 0.3), parallax=1.0),
        dict(name="L3_pipes", fit="bottom", width=1.06, bottom=0.36, ink_start=4.2, ink_end=5.6, color_start=5.2, color_end=6.8, parallax=1.4),
    ]))


def scene_config():
    here = Path(__file__).resolve().parent
    return dict(CONFIG, image_dir=here.parent/"illustrations"/CONFIG["name"],
                paper_image=here.parent/"illustrations/scene01/L0_paper.png",
                output_dir=here.parent/"renders"/CONFIG["name"])


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from intro_builder import build_scene, render, parse_args
    args = parse_args()
    config = scene_config()
    render(build_scene(config), config, preview=args.preview, frames=args.frames)

