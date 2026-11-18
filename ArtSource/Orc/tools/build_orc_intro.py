# Regera as ações start_idle_01 e start_01 no Orc_Boss_Intro.blend a partir de orc_anim.py.
# Uso: abrir o .blend no Blender e rodar este script no Text Editor.
import bpy, os

TOOLS = os.path.join(os.path.dirname(bpy.data.filepath), "tools")
ns = {}
for f in ("orc_core.py", "orc_anim.py"):
    exec(open(os.path.join(TOOLS, f), encoding="utf-8").read(), ns)

arm = ns["ARM"]
arm.animation_data_create()
arm.animation_data.action = None
idle, _ = ns["make_action"]("start_idle_01", ns["pose_idle"], ns["key_frames_idle"](), cyclic=True)
start, _ = ns["make_action"]("start_01", ns["pose_start"], ns["key_frames_start"](), cyclic=False)
keep = {f for f, _ in ns["K"]} | {f for s in ns["STRIKES"] for f in range(s - 5, 101)} | set(range(110, 153)) | {1, ns["END"]}
print(ns["reduce_action"](start, keep))
print(ns["reduce_action"](idle, {1, 76, 151}))
# os clipes do projeto começam no frame 0
ns["shift_action"](idle, -1)
ns["shift_action"](start, -1)
ns["assign"](idle)
