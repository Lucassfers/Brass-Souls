import bpy
import os

tools = os.path.join(os.path.dirname(bpy.data.filepath), "tools")
ns = {}
for filename in ("orc_core.py", "orc_anim.py"):
    with open(os.path.join(tools, filename), encoding="utf-8") as source:
        exec(compile(source.read(), filename, "exec"), ns)
verify = {}
with open(os.path.join(tools, "orc_verify.py"), encoding="utf-8") as source:
    exec(compile(source.read(), "orc_verify.py", "exec"), verify)

arm = ns["ARM"]
arm.animation_data_create()
arm.animation_data.action = None
idle, _ = ns["make_action"]("start_idle_01", ns["pose_idle"], ns["key_frames_idle"](), cyclic=True)
print(ns["reduce_action"](idle, {1, 76, 151}))
result = verify["verify_action"](ns, idle, ns["pose_idle"], range(1, 152))
print("verify_action:", result, flush=True)
if result["max_foot_cm"][0] > 0.3 or result["max_rot_deg"][0] > 1.0:
    raise RuntimeError("Idle verification exceeded tolerance")
ns["shift_action"](idle, -1)
ns["assign"](idle)
sc = bpy.context.scene
dm = bpy.data.objects["anim_dummy_mesh"]
sc.frame_start, sc.frame_end = int(idle.frame_range[0]), int(idle.frame_range[1])
sc.frame_set(sc.frame_start)
sc.name = "start_idle_01"
dm.hide_set(False)
for obj in bpy.data.objects:
    obj.select_set(False)
arm.select_set(True)
dm.select_set(True)
bpy.context.view_layer.objects.active = arm
out = os.path.normpath(os.path.join(os.path.dirname(bpy.data.filepath), "..", "..", "Assets", "Art", "Animations", "Humanoid", "Orc", "Orc_Warrior_start_idle_01.fbx"))
result = bpy.ops.export_scene.fbx(
    filepath=out, use_selection=True, object_types={'ARMATURE', 'MESH'},
    global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE',
    axis_forward='-Z', axis_up='Y', use_mesh_modifiers=False, mesh_smooth_type='OFF',
    add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X',
    use_armature_deform_only=False, armature_nodetype='NULL',
    bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
    bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True,
    bake_anim_step=1.0, bake_anim_simplify_factor=0.0, use_custom_props=False)
if 'FINISHED' not in result:
    raise RuntimeError("FBX export failed: " + str(result))
