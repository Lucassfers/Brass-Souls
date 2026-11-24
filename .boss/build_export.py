# Regera start_idle_01 e start_01 no .blend, confere contra o solver, salva e exporta os FBX do projeto.
# Uso: blender -b ArtSource/Orc/Orc_Boss_Intro.blend --python .boss/build_export.py
import bpy, os, sys, traceback

def main():
    here = os.path.dirname(bpy.data.filepath)
    tools = os.path.join(here, "tools")
    def load(names):
        ns = {}
        for f in names:
            with open(os.path.join(tools, f), encoding="utf-8") as src:
                exec(compile(src.read(), f, "exec"), ns)
        return ns
    ns = load(("orc_core.py", "orc_anim.py"))
    vf = load(("orc_verify.py",))
    END = ns["END"]

    # mesmo procedimento do build_orc_intro.py, com a verificação antes do deslocamento para o frame 0
    arm = ns["ARM"]
    arm.animation_data_create()
    arm.animation_data.action = None
    idle, _ = ns["make_action"]("start_idle_01", ns["pose_idle"], ns["key_frames_idle"](), cyclic=True)
    start, _ = ns["make_action"]("start_01", ns["pose_start"], ns["key_frames_start"](), cyclic=False)
    keep = {f for f, _ in ns["K"]} | {f for s in ns["STRIKES"] for f in range(s - 5, 101)} | set(range(110, 153)) | {1, END}
    print("reduce start:", ns["reduce_action"](start, keep))
    print("reduce idle:", ns["reduce_action"](idle, {1, 76, 151}))

    for name, act, fn, frames in (("start_idle_01", idle, ns["pose_idle"], range(1, 152)),
                                  ("start_01", start, ns["pose_start"], range(1, END + 1))):
        r = vf["verify_action"](ns, act, fn, frames)
        print("verify_action", name, r, flush=True)
        if r["max_foot_cm"][0] > 0.3 or r["max_rot_deg"][0] > 1.0:
            raise RuntimeError(name + ": ação reduzida diverge do solver")

    ns["shift_action"](idle, -1)       # os clipes do projeto começam no frame 0
    ns["shift_action"](start, -1)
    ns["assign"](idle)
    bpy.ops.wm.save_mainfile()
    print("blend salvo", flush=True)

    # exportação com as mesmas opções do export_orc_intro.py; nome de arquivo com o prefixo usado no projeto
    sc = bpy.context.scene
    dm = bpy.data.objects["anim_dummy_mesh"]
    outdir = os.path.normpath(os.path.join(here, "..", "..", "Assets", "Art", "Animations", "Humanoid", "Orc"))
    for name, act in (("start_idle_01", idle), ("start_01", start)):
        ns["assign"](act)
        sc.frame_start, sc.frame_end = int(act.frame_range[0]), int(act.frame_range[1])
        sc.frame_set(sc.frame_start)
        sc.name = name                      # nome do take no FBX
        dm.hide_set(False)
        for o in bpy.data.objects: o.select_set(False)
        arm.select_set(True); dm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        out = os.path.join(outdir, "Orc_Warrior_" + name + ".fbx")
        res = bpy.ops.export_scene.fbx(
            filepath=out, use_selection=True, object_types={'ARMATURE', 'MESH'},
            global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_NONE',
            axis_forward='-Z', axis_up='Y', use_mesh_modifiers=False, mesh_smooth_type='OFF',
            add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X',
            use_armature_deform_only=False, armature_nodetype='NULL',
            bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False,
            bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True,
            bake_anim_step=1.0, bake_anim_simplify_factor=0.0, use_custom_props=False)
        if 'FINISHED' not in res:
            raise RuntimeError("exportação falhou: " + name)
        print("exportado", out, sc.frame_start, sc.frame_end, flush=True)
    print("RESULTADO OK END=%d" % END, flush=True)

try:
    main()
except Exception:
    traceback.print_exc()
    sys.stdout.flush(); sys.stderr.flush()
    os._exit(1)
