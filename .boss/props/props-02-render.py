import bpy, math, sys
from pathlib import Path
from mathutils import Vector

root = Path(__file__).resolve().parents[2]
version = sys.argv[sys.argv.index('--') + 1]
folder = root / 'Assets/Art/Models/Vilarejo'
if version == 'depois':
    folder /= 'Fonte~/_det_build'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(folder / 'SM_Casa_Grande_Destruida.fbx'))
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.eevee.taa_render_samples = 32
scene.render.resolution_x, scene.render.resolution_y = 1000, 700
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = 'Standard'
scene.world = bpy.data.worlds.new('Preview')
scene.world.color = (.45, .45, .45)
bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, -.035))
ground = bpy.data.materials.new('Chao preview'); ground.diffuse_color = (.23, .36, .15, 1)
bpy.context.object.data.materials.append(ground)
bpy.ops.object.light_add(type='SUN', location=(0, 0, 10))
bpy.context.object.data.energy = 2.5
bpy.context.object.rotation_euler = (math.radians(30), math.radians(-20), math.radians(-30))
target = Vector((.25, -4.35, .30))
bpy.ops.object.camera_add()
cam = bpy.context.object; scene.camera = cam
cam.location = target + Vector((.3, -1, .25)).normalized() * 4
cam.rotation_euler = (target - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = 30
scene.render.filepath = str(root / '.boss/props' / ('porta-' + version + '.png'))
bpy.ops.render.render(write_still=True)
