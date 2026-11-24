"""Scene 01: a legend painted onto living parchment.

Usage: blender -b --python scene01.py -- [--preview] [--frames A-B]
The default renders all 270 full-resolution PNGs; no encoder is invoked.
"""
from pathlib import Path
import sys

CONFIG = {
    "name": "scene01",
    "resolution": (1920, 1080),
    "fps": 30,
    "duration": 9.0,
    "frame_width": 16.0,
    "push_in": 0.06,
    "pan": 0.02,
    "paper_grain": 0.25,
    "out_start": 8.0,
    "out_end": 9.0,
    "ink_color": "1F2B36",
    "layers": [
        {"name": "L0_paper", "fit": "cover", "overscan": 1.14,
         "ink_start": None, "color_start": None, "parallax": 0.0},
        {"name": "L1_sky", "fit": "cover", "overscan": 1.14,
         "ink_start": None, "color_start": 0.4, "color_end": 3.2,
         "parallax": 0.3, "drift": 0.012, "direction": (0.65, 0.35)},
        {"name": "L2_city", "fit": "bottom", "width": 0.92,
         "bottom": -0.03, "alpha": (0.15, 0.60),
         "ink_start": 0.3, "ink_end": 3.2,
         "color_start": 2.4, "color_end": 5.2,
         "parallax": 0.6, "direction": (0.65, 0.35),
         "ether": {"hue": (0.55, 0.62), "saturation": 0.5,
                   "value": 0.6, "period": 2.5, "amplitude": 0.25}},
        {"name": "L3_foreground", "fit": "bottom", "width": 1.08,
         "bottom": 0.0, "alpha": (0.55, 0.85),
         "ink_start": 3.2, "ink_end": 5.0,
         "color_start": 4.4, "color_end": 6.2,
         "parallax": 1.4, "extra_scale": 0.03,
         "sway_degrees": 0.4, "sway_period": 5.0,
         "direction": (0.55, 0.45)},
    ],
}


if __name__ == "__main__":
    # No bytecode or other auxiliary artifacts outside the requested outputs.
    sys.dont_write_bytecode = True
    here = Path(__file__).resolve().parent
    sys.path.insert(0, str(here))
    from intro_builder import build_scene, render, parse_args

    args = parse_args()
    config = dict(CONFIG)
    config["image_dir"] = here.parent / "illustrations" / "scene01"
    config["paper_image"] = config["image_dir"] / "L0_paper.png"
    config["output_dir"] = here.parent / "renders" / "prototype_scene01"
    scene = build_scene(config)
    render(scene, config, preview=args.preview, frames=args.frames)
