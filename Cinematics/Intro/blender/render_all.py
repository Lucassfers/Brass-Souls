"""Render the intro sequentially with Blender; no encoder is invoked.

Examples:
    python Cinematics/Intro/blender/render_all.py --only scene03 --preview
    python Cinematics/Intro/blender/render_all.py --only scene03 --frames 262-262
    python Cinematics/Intro/blender/render_all.py --checks

Preview uses 50% resolution and a separate renders/preview/<scene>/frames
directory, so it cannot overwrite full-resolution production frames.
--checks renders only named 1920x1080 snapshots in renders/checks.
"""
import argparse
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SCENES = tuple(f"scene{i:02d}" for i in range(1, 7)) + ("title",)
CHECKS = {
    "scene01": (53, 196, 232),
    "scene02": (46, 151, 232),
    "scene03": (49, 211, 262),
    "scene04": (37, 151, 232),
    "scene05": (46, 211, 262),
    "scene06": (40, 172, 202),
    "title": (25, 121),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender", default=r"D:\Steam\steamapps\common\Blender\blender.exe")
    parser.add_argument("--only", choices=SCENES)
    parser.add_argument("--preview", action="store_true")
    parser.add_argument("--frames", help="Inclusive range N-N (also forwarded to Blender)")
    parser.add_argument("--checks", action="store_true", help="Only full-resolution check frames")
    args = parser.parse_args()
    if args.checks and (args.preview or args.frames):
        parser.error("--checks cannot be combined with --preview or --frames")
    for name in (args.only,) if args.only else SCENES:
        # Pass code as a process argument, never through a shell. No .blend,
        # bytecode or temporary driver is written.
        code = f"""
import sys, runpy
from pathlib import Path
sys.dont_write_bytecode = True
here = Path({str(HERE)!r})
sys.path.insert(0, str(here))
from intro_builder import build_scene, render, parse_args
module = runpy.run_path(str(here / {name + '.py'!r}))
config = module['title_config']() if {name!r} == 'title' else dict(module['CONFIG'])
config.update(image_dir=here.parent/'illustrations'/{name!r},
              paper_image=here.parent/'illustrations/scene01/L0_paper.png')
output = here.parent/'renders'
config['output_dir'] = output/('preview' if {args.preview!r} else '')/{name!r}
scene = build_scene(config)
if {args.checks!r}:
    config['output_dir'] = output/'checks'
    last = scene.frame_end
    for suffix, frame in zip('abc', {CHECKS[name]!r}):
        scene.frame_start, scene.frame_end = 1, last
        sys.argv = ['checks', '--', '--frames', f'{{frame}}-{{frame}}']
        render(scene, config, frames=parse_args().frames)
        source = config['output_dir']/'frames'/f'{{frame:04d}}.png'
        source.replace(config['output_dir']/f'{name}_{{suffix}}.png')
    (config['output_dir']/'frames').rmdir()
else:
    render(scene, config, preview={args.preview!r}, frames=parse_args().frames)
"""
        command = [args.blender, "-b", "--python-exit-code", "1", "--python-expr", code, "--"]
        if args.frames:
            command += ["--frames", args.frames]
        print(f"Rendering {name}", flush=True)
        subprocess.run(command, check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
