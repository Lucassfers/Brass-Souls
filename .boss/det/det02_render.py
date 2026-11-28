"""EEVEE: mesmos enquadramentos antes/depois, alpha clip e atlas reais nos cartões."""
import bpy, math, sys
import numpy as np
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/_det_build'
DEST = ROOT / '.boss/renders'
W, H = 900, 760
SHOTS = {
    'janela': ('SM_Casa_Grande', (2, -3.68, 3.62), (0.25, -1, 0.40), 1.95),
    'roda': ('SM_Casa_Roda_Dagua', (0, -3.35, 1.65), (0.25, -1, 0.40), 5.25),
    'solta': ('SM_Floreira', (0, 0, 0.35), (0.8, -1, 0.65), 1.75),
    'destruida': ('SM_Casa_Grande_Destruida', (1.8, -3.6, 3.55), (0.35, -1, 0.55), 3.8),
    'porta': ('SM_Casa_Grande', (0, -3.65, 3.1), (0.17, -1, 0.23), 3.7),
    'calha': ('SM_Casa_Grande', (-3.4, 2.9, 3.1), (-0.65, 1, 0.60), 5.4),
}

args = sys.argv[sys.argv.index('--') + 1:]
if args[0] == 'combine':
    glyphs = dict(zip('ANTEDPOIS', ['010101111101101','101111111111101','111010010010010','111100110100111','110101101101110','110101110100100','111101101101111','111010010010111','011100010001110']))
    for shot in SHOTS:
        sheet = np.empty((H + 60, W * 2 + 30, 4), np.float32)
        sheet[:] = (0.045, 0.065, 0.09, 1)
        for col, version in enumerate(('antes', 'depois')):
            x = 10 + col * (W + 10)
            for k, ch in enumerate(version.upper()):
                for row in range(5):
                    for cc in range(3):
                        if glyphs[ch][row * 3 + cc] == '1':
                            sheet[15 + row * 4:19 + row * 4, x + 12 + k * 20 + cc * 4:x + 16 + k * 20 + cc * 4] = (0.9, 0.94, 1, 1)
            im = bpy.data.images.load(str(BUILD / ('det02-' + shot + '-' + version + '.png')), check_existing=False)
            pixels = np.empty(W * H * 4, np.float32); im.pixels.foreach_get(pixels)
            sheet[50:50 + H, x:x + W] = pixels.reshape(H, W, 4)[::-1]
            bpy.data.images.remove(im)
        im = bpy.data.images.new('comparison', width=sheet.shape[1], height=sheet.shape[0], alpha=True)
        im.colorspace_settings.name = 'sRGB'
        im.pixels.foreach_set(np.ascontiguousarray(sheet[::-1]).ravel())
        im.file_format = 'PNG'; im.filepath_raw = str(DEST / ('det02-' + shot + '.png')); im.save()
        bpy.data.images.remove(im)
        print('SHEET', shot)
    raise SystemExit

version, shot = args
name, local_target, direction, ortho = SHOTS[shot]
bpy.ops.wm.read_factory_settings(use_empty=True)
names = {name + suffix for suffix in ('', '_Vegetacao', '_Hera', '_Flores', '_Agua', '_Giratorio')}
with bpy.data.libraries.load(str(BUILD / version / 'Fonte~/Vilarejo_Steampunk.blend')) as (source, target):
    target.objects = [n for n in source.objects if n in names]
for obj in target.objects:
    bpy.context.collection.objects.link(obj)
bpy.data.objects[name].location = (0, 0, 0)
bpy.context.view_layer.update()

for material_name, atlas, tint in (
    ('M_Vil_HeraFolhas', 'Hera_Folha.png', (0.30, 0.58, 0.24, 1)),
    ('M_Vil_Flores', 'Flor_Atlas.png', (1, 1, 1, 1)),
):
    material = bpy.data.materials.get(material_name)
    if material is None:
        continue
    nodes, links = material.node_tree.nodes, material.node_tree.links
    bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
    texture = nodes.new('ShaderNodeTexImage')
    texture.image = bpy.data.images.load(str(ROOT / 'Assets/Art/Models/Vilarejo/Materiais' / atlas))
    texture.interpolation = 'Linear'
    multiply = nodes.new('ShaderNodeMixRGB')
    multiply.blend_type = 'MULTIPLY'; multiply.inputs[0].default_value = 1
    multiply.inputs[2].default_value = tint
    links.new(texture.outputs['Color'], multiply.inputs[1])
    ao = nodes.new('ShaderNodeAttribute'); ao.attribute_name = 'LumpOcclusion'
    shade = nodes.new('ShaderNodeMixRGB'); shade.blend_type = 'MULTIPLY'; shade.inputs[0].default_value = 1
    links.new(multiply.outputs[0], shade.inputs[1]); links.new(ao.outputs['Color'], shade.inputs[2])
    links.new(shade.outputs[0], bsdf.inputs['Base Color'])
    clip = nodes.new('ShaderNodeMath'); clip.operation = 'GREATER_THAN'; clip.inputs[1].default_value = 0.5
    links.new(texture.outputs['Alpha'], clip.inputs[0]); links.new(clip.outputs[0], bsdf.inputs['Alpha'])
    material.surface_render_method = 'DITHERED'
    material.use_backface_culling = False

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 48
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.view_settings.exposure = -1.1
scene.render.resolution_x, scene.render.resolution_y = W, H
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
bpy.ops.mesh.primitive_plane_add(size=220, location=(0, 0, -0.01))
material = bpy.data.materials.new('Preview_Grass'); material.diffuse_color = (0.32, 0.5, 0.2, 1)
bpy.context.object.data.materials.append(material)
bpy.ops.object.light_add(type='SUN', location=(0, 0, 30))
bpy.context.object.data.energy = 3.5
bpy.context.object.rotation_euler = (math.radians(50), 0, math.radians(-35))
world = bpy.data.worlds.new('Preview_World'); scene.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (0.55, 0.7, 0.9, 1); bg.inputs[1].default_value = 0.8
target = Vector(local_target)
bpy.ops.object.camera_add()
cam = bpy.context.object; scene.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho
cam.location = target + Vector(direction).normalized() * 24
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.object.light_add(type='AREA')
fill = bpy.context.object; fill.data.energy = 400; fill.data.shape = 'DISK'; fill.data.size = 6
fill.location = target + Vector(direction).normalized() * 8 + Vector((0, 0, 4))
fill.rotation_euler = (target - fill.location).to_track_quat('-Z', 'Y').to_euler()
scene.render.filepath = str(BUILD / ('det02-' + shot + '-' + version + '.png'))
bpy.ops.render.render(write_still=True)
print('PANEL', version, shot, flush=True)
