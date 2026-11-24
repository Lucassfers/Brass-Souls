# Valida a sentinela dormente sem salvar o .blend ou exportar animações.
# Uso: blender -b ArtSource/Orc/Orc_Boss_Intro.blend --python .boss/check_sleep.py
import json, math, shutil, traceback
from pathlib import Path
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "ArtSource/Orc/tools"
OUT = ROOT / ".boss/renders"

def load(names):
    ns = {}
    for name in names:
        path = TOOLS / name
        exec(compile(path.read_text(encoding="utf-8"), str(path), "exec"), ns)
    return ns

def report(label, value):
    print(label + ": " + json.dumps(value, ensure_ascii=False, sort_keys=True), flush=True)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    assert shutil.disk_usage(OUT).free > 64 * 1024 * 1024, "Espaço insuficiente para os PNGs."
    ns = load(("orc_core.py", "orc_anim.py", "orc_check.py", "orc_muscles.py"))
    rv = load(("orc_review.py",))
    rv["SP"] = str(OUT)
    frames = range(1, 152)
    pose = ns["pose_idle"]
    failures = []
    def require(condition, message):
        if not condition: failures.append(message)

    require(set(ns["SLEEP"]) == set(ns["REST"]), "SLEEP mudou seu conjunto de chaves.")
    report("SLEEP", ns["SLEEP"])
    rep = ns["analyze"](pose, frames)
    report("analyze", rep)
    for key in ("reach_n", "axe_pen_n", "foot_pen_n", "pops_n", "elbow_jump_n"):
        require(rep[key] == 0, key + " deve ser zero.")
    worst, ranges = ns["muscle_scan"](ns, pose, frames, lim=0.85)
    report("muscle_scan", {"worst": worst, "acima_085": ranges,
                           "escopo": "braços/punhos previstos; frames da ferramenta começam em zero"})
    require(not ranges, "Há músculos previstos acima de 0,85.")

    ns["reset_state"]()
    samples, pommels, actual_pommels, heads, trunks, neck_heads = [], [], [], [], [], []
    raw_max = {}
    # Mede também a ponta real da prop, após aplicar os quatérnios ao rig.
    pommel_local = ns["AXE_LOCAL_ARM"].inverted() @ (ns["GRIP0"] + ns["POMMEL"])
    for fr in frames:
        q, loc, info = pose(fr)
        samples.append((q, loc))
        pommels.append(info["grip"] + info["axe_G"] @ ns["POMMEL"])
        rv["apply_pose"](ns, q, loc)
        actual_pommels.append(ns["AXE"].matrix_world @ pommel_local)
        head = ns["ARM"].matrix_world @ ns["ARM"].pose.bones["head.x"].head
        heads.append(head.z * 100)
        P = {k: list(v) if isinstance(v, tuple) else v for k, v in ns["SLEEP"].items()}
        ns["apply_breath"](P, 1 + (fr - 1) % ns["IDLE_LEN"], P["breath_amp"])
        trunks.append(sum(P[k][0] for k in ("hip_rot", "sp1", "sp2", "sp3")))
        neck_heads.append(P["neck"][0] + P["head"][0])
        for side in ("r", "l"):
            D = info["D"]
            ms = ns["muscles"](side, *ns["hand_anat"](D["hand." + side], side),
                               ns["arm_twist"](D["arm_stretch." + side], side))
            for key, value in ms.items():
                name = side + "_" + key
                raw_max[name] = max(raw_max.get(name, 0), abs(value))
        if fr == 1:
            low, clearance = rv["mesh_lowest"](), rv["axe_clearance"]()
            report("contatos_frame_1", {"mesh_lowest_m": low, "axe_clearance": clearance,
                   "axe_low_cm": info["axe_low"], "pommel_cm": list(pommels[0]),
                   "joelho_direito_cm": list(info["Hp"]["leg_stretch.r"]),
                   "humanoid": ns["humanoid_check"](info)})
            require(low >= -0.01, "A malha afunda mais de 1 cm.")
            require(clearance["inside"] == {}, "Machado atravessa o corpo.")
            report("cabeca_frame_1", {"head_world_height_cm": heads[0],
                   "head_solver_height_cm": info["Hp"]["head.x"].y,
                   "acima_joelho_esquerdo_cm": info["Hp"]["head.x"].y - info["Hp"]["leg_stretch.l"].y,
                   "frente_do_peito_cm": info["Hp"]["head.x"].z - info["Hp"]["spine_03.x"].z,
                   "inclinacao_cabo_vertical_deg": math.degrees((info["axe_G"] @ ns["SHAFT0"]).angle(Vector((0, 1, 0))))})

    displacement = max((p - pommels[0]).length for p in pommels)
    actual_displacement = 100 * max((p - actual_pommels[0]).length for p in actual_pommels)
    q0, l0 = samples[0]; q1, l1 = samples[-1]
    exact = tuple(l0) == tuple(l1) and all(tuple(q0[n]) == tuple(q1[n]) for n in q0)
    report("loop_1_151", {"pommel_max_cm": displacement, "pommel_malha_max_cm": actual_displacement,
           "pose_151_igual_1": exact, "head_height_cm_min_max": [min(heads), max(heads)],
           "tronco_pitch_deg_min_max": [min(trunks), max(trunks)],
           "neck_head_pitch_deg_min_max": [min(neck_heads), max(neck_heads)],
           "musculos_abs_max_sem_arredondar": raw_max})
    require(displacement <= 0.3 and actual_displacement <= 0.3, "Ponta do cabo desliza mais de 0,3 cm.")
    require(exact, "Frame 151 difere do frame 1.")
    require(min(trunks) >= 10 and max(trunks) <= 25, "Pitch do tronco fora de 10–25 graus.")
    require(min(neck_heads) >= 30 and max(neck_heads) <= 45, "Pitch da cabeça/pescoço fora de 30–45 graus.")
    require(max(raw_max.values()) <= 0.85, "Músculo sem arredondamento acima de 0,85.")
    require(raw_max["r_fore_tw"] <= 0.5 and raw_max["r_in_out"] <= 0.5, "Punho direito ultrapassa 0,5.")
    # A intro antiga carrega; a nova coreografia pertence ao próximo brief.
    ns["reset_state"]()
    ns["pose_start"](1); ns["pose_start"](ns["END"])

    # Chão e câmera existem apenas nesta sessão de revisão, sem salvar o projeto.
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'MATERIAL'
    sc.display.shading.show_shadows = True
    sc.display.shading.show_cavity = True
    sc.render.film_transparent = False
    sc.render.use_stamp = False
    sc.camera = rv["CAM"]
    sc.camera.data.type = 'ORTHO'
    sc.camera.data.ortho_scale = 2.35
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0))
    ground = bpy.context.object
    ground.name = "Revisao_Sono_Chao"
    mat = bpy.data.materials.new("Revisao_Sono_Chao")
    mat.diffuse_color = (0.19, 0.20, 0.22, 1)
    ground.data.materials.append(mat)
    rv["VIEWS"].update(front=((0, -4.2, 1.1), (0, -0.15, 0.75)),
                       q34=((2.8, -3.2, 1.9), (0, -0.15, 0.85)),
                       side=((4.4, -0.15, 1.1), (0, -0.15, 0.75)),
                       left=((-4.4, -0.15, 1.1), (0, -0.15, 0.75)),
                       back=((0, 4.2, 1.1), (0, -0.15, 0.75)))
    ns["reset_state"]()
    q, loc, _ = pose(1)
    rv["apply_pose"](ns, q, loc)
    paths = rv["render"]("sleep", ("front", "side", "q34", "back", "left"), 640)
    sc.render.use_stamp = True
    for name in ("date", "time", "render_time", "frame", "filename", "scene", "camera"):
        setattr(sc.render, "use_stamp_" + name, False)
    sc.render.use_stamp_note = True
    sc.render.stamp_font_size = 18
    loop_frames = (1, 31, 61, 91, 121)
    paths.append(rv["sheet"](ns, pose, loop_frames, "q34", "sleep_loop_q34", res=640, cols=5))
    for fr in loop_frames:
        path = (OUT / f"_tmp_sleep_loop_q34_{fr:04d}.png").resolve()
        assert path.parent == OUT.resolve()
        path.unlink()
    report("renders", paths)
    report("resultado", {"aprovado": not failures, "falhas": failures})
    assert not failures, "; ".join(failures)

try:
    main()
except Exception:
    traceback.print_exc()
    # Garante falha no processo mesmo sem a opção --python-exit-code do Blender.
    import os, sys
    sys.stdout.flush(); sys.stderr.flush()
    os._exit(1)
