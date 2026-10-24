# Exporta start_idle_01.fbx e start_01.fbx para Assets/Art/Animations/Humanoid/Orc (mesmo padrão dos FBX do orc no projeto:
# cm, Y-up, 30 fps, sem leaf bones; anim_dummy_mesh grava o bind pose = pose de repouso).
import bpy, os

sc = bpy.context.scene
arm = bpy.data.objects["root"]
dm = bpy.data.objects["anim_dummy_mesh"]
# destino: pasta dos clipes do orc no projeto Unity (relativa a ArtSource/Orc/)
outdir = os.path.normpath(os.path.join(os.path.dirname(bpy.data.filepath), "..", "..", "Assets", "Art", "Animations", "Humanoid", "Orc"))
orig_name = sc.name
try:
    for name in ("start_idle_01", "start_01"):
        act = bpy.data.actions[name]
        arm.animation_data.action = act
        arm.animation_data.action_slot = act.slots[0]
        sc.frame_start, sc.frame_end = int(act.frame_range[0]), int(act.frame_range[1])
        sc.frame_set(sc.frame_start)
        sc.name = name                      # nome do take no FBX
        dm.hide_set(False)
        for o in bpy.data.objects: o.select_set(False)
        arm.select_set(True); dm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(outdir, name + ".fbx"), use_selection=True, object_types={'ARMATURE', 'MESH'},
            global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE',
            axis_forward='-Z', axis_up='Y', use_mesh_modifiers=False, mesh_smooth_type='OFF',
            add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X',
            use_armature_deform_only=False, armature_nodetype='NULL',
            bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
            bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True,
            bake_anim_step=1.0, bake_anim_simplify_factor=0.0, use_custom_props=False)
finally:
    sc.name = orig_name
    dm.hide_set(True)
