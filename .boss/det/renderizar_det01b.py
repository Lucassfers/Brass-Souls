"""Render one model/shot per Blender process; combine without loading any models."""
import bpy
import math
import json
import sys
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
        for row in range(5):
            for col in range(3):
                if GLYPHS[ch][row * 3 + col] == '1':
                    a[y + row * 4:y + (row + 1) * 4, x + col * 4:x + (col + 1) * 4] = (0.9, 0.94, 1, 1)
        x += 20

args = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
if args[0] == 'combine':
    for shot in SHOTS:
        a = np.empty((H + 60, W * 2 + 30, 4), np.float32)
        a[:] = (0.045, 0.065, 0.09, 1)
        for col, version in enumerate(('antes', 'depois')):
            x = 10 + col * (W + 10)
            label(a, version.upper(), x + 12, 15)
            im = bpy.data.images.load(str(BUILD / ('det01-' + shot + '-' + version + '.png')), check_existing=False)
            pixels = np.empty(W * H * 4, np.float32)
            im.pixels.foreach_get(pixels)
            a[50:50 + H, x:x + W] = pixels.reshape(H, W, 4)[::-1]
            bpy.data.images.remove(im)
        im = bpy.data.images.new('det01-comparison', width=a.shape[1], height=a.shape[0], alpha=True)
        im.colorspace_settings.name = 'sRGB'
        im.pixels.foreach_set(np.ascontiguousarray(a[::-1]).ravel())
        im.file_format = 'PNG'
        im.filepath_raw = str(DEST / ('det01-' + shot + '.png'))
        im.save()
        bpy.data.images.remove(im)
        print('SHEET', shot, flush=True)
    (ROOT / '.boss/det/cameras-det01.json').write_text(json.dumps(SHOTS, indent=2), encoding='utf-8')
else:
    version, shot = args
    name, local_target, direction, ortho = SHOTS[shot]
    # Append only the requested model and its meshes, never the village scene.
    names = {name + suffix for suffix in ('', '_Vegetacao', '_Hera', '_Agua', '_Giratorio')}
    with bpy.data.libraries.load(str(BUILD / version / 'Fonte~/Vilarejo_Steampunk.blend')) as (source, target):
        target.objects = [n for n in source.objects if n in names]
    for obj in target.objects:
        bpy.context.collection.objects.link(obj)
    root = bpy.data.objects[name]
    root.location = (0, 0, 0)
    bpy.context.view_layer.update()
    # Preview the existing Unity ivy alpha atlas; never save or alter that asset.
    ivy_material = bpy.data.materials.get('M_Vil_HeraFolhas')
    if ivy_material:
        bsdf = next(n for n in ivy_material.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        texture = ivy_material.node_tree.nodes.new('ShaderNodeTexImage')
        texture.image = bpy.data.images.load(str(ROOT / 'Assets/Art/Models/Vilarejo/Materiais/Hera_Folha.png'))
        ivy_material.node_tree.links.new(texture.outputs['Alpha'], bsdf.inputs['Alpha'])
        ivy_material.surface_render_method = 'DITHERED'
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 32
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = -1.3
    scene.render.resolution_x, scene.render.resolution_y = W, H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    bpy.ops.mesh.primitive_plane_add(size=220, location=(0, 0, -0.01))
    material = bpy.data.materials.new('Preview_Grass')
    material.diffuse_color = (0.32, 0.5, 0.2, 1)
    bpy.context.object.data.materials.append(material)
    bpy.ops.object.light_add(type='SUN', location=(0, 0, 30))
    bpy.context.object.data.energy = 3.5
    bpy.context.object.rotation_euler = (math.radians(50), 0, math.radians(-35))
    world = bpy.data.worlds.new('Preview_World')
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs[0].default_value = (0.55, 0.7, 0.9, 1)
    bg.inputs[1].default_value = 0.8
    target = Vector(local_target)
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    scene.camera = cam
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = ortho
    cam.location = target + Vector(direction).normalized() * 24
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
    bpy.ops.object.light_add(type='AREA')
    fill = bpy.context.object
    fill.data.energy = 500
    fill.data.shape = 'DISK'
    fill.data.size = 6
    fill.location = target + Vector(direction).normalized() * 8 + Vector((0, 0, 4))
    fill.rotation_euler = (target - fill.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = str(BUILD / ('det01-' + shot + '-' + version + '.png'))
    bpy.ops.render.render(write_still=True)
    print('PANEL', version, shot, flush=True)
