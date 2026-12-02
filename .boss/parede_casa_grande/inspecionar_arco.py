import bpy, json, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
blend = sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else os.path.join(HERE,'checkpoint_quick.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
obj = bpy.data.objects['SM_Casa_Grande_Destruida']
for part in [obj]+list(obj.children_recursive):
    if part.name not in bpy.context.scene.objects:
        bpy.context.scene.collection.objects.link(part)
obj.location=(0,0,0)
bpy.context.view_layer.update()
bvh = BVHTree.FromObject(obj, bpy.context.evaluated_depsgraph_get())
checks = []
for direction, start in ((1,-3.7),(-1,-2.6)):
    for y,z in ((.6,.11),(.6,.8),(.6,1.75),(.6,2.2),(.6,2.39),(-.04,.5),(1.24,.5),(.2,2.15),(1.,2.15)):
        point,normal,index,dist = bvh.ray_cast(Vector((start,y,z)),Vector((direction,0,0)),1.1)
        checks.append({'origin':[start,y,z],'open':point is None})
        assert point is None, (start,y,z,list(point),obj.data.polygons[index].material_index)
    for y,z in ((.6,2.42),(.1,2.2),(1.1,2.2),(-.07,.5),(1.27,.5)):
        point,normal,index,dist = bvh.ray_cast(Vector((start,y,z)),Vector((direction,0,0)),1.1)
        assert point is not None, (start,y,z,'missing arch boundary')
        checks.append({'origin':[start,y,z],'wall':list(point)})
    for z,expected in ((.9,-3.315 if direction==1 else -2.935),(2.1,-3.265 if direction==1 else -2.985)):
        point,normal,index,dist = bvh.ray_cast(Vector((start,-.2,z)),Vector((direction,0,0)),1.1)
        material = obj.data.materials[obj.data.polygons[index].material_index].name if point is not None else None
        assert point is not None and abs(point.x-expected)<1e-4 and material=='M_Vil_PedraEscura', (z,point,material,expected)
        checks.append({'exposed_stone':list(point),'material':material,'projection_m':.015})
point,normal,index,dist = bvh.ray_cast(Vector((-3.125,.6,.3)),Vector((0,0,-1)),.5)
assert point is not None and abs(point.z-.1)<1e-5, ('threshold',point)
checks.append({'threshold':list(point)})
with open(os.path.join(HERE,'arco_raios.json'),'w') as f:
    json.dump(checks,f,indent=2)
print('ARCH_RAYS_OK', len(checks), flush=True)

for o in bpy.data.objects:
    o.hide_render = o != obj
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.render.resolution_x, scene.render.resolution_y = 1000, 900
scene.render.resolution_percentage = 100
world = bpy.data.worlds.new('Arco_World'); scene.world = world; world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.55,.60,.70,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.6
for loc,energy,size in (((-1.5,.2,2.6),180,2),((-4.4,.6,2.6),110,1.5)):
    bpy.ops.object.light_add(type='AREA',location=loc)
    light=bpy.context.object; light.data.energy=energy; light.data.shape='DISK'; light.data.size=size
    light.rotation_euler=(Vector((-3.125,.6,1.3))-light.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(-1.5,.35,1.5))
cam=bpy.context.object; cam.data.lens=19; cam.data.clip_start=.02
cam.rotation_euler=(Vector((-3.125,.6,1.4))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.camera=cam
scene.render.filepath=os.path.join(HERE,'preview_arco_interior.png')
bpy.ops.render.render(write_still=True)
cam.location=(-4.8,.9,1.5)
cam.rotation_euler=(Vector((-3.125,.6,1.4))-cam.location).to_track_quat('-Z','Y').to_euler()
scene.render.filepath=os.path.join(HERE,'preview_arco_ala.png')
bpy.ops.render.render(write_still=True)
