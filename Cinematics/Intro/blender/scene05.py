"""scene05: ink and watercolor, shared screen-fixed paper, 30 fps.
Blender: -b --python scene05.py -- [--preview] [--frames N-N].
"""
from pathlib import Path
import sys

ETHER = dict(hue=(0.55, 0.62), saturation=0.5, value=0.6, period=2.5, amplitude=0.25)
CONFIG = dict(resolution=(1920, 1080), fps=30, frame_width=16.0,
              paper_grain=0.25, ink_color="1F2B36")
CONFIG.update(dict(name="scene05", duration=10.0, push_in=0.0, pan=0.03, out_start=9.0, out_end=10.0,
    layers=[
        dict(name="L1_bg", fit="cover", overscan=1.10, ink_start=0.2, ink_end=2.8, color_start=1.5, color_end=4.2, ether=ETHER),
        dict(name="L2_village", fit="bottom", width=0.60, bottom=-0.04, ink_start=2.2, ink_end=4.2, color_start=3.6, color_end=5.6, ether=dict(ETHER, amplitude=0.12), drift=-0.015, parallax=0.5),
        dict(name="L3_foreground", fit="bottom", width=1.08, bottom=-0.015, ink_start=4.4, ink_end=5.6, color_start=5.2, color_end=6.6, sway_degrees=0.4, sway_period=5.0, parallax=1.4),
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

