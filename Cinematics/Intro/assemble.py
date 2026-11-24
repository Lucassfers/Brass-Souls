"""Assemble full-resolution PNGs, then burn Cinzel narration with FFmpeg.

Run: python Cinematics/Intro/assemble.py
Requires ffmpeg on PATH with libx264 and the subtitles/libass filter.
Never renders images or adds audio. All filter paths are relative to Intro
to avoid Windows drive-letter escaping inside the subtitles filter.
"""
import argparse
from pathlib import Path
import shutil
import struct
import subprocess

ROOT = Path(__file__).resolve().parent
TIMELINE = (("scene01", 9), ("scene02", 9), ("scene03", 10),
            ("scene04", 9), ("scene05", 10), ("scene06", 8), ("title", 6))
FPS = 30


def validate():
    for name, seconds in TIMELINE:
        folder = ROOT/"renders"/name/"frames"
        expected = seconds*FPS
        found = set(folder.glob("*.png"))
        wanted = {folder/f"{frame:04d}.png" for frame in range(1, expected+1)}
        if found != wanted:
            raise RuntimeError(f"{name}: expected exactly {expected} PNGs; "
                               f"missing {len(wanted-found)}, extra {len(found-wanted)}. "
                               "Run blender/render_all.py first.")
        for path in sorted(found):
            with path.open("rb") as stream:
                header = stream.read(24)
            if (header[:8] != b"\x89PNG\r\n\x1a\n" or
                    struct.unpack(">II", header[16:24]) != (1920, 1080)):
                raise RuntimeError(f"Invalid full-resolution PNG: {path}")
    for relative in ("narration/intro.ass", "../../Assets/Art/UI/BrassSouls/Fonts/Cinzel-Regular.ttf"):
        if not (ROOT/relative).is_file():
            raise FileNotFoundError(ROOT/relative)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overwrite", action="store_true", help="Replace existing final videos")
    args = parser.parse_args()
    validate()
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg must be available on PATH")
    target = ROOT/"renders/final"
    target.mkdir(parents=True, exist_ok=True)
    textless = "renders/final/BrassSouls_Intro_textless.mp4"
    subtitled = "renders/final/BrassSouls_Intro.mp4"
    if not args.overwrite and any((ROOT/p).exists() for p in (textless, subtitled)):
        raise FileExistsError("Final video exists; pass --overwrite to replace it")
    common = [ffmpeg, "-hide_banner", "-y" if args.overwrite else "-n"]
    command = list(common)
    for name, _ in TIMELINE:
        command += ["-framerate", str(FPS), "-start_number", "1",
                    "-i", f"renders/{name}/frames/%04d.png"]
    inputs = "".join(f"[{i}:v]" for i in range(len(TIMELINE)))
    command += ["-filter_complex", inputs + "concat=n=7:v=1:a=0[out]",
                "-map", "[out]"]
    encoding = ["-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-crf", "18", "-r", str(FPS), "-movflags", "+faststart"]
    subprocess.run(command + encoding + [textless], cwd=ROOT, check=True)
    subtitles = ("subtitles=filename='narration/intro.ass':"
                 "fontsdir='../../Assets/Art/UI/BrassSouls/Fonts'")
    subprocess.run(common + ["-i", textless, "-vf", subtitles] +
                   encoding + [subtitled], cwd=ROOT, check=True)
    print("Complete: 1830 frames / 61 seconds / 30 fps / no audio")


if __name__ == "__main__":
    main()
