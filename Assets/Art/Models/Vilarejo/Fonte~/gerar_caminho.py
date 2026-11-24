# Caminho de pedras estreito até as portas (mesmo calçamento da estrada), inteiro e destruído.
import sys, os
SRC = sys.argv[sys.argv.index("--") + 2]
code = open(SRC, encoding="utf-8").read()
exec(compile(code[:code.index("# ================================================================= MODELOS")], SRC, "exec"))
exec(compile(code[code.index("# ================================================================= ESTRADA DE PEDRA STEAMPUNK (modular)"):code.index("def in_entry(")], SRC, "exec"))
random.seed(31)
def caminho(L, W, ruin):
    global RUIN
    RUIN = ruin
    seg_box((W + 0.2, 0.05), 0, 0.025, 0, L, "Rejunte")
    edge = lambda yc: 1.0
    cobble_field(-W / 2, W / 2, 0, L, row=0.3)
    # pedras de borda irregulares
    for s_ in (-1, 1):
        y = 0.0
        while y < L - 0.1:
            l = random.uniform(0.3, 0.5)
            if not (ruin and random.random() < 0.3):
                o = box((0.22, l - 0.04, 0.14), (s_ * (W / 2 + 0.12), y + l / 2, 0.07), random.choice(["PedraEscura", "Pedra"]), bevel=0.02)
                o.rotation_euler = (0, 0, random.uniform(-0.12, 0.12))
            y += l
    if ruin:
        weeds(-W / 2 + 0.1, W / 2 - 0.1, 0.2, L - 0.2, 2)
    RUIN = False
caminho(2.0, 1.4, False); finish_model("Caminho_Pedras", sub="Estrada")
caminho(2.0, 1.4, True); finish_model("Caminho_Pedras_Destruido", sub="Estrada")
for o in MODELS:
    bpy.ops.object.select_all(action="DESELECT"); o.select_set(True)
    for c in o.children: c.select_set(True)
    bpy.context.view_layer.objects.active = o
    p = os.path.join(OUT, "Estrada", o.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=p, use_selection=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                             bake_space_transform=True, object_types={"MESH", "EMPTY"}, mesh_smooth_type="FACE", use_mesh_modifiers=True, add_leaf_bones=False)
    print("FBX", p)
