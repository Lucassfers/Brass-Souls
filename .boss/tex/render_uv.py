"""Textura diagnóstica procedural e vistas EEVEE dos FBX novos (sem Unity)."""
from pathlib import Path
import math
import sys
import bpy
import numpy as np
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'Assets/Art/Models/Vilarejo'
BUILD = ASSETS / 'Fonte~/_tex_build/depois'
MATERIALS = set('Reboco RebocoSujo Madeira MadeiraClara MadeiraQueimada Porta PortaEscura Tronco Pedra PedraEscura Telhado Rejunte Terra Musgo Lona Folha Folha2 Latao Cobre Ferro'.split())
TEX = ROOT / '.boss/tex/uv_teste.png'


def test_texture():
    n = 512
    y, x = np.mgrid[:n, :n]
    u, v = x / n, y / n
    colors = np.array([[.45, .77, 1, 1], [1, .62, .7, 1], [.63, 1, .57, 1], [1, .84, .4, 1]])
    pixels = colors[(u >= .5).astype(int) + 2 * (v >= .5).astype(int)]
    grid = (x % 128 < 3) | (y % 128 < 3)
    pixels[grid] = [.08, .12, .24, 1]
    # Setas menores mantêm +V legível em vigas mais estreitas que um tile.
    su, sv = (u % .25) * 4, (v % .25) * 4
    small = ((abs(su-.5) < .025) & (sv > .2) & (sv < .65)) | ((sv >= .58) & (sv < .8) & (abs(su-.5) < (.8-sv)*.65))
    pixels[small] = [.12, .18, .32, 1]
    arrow = ((abs(u-.5) < .035) & (v > .14) & (v < .66)) | ((v >= .59) & (v < .88) & (abs(u-.5) < (.88-v)*.7))
    pixels[arrow] = [.035, .06, .18, 1]
    im = bpy.data.images.new('UV_teste', width=n, height=n, alpha=True)
    im.pixels.foreach_set(pixels.astype(np.float32).ravel())
    im.filepath_raw = str(TEX)
    im.file_format = 'PNG'
    im.save()


def material_setup():
    tex = bpy.data.images.load(str(TEX), check_existing=True)
    for mat in bpy.data.materials:
        if not mat.use_nodes:
            continue
        nodes, links = mat.node_tree.nodes, mat.node_tree.links
        bsdf = next((n for n in nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not bsdf:
            continue
        key = mat.name.removeprefix('M_Vil_')
        if key in MATERIALS:
            image = nodes.new('ShaderNodeTexImage')
            image.image = tex
            image.interpolation = 'Closest'
            image.extension = 'REPEAT'
            links.new(image.outputs['Color'], bsdf.inputs['Base Color'])
            bsdf.inputs['Metallic'].default_value = 0
            bsdf.inputs['Roughness'].default_value = .8
            bsdf.inputs['Emission Strength'].default_value = 0
        # Atlas existentes não fazem parte da tarefa; restaura-os só na cena de teste.
        atlas = {'HeraFolhas':'Hera_Folha.png', 'Flores':'Flor_Atlas.png', 'FolhasVaso':'Folha_Vaso.png'}
        if key in atlas:
            image = nodes.new('ShaderNodeTexImage')
            image.image = bpy.data.images.load(str(ASSETS / 'Materiais' / atlas[key]), check_existing=True)
            image.interpolation = 'Closest'
            links.new(image.outputs['Color'], bsdf.inputs['Base Color'])
            links.new(image.outputs['Alpha'], bsdf.inputs['Alpha'])
            mat.surface_render_method = 'DITHERED'


def render(name, rel, direction):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=str(BUILD / rel))
    material_setup()
    meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    points = [o.matrix_world @ Vector(p) for o in meshes for p in o.bound_box]
    low = Vector([min(p[a] for p in points) for a in range(3)])
    high = Vector([max(p[a] for p in points) for a in range(3)])
    center = (low + high) / 2
    span = max(high-low)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES' if '--cycles' in sys.argv else 'BLENDER_EEVEE'
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Standard'
    scene.world = bpy.data.worlds.new('DiagnosticWorld')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value = (.38, .43, .52, 1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value = .65
    bpy.ops.object.light_add(type='SUN', location=(0, 0, 20))
    sun = bpy.context.object
    sun.data.energy = 2
    sun.data.angle = .3
    sun.rotation_euler = (math.radians(25), math.radians(-25), math.radians(-30))
    bpy.ops.object.camera_add(location=center + Vector(direction).normalized() * span * 2)
    cam = bpy.context.object
    cam.rotation_euler = (center-cam.location).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = span * 1.45
    scene.camera = cam
    scene.render.filepath = str(ROOT / '.boss/renders' / ('tex02-' + name + '.png'))
    bpy.ops.render.render(write_still=True)
    print('RENDER', scene.render.filepath, flush=True)


test_texture()
views = [
    ('casa-grande', 'SM_Casa_Grande.fbx', (1.1, -1.6, 1.05)),
    ('casa-pequena-destruida', 'SM_Casa_Pequena_Destruida.fbx', (1.1, -1.6, 1)),
    ('casa-roda-dagua', 'SM_Casa_Roda_Dagua.fbx', (1.8, -2, 1.3)),
    ('moinho-vento', 'SM_Moinho_Vento.fbx', (1, -1.8, .9)),
    ('estrada-reta-cobre', 'Estrada/SM_Estrada_Reta_Cobre.fbx', (1, -1.4, 2.5)),
    ('poco', 'SM_Poco.fbx', (1.2, -1.8, 1.5)),
]
for name, rel, direction in views:
    render(name, rel, direction)
