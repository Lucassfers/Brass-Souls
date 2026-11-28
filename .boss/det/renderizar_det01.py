"""Daylight EEVEE comparisons using identical cameras and current pre-edit ivy."""
import bpy, math, json, sys
import numpy as np
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/_det_build'
DEST = ROOT / '.boss/renders'
DEST.mkdir(parents=True, exist_ok=True)
W, H = 900, 850
SHOTS = {
    'frente-casa-grande': ('SM_Casa_Grande', (0, -3.5, 3.45), (0.10, -1, 0.16), 7.5),
    'janela-floreira': ('SM_Casa_Grande', (2, -3.5, 4.0), (0.24, -1, 0.12), 2.85),
    'cantoneira-condutor': ('SM_Casa_Grande', (3.25, 3.25, 2.6), (1, 1.5, 0.4), 6.0),
    'porta-moinho': ('SM_Moinho_Vento', (0.8, -2.5, 1.85), (0.12, -1, 0.15), 3.9),
    'casa-destruida': ('SM_Casa_Grande_Destruida', (-1.6, -0.5, 3.9), (0.8, -1.6, 0.8), 13.5),
    'porta-roda-condutor': ('SM_Casa_Roda_Dagua', (3.1, 1.3, 1.85), (1, 0.48, 0.20), 5.1),
}
GLYPHS = dict(zip('ANTEDPOIS', ['010101111101101','101111111111101','111010010010010','111100110100111','110101101101110','110101110100100','111101101101111','111010010010111','011100010001110']))

def label(a, text, x, y):
    for ch in text:
        glyph = GLYPHS[ch]
        for row in range(5):
            for col in range(3):
                if glyph[row * 3 + col] == '1':
                    a[y + row * 4:y + (row + 1) * 4, x + col * 4:x + (col + 1) * 4] = (0.9, 0.94, 1, 1)
        x += 20

panels, cameras = {}, {}
for version in (('antes',) if '--antes' in sys.argv else ('antes', 'depois')):
    bpy.ops.wm.open_mainfile(filepath=str(BUILD / version / 'Fonte~/Vilarejo_Steampunk.blend'))
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 48
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.render.resolution_x, scene.render.resolution_y = W, H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    # Broad daylight fill exposes copper/iron silhouettes on the rear corner.
    bpy.ops.object.light_add(type='AREA', location=(0, 0, 0))
    fill = bpy.context.object
    fill.data.energy = 500
    fill.data.shape = 'DISK'
    fill.data.size = 6
    for shot, (name, local_target, direction, ortho) in SHOTS.items():
        root = bpy.data.objects[name]
        visible = {root, *root.children_recursive}
        for obj in scene.objects:
            if obj.type == 'MESH':
                obj.hide_render = obj not in visible and obj.name != 'Preview_Chao'
        target = root.location + Vector(local_target)
        cam = scene.camera
        cam.data.type = 'ORTHO'
        cam.data.ortho_scale = ortho
        cam.location = target + Vector(direction).normalized() * 24
        cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
        fill.location = target + Vector(direction).normalized() * 8 + Vector((0, 0, 4))
        fill.rotation_euler = (target - fill.location).to_track_quat('-Z', 'Y').to_euler()
        path = BUILD / ('det01-' + shot + '-' + version + '.png')
        scene.render.filepath = str(path)
        if version != 'antes' or not path.exists():
            bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(str(path), check_existing=False)
        pixels = np.empty(W * H * 4, np.float32)
        im.pixels.foreach_get(pixels)
        panels[version, shot] = pixels.reshape(H, W, 4)[::-1].copy()
        bpy.data.images.remove(im)
        cameras[shot] = dict(model=name, target=list(target), direction=direction, ortho=ortho)
        print('PANEL', version, shot, flush=True)

if '--antes' in sys.argv:
    sys.exit(0)

for shot in SHOTS:
    a = np.empty((H + 60, W * 2 + 30, 4), np.float32)
    a[:] = (0.045, 0.065, 0.09, 1)
    for col, version in enumerate(('antes', 'depois')):
        x = 10 + col * (W + 10)
        label(a, version.upper(), x + 12, 15)
        a[50:50 + H, x:x + W] = panels[version, shot]
    im = bpy.data.images.new('det01-comparison', width=a.shape[1], height=a.shape[0], alpha=True)
    im.colorspace_settings.name = 'sRGB'
    im.pixels.foreach_set(np.ascontiguousarray(a[::-1]).ravel())
    im.file_format = 'PNG'
    im.filepath_raw = str(DEST / ('det01-' + shot + '.png'))
    im.save()
    bpy.data.images.remove(im)
    print('SHEET', shot, flush=True)
(ROOT / '.boss/det/cameras-det01.json').write_text(json.dumps(cameras, indent=2), encoding='utf-8')
