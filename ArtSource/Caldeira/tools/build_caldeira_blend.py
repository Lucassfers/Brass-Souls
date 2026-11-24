"""Build the editable scene from the Unity preview bake. Run with Blender --python.
Every integer frame is validated against the independent Unity world matrices.
"""
import json
import math
from pathlib import Path
import bpy
from mathutils import Matrix, Vector, Quaternion

ROOT = Path(__file__).resolve().parents[3]
NAME = 'Activate_Caldeira_Da_Ordem_01'
OUT = ROOT / 'ArtSource/Caldeira' / (NAME + '.blend')
DATA = ROOT / 'ArtSource/Caldeira/anim/caldeira_activate_bake.json'
MODEL = ROOT / 'Assets/Synty/PolygonFantasyHeroCharacters/Models/ModularCharacters.fbx'
BOILER = ROOT / 'Assets/Art/Environment/Props/Caldeira/Models/Caldeira_Ordem.fbx'
# Unity's FBX importer reflects X; Blender rotates the source Y-up to Z-up.
C = Matrix(((-1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))

def matrix(values):
    return Matrix([values[i:i+4] for i in range(0, 16, 4)])

def move_collection(obj, collection):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    collection.objects.link(obj)

def linear(action):
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for key in fc.keyframe_points:
                        key.interpolation = 'LINEAR'

def material_texture(obj, path):
    if not path or not (ROOT / path).is_file():
        return
    image = bpy.data.images.load(str(ROOT / path), check_existing=True)
    for mat in obj.data.materials:
        if mat is None:
            continue
        mat.use_nodes = True
        bsdf = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image = image
        mat.node_tree.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        mat.node_tree.nodes.active = tex

def build():
    data = json.loads(DATA.read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    collections = {}
    for name in ('Personagem', 'Caldeira', 'Cena'):
        collections[name] = bpy.data.collections.new(name)
        scene.collection.children.link(collections[name])
    bpy.ops.import_scene.fbx(filepath=str(MODEL), use_anim=False)
    arm = next(o for o in scene.objects if o.type == 'ARMATURE')
    for bone in arm.data.bones:
        if bone.name.endswith('.001'):
            bone.name = bone.name[:-4] + ' 1'
    active = {m['name']: m for m in data['meshes'] if m['active']}
    for obj in list(scene.objects):
        if obj.type == 'MESH' and obj.name not in active:
            bpy.data.objects.remove(obj, do_unlink=True)
    # This legacy FBX imports meshes in meters but bones in centimeters.
    # Preserve mesh world transforms while correcting the armature scale.
    mesh_world = {o: o.matrix_world.copy() for o in scene.objects if o.type == 'MESH'}
    arm.matrix_world = Matrix.Scale(.01, 4) @ arm.matrix_world
    bpy.context.view_layer.update()
    for obj, world in mesh_world.items():
        obj.matrix_world = world
    for obj in list(scene.objects):
        move_collection(obj, collections['Personagem'])
        if obj.type == 'MESH':
            material_texture(obj, active[obj.name]['textures'][0])
    bpy.context.view_layer.update()
    arm.name = 'Personagem_Synty'
    arm.show_in_front = True
    arm.data.display_type = 'STICK'
    arm['root_motion'] = 'Root'
    rest = {n['name']: matrix(n['matrix']) for n in data['rest']}
    offsets = {b.name: (C @ rest[b.name]).inverted() @ arm.matrix_world @ b.matrix_local for b in arm.data.bones}
    rest_error = max(((arm.matrix_world @ b.head_local) - (C @ rest[b.name]).translation).length for b in arm.data.bones)
    print('REST_HEAD_ERROR_METERS', rest_error, flush=True)
    assert rest_error < .001, 'Source FBX coordinate conversion mismatch'
    arm.animation_data_create()
    arm.animation_data.action = bpy.data.actions.new(NAME)
    action = arm.animation_data.action
    scene.render.fps = 30
    scene.frame_start, scene.frame_end = 0, 99
    previous = {}
    for frame in data['frames']:
        scene.frame_set(frame['frame'])
        targets = {n['name']: arm.matrix_world.inverted() @ C @ matrix(n['matrix']) @ offsets[n['name']] for n in frame['bones'] if n['name'] in arm.pose.bones}
        for pb in arm.pose.bones:
            # Explicit parent matrices avoid dependency-graph lag while keying.
            pb.matrix_basis = pb.bone.convert_local_to_pose(targets[pb.name], pb.bone.matrix_local,
                parent_matrix=targets[pb.parent.name] if pb.parent else Matrix.Identity(4),
                parent_matrix_local=pb.parent.bone.matrix_local if pb.parent else Matrix.Identity(4), invert=True)
            pb.rotation_mode = 'QUATERNION'
            q = pb.rotation_quaternion.copy()
            if pb.name in previous and q.dot(previous[pb.name]) < 0:
                q.negate()
            pb.rotation_quaternion = q
            previous[pb.name] = q
            for prop in ('location', 'rotation_quaternion', 'scale'):
                pb.keyframe_insert(prop, frame=frame['frame'], group=pb.name)
    linear(action)
    maximum, worst = 0.0, None
    for frame in data['frames']:
        scene.frame_set(frame['frame'])
        bpy.context.view_layer.update()
        for node in frame['bones']:
            if node['name'] not in arm.pose.bones:
                continue
            expected = (C @ matrix(node['matrix'])).translation
            actual = arm.matrix_world @ arm.pose.bones[node['name']].head
            error = (expected - actual).length
            if error > maximum:
                maximum, worst = error, (frame['frame'], node['name'])
    print('BLENDER_VALIDATION max_head_error_m=%.10f worst=%s' % (maximum, worst), flush=True)
    assert maximum <= .001, 'Bone head error exceeds 1 mm'
    scene['validation_max_head_error_m'] = maximum
    scene['validation_samples'] = 100 * len(arm.pose.bones)
    scene['source_bake'] = str(DATA.relative_to(ROOT))

    before = set(scene.objects)
    bpy.ops.import_scene.fbx(filepath=str(BOILER), use_anim=False)
    boiler_objects = list(set(scene.objects) - before)
    boiler_nodes = {n['name']: matrix(n['matrix']) for n in data['boiler']}
    # Caldeira's FBX uses meters. Calibrate with its exact prefab matrices.
    model_root = next(o for o in boiler_objects if o.parent is None)
    source_root = model_root.matrix_world.copy()
    # Match named mesh pivots, preserving the imported mesh coordinate basis.
    valve = next(o for o in boiler_objects if o.name == data['valveName'])
    source_valve = valve.matrix_world.copy()
    # Unity->Blender world conversion for transforms exported from Blender.
    # The local handedness conversion is supplied by matching the FBX root.
    unity_root_name = model_root.name
    if unity_root_name not in boiler_nodes:
        unity_root_name = 'Caldeira_Ordem'
    target_root = boiler_nodes[unity_root_name]
    # C^-1 restores a right-handed local mesh coordinate frame.
    placement = C @ target_root @ C.inverted()
    for obj in boiler_objects:
        if obj.parent is None:
            obj.matrix_world = placement @ obj.matrix_world
        move_collection(obj, collections['Caldeira'])
    bpy.context.view_layer.update()
    print('BOILER', model_root.name, 'valve', tuple(valve.matrix_world.translation), 'expected', tuple((C @ boiler_nodes[data['valveName']]).translation), flush=True)
    # Derive axis in Blender from the serialized Unity local axis, including reflection.
    axis_world = -(C.to_3x3() @ boiler_nodes[data['valveName']].to_3x3() @ Vector(data['valveAxis'])).normalized()
    axis_local = (valve.matrix_world.to_3x3().inverted() @ axis_world).normalized()
    initial = valve.rotation_quaternion.copy() if valve.rotation_mode == 'QUATERNION' else valve.rotation_euler.to_quaternion()
    valve.rotation_mode = 'QUATERNION'
    def ramp(t, a, b):
        x = max(0, min(1, (t-a)/(b-a)))
        return x*x*(3-2*x)
    for f in range(100):
        angle = 120 * (ramp(f/30, .55, 1) + ramp(f/30, 1.15, 1.6)) * data['valveSign']
        valve.rotation_quaternion = initial @ Quaternion(axis_local, math.radians(angle))
        valve.keyframe_insert('rotation_quaternion', frame=f)
    linear(valve.animation_data.action)
    for obj in boiler_objects:
        if obj.type != 'MESH':
            continue
        for mat in obj.data.materials:
            if mat and mat.use_nodes:
                for node in mat.node_tree.nodes:
                    if node.type == 'TEX_IMAGE' and node.image:
                        candidate = BOILER.parent.parent / 'Textures' / Path(node.image.filepath.replace('\\', '/')).name
                        if candidate.exists():
                            node.image.filepath = str(candidate)
                            node.image.reload()
                        mat.node_tree.nodes.active = node
        if 'eter' in obj.name.lower():
            for mat in obj.data.materials:
                if mat and mat.use_nodes:
                    bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
                    if bsdf:
                        bsdf.inputs['Emission Color'].default_value = (.08, .65, 1, 1)
                        for f, value in ((0, 0), (47, 0), (48, 3), (99, 3)):
                            bsdf.inputs['Emission Strength'].default_value = value
                            bsdf.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, -.015))
    floor = bpy.context.object
    floor.name = 'Chao'
    floor.color = (.15, .18, .22, 1)
    move_collection(floor, collections['Cena'])
    bpy.ops.object.camera_add(location=(4.2, -5.5, 3.2))
    camera = bpy.context.object
    camera.name = 'Camera_Conferencia'
    camera.rotation_euler = (Vector((0, -.5, .95)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 3.9
    scene.camera = camera
    move_collection(camera, collections['Cena'])
    bpy.ops.object.light_add(type='AREA', location=(2, -3, 5))
    bpy.context.object.name = 'Luz_Principal'
    bpy.context.object.data.energy = 900
    bpy.context.object.data.shape = 'DISK'
    bpy.context.object.data.size = 4
    move_collection(bpy.context.object, collections['Cena'])
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.render.resolution_x = scene.render.resolution_y = 1000
    scene.render.resolution_percentage = 100
    scene.display.shading.light = 'STUDIO'
    scene.display.shading.color_type = 'TEXTURE'
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = 'BOTH'
    scene.display.shading.background_type = 'WORLD'
    scene.world = bpy.data.worlds.new('Ambiente')
    scene.world.color = (.055, .065, .085)
    scene.frame_set(0)
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.region_3d.view_perspective = 'CAMERA'
                area.spaces.active.shading.color_type = 'TEXTURE'
    for img in bpy.data.images:
        if img.source == 'FILE' and not img.packed_file:
            filename = Path(img.filepath.replace('\\', '/')).name
            candidates = list((ROOT / 'Assets/Synty/PolygonFantasyHeroCharacters').rglob(filename))
            if candidates:
                img.filepath = str(candidates[0])
                img.reload()
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
    for f in (0, 24, 40, 51, 66, 99):
        scene.frame_set(f)
        scene.render.filepath = str(ROOT / ('UIReview/Visual/caldeira_blend_f%02d.png' % f))
        bpy.ops.render.render(write_still=True)
    print('BUILD OK', str(OUT), flush=True)

if __name__ == '__main__':
    build()
