"""Six-second title. blender -b --python title.py -- [--preview] [--frames A-B].
All source art is read-only; PNG output only. Coordinates use bottom-left origin.
"""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOGO = ROOT / "Assets/Art/UI/BrassSouls/Logo"


def title_config():
    layout = json.loads((LOGO / "logo-layout.json").read_text())
    logo_width = 0.58
    # JSON Y is top-down; builder positions are bottom-up frame fractions.
    center = (0.5 + (layout["centerX"]-layout["width"]/2)/layout["width"]*logo_width,
              0.5 + (layout["height"]/2-layout["centerY"])/layout["width"]*logo_width*1920/1080)
    reveal = dict(ink_start=None, color_start=1.0, color_end=2.6,
                  direction="radial", center=(0.5, 0.5))
    layers = [dict(name="blue_wash", pos=(0.51, 0.5), width=0.78,
                   aspect=(0.78*1920)/(0.68*1080),
                   watercolor=("1E3A5F", "2B5C8A"),
                   wash_lobes=3.2, wash_distortion=0.75, ink_start=None,
                   color_start=0.0, color_end=1.6, direction="radial")]
    ether = dict(hue=(0.50, 0.67), saturation=0.4, value=0.4, period=2.5, amplitude=0.12)
    def part(name, width, pos, **extra):
        return dict(reveal, name=name, image=LOGO/(name+".png"), pos=pos, width=width, **extra)
    layers.append(part("logo-back", logo_width, (0.5, 0.5)))
    layers.append(part("logo-gear", logo_width*layout["gearSize"]/layout["width"], center,
                       rotate=-8, clock_band=(center[1], layout["band"]/layout["width"]*logo_width*1920/1080, layout["lowerShade"])))
    layers.append(part("logo-hand-hour", logo_width*layout["hourSize"]/layout["width"], center,
                       rotation=-(11+5/60)*30, rotate=-0.008333333))
    layers.append(part("logo-hand-minute", logo_width*layout["minuteSize"]/layout["width"], center,
                       rotation=-(5+20/60)*6, rotate=-0.1))
    layers.append(part("logo-hand-second", logo_width*layout["secondSize"]/layout["width"], center,
                       rotation=-120, rotate=-6, rotate_step=1.0))
    layers.append(part("logo-front", logo_width, (0.5, 0.5), ether=ether))
    return dict(name="title", resolution=(1920, 1080), fps=30, duration=6.0,
                frame_width=16.0, push_in=0.0, pan=0.0, paper_grain=0.25,
                paper_image=HERE.parent/"illustrations/scene01/L0_paper.png",
                image_dir=LOGO, output_dir=HERE.parent/"renders/title",
                fade_black_start=4.6, fade_black_end=6.0, checks=(60, 120), layers=layers)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(HERE))
    from intro_builder import build_scene, parse_args, render
    args = parse_args()
    config = title_config()
    render(build_scene(config), config, preview=args.preview, frames=args.frames)
