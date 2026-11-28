"""Night preview, fixed camera 6 m from the facade, eye height 1.7 m."""
import bpy, pathlib, json, math
from mathutils import Vector
ROOT=pathlib.Path(__file__).resolve().parents[2]
blend=ROOT/'Assets/Art/Models/Vilarejo/Fonte~/_hera_depois/Fonte~/Vilarejo_Steampunk.blend'
bpy.ops.wm.open_mainfile(filepath=str(blend))
scene=bpy.context.scene
root=bpy.data.objects['SM_Casa_Grande']
visible={root,*root.children_recursive}
for o in scene.objects:
    if o.type=='MESH': o.hide_render=o not in visible and o.name!='Preview_Chao'
    if o.type=='LIGHT': o.hide_render=True
scene.render.engine='BLENDER_EEVEE'
scene.eevee.taa_render_samples=64
scene.view_settings.view_transform='Standard'
scene.view_settings.look='None'
scene.view_settings.exposure=0; scene.view_settings.gamma=1
bg=next(n for n in scene.world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs[0].default_value=(.06,.10,.22,1); bg.inputs[1].default_value=.12
bpy.ops.object.light_add(type='SUN')
moon=bpy.context.object; moon.name='Preview_Luar'
moon.data.color=(.40,.58,1); moon.data.energy=.24
moon.rotation_euler=(math.radians(50),0,math.radians(-35))
moon.data.angle=math.radians(8)
wall=root.location+Vector((0,-3.5,0))
bpy.ops.object.light_add(type='POINT',location=wall+Vector((1.2,-.5,2.4)))
lamp=bpy.context.object; lamp.name='Preview_Lampiao'
lamp.data.energy=180; lamp.data.color=(1,.72,.42); lamp.data.shadow_soft_size=.12
cam=scene.camera
cam.data.type='PERSP'; cam.data.lens=30; cam.data.sensor_width=36
cam.location=wall+Vector((-.25,-6,1.7))
target=wall+Vector((-.25,0,2.45))
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.resolution_x=1600; scene.render.resolution_y=1100; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGBA'
scene.render.filepath=str(ROOT/'.boss/renders/hera-noite-casa-grande.png')
scene.render.film_transparent=False
bpy.ops.render.render(write_still=True)
(ROOT/'.boss/hera/camera-noite.json').write_text(json.dumps(dict(
 camera=list(cam.location),target=list(target),distance_from_wall=6,eye_height=1.7,
 lamp_local=[1.2,-.5,2.4],lamp_world=list(lamp.location),lamp_watts=180,
 moon_energy=.24,moon_color=list(moon.data.color),lens_mm=30),indent=2))
print('NIGHT RENDER DONE',flush=True)
