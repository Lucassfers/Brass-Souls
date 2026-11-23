"""scene04: ink and watercolor, shared screen-fixed paper, 30 fps.
Blender: -b --python scene04.py -- [--preview] [--frames N-N].
"""
from pathlib import Path
import sys

ETHER = dict(hue=(0.55, 0.62), saturation=0.5, value=0.6, period=2.5, amplitude=0.25)
CONFIG = dict(resolution=(1920, 1080), fps=30, frame_width=16.0,
              paper_grain=0.25, ink_color="1F2B36")
CONFIG.update(dict(name="scene04", duration=9.0, push_in=0.08, pan=0.0, out_start=8.0, out_end=9.0,
    layers=[
        dict(name="L1_bg", fit="cover", overscan=1.10, ink_start=1.0, ink_end=3.2, color_start=2.4, color_end=4.8, direction="radial", center=(0.5, 0.5), ether=dict(ETHER, amplitude=0.12)),
        # 108% frame height, centered with the lower smoke extending beyond the frame.
        dict(name="L2_silhouette", pos=(0.5, 0.41), alpha=(0.10, 0.65), width=1.08*1080/1920*1536/1024, ink_start=0.2, ink_end=2.2, color_start=1.6, color_end=3.8, direction="radial", center=(0.5, 0.84), ether=dict(ETHER, hue=(0.54, 0.62), saturation=0.65, value=0.65, amplitude=0.60), bob=(0.004, 5.0)),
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

