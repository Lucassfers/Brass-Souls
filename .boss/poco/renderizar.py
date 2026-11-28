"""Auditoria do FBX e três câmeras EEVEE idênticas antes/depois, sem Unity."""
import bpy, sys, json, math, hashlib
from collections import Counter
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / '.boss/poco'
version = sys.argv[sys.argv.index('--') + 1]
path = D / 'antes-SM_Poco.fbx' if version == 'antes' else ROOT / 'Assets/Art/Models/Vilarejo/Fonte~/_poco_build/SM_Poco.fbx'
if version == 'depois' and not path.exists():
    path = ROOT / 'Assets/Art/Models/Vilarejo/SM_Poco.fbx'
if len(sys.argv) > sys.argv.index('--') + 2 and not sys.argv[sys.argv.index('--') + 2].startswith('--'):
    path = Path(sys.argv[sys.argv.index('--') + 2])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(path), use_anim=False)
objects = []
unchanged = Counter()
protected_materials = {'M_Vil_Pedra', 'M_Vil_PedraEscura', 'M_Vil_Telhado', 'M_Vil_Musgo', 'M_Vil_Agua'}
for o in sorted(bpy.context.scene.objects, key=lambda o: o.name):
    entry = dict(name=o.name, type=o.type, parent=o.parent.name if o.parent else None)
    if o.type == 'MESH':
        o.data.calc_loop_triangles()
        entry.update(mesh=o.data.name, tris=len(o.data.loop_triangles),
                     materials=[m.name if m else None for m in o.data.materials])
        for tri in o.data.loop_triangles:
            material = o.data.materials[tri.material_index].name
            points = sorted(tuple(round(c, 5) for c in (o.matrix_world @ o.data.vertices[v].co)) for v in tri.vertices)
            structural_wood = material == 'M_Vil_Madeira' and (max(p[2] for p in points) > 1.1 or max(abs(p[0]) for p in points) > .7)
            crank = material == 'M_Vil_Ferro' and min(p[0] for p in points) > 1.0
            if material in protected_materials or structural_wood or crank:
                unchanged[(material, tuple(points))] += 1
    objects.append(entry)
audit = dict(objects=objects, materials=sorted(m.name for m in bpy.data.materials),
             tris=sum(o.get('tris', 0) for o in objects),
             protected_geometry=hashlib.sha256(repr(sorted(unchanged.items())).encode()).hexdigest())
(D / (version + '-audit.json')).write_text(json.dumps(audit, indent=2), encoding='utf8')
print('AUDIT', version, json.dumps(audit), flush=True)
if '--audit-only' in sys.argv:
    sys.exit(0)

sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.eevee.taa_render_samples = 64
sc.render.resolution_x, sc.render.resolution_y = 1200, 1100
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
sc.view_settings.exposure = -.85
world = bpy.data.worlds.new('Ceu'); sc.world = world; world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = (.55, .70, .9, 1); bg.inputs[1].default_value = .7
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.02))
ground = bpy.data.materials.new('Chao_preview'); ground.diffuse_color = (.25, .33, .24, 1)
bpy.context.object.data.materials.append(ground)
bpy.ops.object.light_add(type='SUN', location=(-6, -8, 12))
bpy.context.object.data.energy = 2.5
bpy.context.object.rotation_euler = (math.radians(28), math.radians(-25), math.radians(-30))
for position, energy, size in (((-3, -4, 4), 400, 4), ((2, 1, 2.5), 170, 3)):
    bpy.ops.object.light_add(type='AREA', location=position)
    light = bpy.context.object; light.data.energy = energy; light.data.shape = 'DISK'; light.data.size = size
    light.rotation_euler = (Vector((0, 0, 1.8)) - light.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.object.camera_add()
camera = bpy.context.object; sc.camera = camera
# Vista geral: distância euclidiana exata de 4 m ao alvo, lente ampla para o telhado inteiro.
target = Vector((0, 0, 1.95))
whole = target + Vector((2.3, -3.2, 1.0)).normalized() * 4
shots = {
    'a-inteiro-4m': (target, whole, 20),
    'b-balde-cima': ((.20, -.15, 1.32), (.95, -1.22, 2.35), 54),
    'c-sarilho': ((.04, -.06, 2.04), (.95, -1.85, 2.62), 55),
}
for shot, (target, position, lens) in shots.items():
    camera.location = position; camera.data.lens = lens; camera.data.clip_start = .01
    camera.rotation_euler = (Vector(target) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = str(D / (shot + '-' + version + '.png'))
    bpy.ops.render.render(write_still=True)
    print('RENDER', version, shot, flush=True)
