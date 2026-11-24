"""Quick regression: blender -b --python test_builder.py -- --preview.
Builds real Blender nodes and checks evaluated animation, then renders only
six small frames. Does not require an encoder or any additional dependencies.
"""
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def run():
    import bpy
    import numpy as np
    from intro_builder import build_scene
    from scene01 import CONFIG
    from title import title_config
    output = HERE.parent / "renders/test_builder"
    output.mkdir(parents=True, exist_ok=True)
    config = dict(CONFIG, resolution=(480, 270), duration=2.0,
                  image_dir=HERE.parent/"illustrations/scene01",
                  paper_image=HERE.parent/"illustrations/scene01/L0_paper.png",
                  output_dir=output, pan=0.07, pan_y=0.09, push_in=0.12,
                  out_start=1.3, out_end=2.0,
                  layers=[dict(name="L2_city", pos=(0.4, 0.45), width=0.6,
                               ink_start=0.05, ink_end=0.3, color_start=0.3, color_end=0.8,
                               direction="radial", center=(0.25, 0.7),
                               rotate=8, move=(0.1, -0.04), bob=(0.02, 1.0),
                               glow_pulse=(1.0, 0.2))])
    scene = build_scene(config)
    obj = bpy.data.objects["L2_city"]
    width, height = 16, 9
    scene.frame_set(1)
    initial = tuple(obj.location)
    assert abs(obj.dimensions.x-9.6) < 1e-5
    assert abs(obj.dimensions.x/obj.dimensions.y - 1752/897) < 1e-5
    assert abs(initial[0]-(0.4-0.5)*width) < 1e-5
    assert abs(initial[1]-(0.45-0.5)*height) < 1e-5
    scene.frame_set(16)
    t, linear = 0.5, 15/59
    assert abs(obj.location.x - (initial[0]+width*0.1*linear)) < 1e-5
    assert abs(obj.location.y - (initial[1]-width*0.04*linear+height*0.02*math.sin(2*math.pi*t))) < 1e-5
    assert abs(math.degrees(obj.rotation_euler.z)-4) < 1e-5
    scene.frame_set(8)
    t, linear = 7/30, 7/59
    assert abs(obj.location.y-(initial[1]-width*0.04*linear+height*0.02*math.sin(2*math.pi*t))) < 1e-5
    emission = next(n for n in obj.data.materials[0].node_tree.nodes if n.type == "EMISSION")
    assert abs(emission.inputs[1].default_value-(1+0.2*math.sin(2*math.pi*t))) < 1e-5
    scene.frame_set(60)
    assert abs(scene.camera.location.y + height*0.09) < 1e-5
    paper = bpy.data.objects["L0_paper"]
    assert paper.parent == scene.camera
    assert abs(paper.scale.x-scene.camera.data.ortho_scale/width) < 1e-5
    hsv = next(n for n in obj.data.materials[0].node_tree.nodes if n.type == "HUE_SAT")
    assert hsv.inputs["Value"].default_value == 1.0
    print("PASS rotate, move (linear), bob, pos/width, real PNG aspect, glow_pulse, radial nodes, pan_y", flush=True)
    def snapshot(scene, frame, filename):
        scene.frame_set(frame)
        path = output / filename
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        image = bpy.data.images.load(str(path), check_existing=False)
        pixels = np.empty(image.size[0]*image.size[1]*4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        result = pixels.copy()
        bpy.data.images.remove(image)
        return result
    first = snapshot(scene, 1, "paper_start.png")
    snapshot(scene, 25, "animated_radial.png")
    last = snapshot(scene, 60, "paper_end.png")
    assert np.array_equal(first, last), f"Moving camera changed paper: max delta {np.max(abs(first-last))}"
    print("PASS pure paper identical at start/end despite push_in, pan, pan_y", flush=True)
    title = title_config()
    title.update(resolution=(480, 270), output_dir=output)
    scene = build_scene(title)
    paper_title = snapshot(scene, 1, "title_start.png")
    assert np.array_equal(first, paper_title), "Cross-scene paper mismatch"
    second = bpy.data.objects["logo-hand-second"]
    scene.frame_set(30)
    before = second.rotation_euler.z
    scene.frame_set(31)
    assert abs(math.degrees(second.rotation_euler.z-before)+6) < 1e-4
    scene.frame_set(32)
    assert abs(math.degrees(second.rotation_euler.z-before)+6) < 1e-4
    snapshot(scene, 120, "title_logo.png")
    black = snapshot(scene, 180, "title_black.png").reshape(-1, 4)
    assert np.max(black[:, :3]) == 0, "Title must end at pure black"
    print("PASS cross-scene paper identity, 6-degree second ticks, pure black finale", flush=True)
    print("ALL TESTS PASSED; 6 PNGs in renders/test_builder", flush=True)


if __name__ == "__main__":
    run()
