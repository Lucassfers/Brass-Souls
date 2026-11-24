"""Versão 2 da Activate_Caldeira_Da_Ordem_01, animada nos controles do rig (build_caldeira_rig.py).

Notas do usuário (2026-11-21): sem o braço "quebrando" no início; um passo à frente de apoio em vez de
só inclinar; pegar a roda pelo lado de FORA (palma para o centro); 2 giros com a válvula emperrada.
A recuperação (soltar, recuar, proteger o rosto, idle) vem da v1 (frames 48-99), deslocada.

blender.exe -b ArtSource/Caldeira/Activate_Caldeira_Da_Ordem_01.blend --python-exit-code 1 --python ArtSource/Caldeira/tools/anim_caldeira_v2.py
"""
import math
import shutil
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[3]
BLEND = ROOT / 'ArtSource/Caldeira/Activate_Caldeira_Da_Ordem_01.blend'
BACKUP_V1 = ROOT / 'ArtSource/Caldeira/Activate_Caldeira_Da_Ordem_01_v1.blend'
NAME = 'Activate_Caldeira_Da_Ordem_01'
FPS = 30

# ---------------- linha do tempo (frames) ----------------
F_PASSO0, F_PASSO1 = 3, 14       # passo à frente (pé esquerdo)
F_MAO0, F_PEGA = 2, 17           # mãos sobem até o aro
F_FECHA = 20                     # dedos fechados
F_TRAVA1, F_SOLTA1 = 20, 32      # 1º giro: força com a válvula emperrada / cede
F_FIM1 = 44
F_REPEGA0, F_REPEGA1 = 44, 52    # troca de pegada
F_TRAVA2, F_SOLTA2 = 52, 60      # 2º giro
F_FIM2 = 72                      # caldeira pega, solta a roda
V1_SOLTA = 48                    # frame da v1 equivalente a F_FIM2 (FK dos membros)
F_VOLTA = 84                     # pé e quadril de volta à posição inicial
F_MAO_L = 90                     # mão esquerda de volta ao idle
F_TESTA0, F_TESTA1 = 94, 108     # mão direita chega à testa / termina de passar
F_DESCE = 126                    # braço direito de volta ao idle
F_ULT = 136

# ---------------- ajuste fino ----------------
PASSO = 0.30                     # m à frente do pé esquerdo
QUADRIL_FRENTE, QUADRIL_DESCE = 0.20, 0.05
INCLINA = (9.0, 8.0, 6.0)        # graus de flexão de Spine_01/02/03 com as mãos na roda
ANG_PEGADA = 0.0                 # graus a partir da lateral do aro, rumo ao lado de longe
PUNHO_MAX = 16.0                 # dobra máxima do punho (Synty descola a mão acima de ~22°)
TRAVA_GRAUS = 4.0                # quanto a válvula cede enquanto está emperrada
ARO_R, TUBO_R, PALMA = 0.100, 0.011, 0.020
MAO_COMP = 0.060                 # punho -> centro da palma

# Sempre parte da v1 com rig (backup), para poder rodar de novo.
if not BACKUP_V1.exists():
    shutil.copy2(BLEND, BACKUP_V1)
bpy.ops.wm.open_mainfile(filepath=str(BACKUP_V1))
sc = bpy.context.scene
arm = bpy.data.objects['Personagem_Synty']
pb = arm.pose.bones
assert 'CTRL_Raiz' in pb, 'rode build_caldeira_rig.py antes'
assert arm.animation_data.action.name == NAME, arm.animation_data.action.name

W = arm.matrix_world.copy()
WR = W.to_3x3().normalized()
WI = W.inverted()

def arm_pos(p):
    return WI @ p

def arm_mat(pos_w, rot_w):
    return Matrix.Translation(arm_pos(pos_w)) @ (WR.inverted() @ rot_w).to_4x4()

def suave(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)

def janela(f, a, b):
    return suave((f - a) / max(b - a, 1e-6))

# ---------------- v1: matrizes dos controles por frame ----------------
ctrls = [b.name for b in arm.data.bones if b.name.startswith(('CTRL_', 'FK_', 'IK_', 'Polo_', 'MCH_Torcao_'))]
v1_action = arm.animation_data.action
v1_action.name = NAME + '_v1'
v1_action.use_fake_user = True
v1 = {}
for f in range(0, 100):
    sc.frame_set(f)
    v1[f] = {n: (W @ pb[n].matrix) for n in ctrls}   # mundo (com escala 0.01 embutida)
v1_local = {}
for g in range(0, 100):
    sc.frame_set(g)
    for n in ctrls:
        if n.startswith('FK_'):
            v1_local[(n, g)] = pb[n].rotation_quaternion.copy()
sc.frame_set(0)
OMBRO0 = {l: (arm.matrix_world @ pb['Shoulder_' + l].head) for l in 'LR'}
CABECA0 = arm.matrix_world @ pb['Head'].head

def v1_mundo(n, f):
    m = v1[f][n]
    return m.to_translation(), m.to_3x3().normalized()

# ---------------- válvula ----------------
val = bpy.data.objects['Caldeira_Valvula']
vm = [v.co for v in val.data.vertices]
c_loc = sum(vm, Vector()) / len(vm)
sc.frame_set(0)
eixo_loc = Vector((0.1, -0.688, -0.718)).normalized()     # sentido positivo do contrato (= -normal)
MV0 = val.matrix_world.copy()
C = MV0 @ c_loc
N = (MV0.to_3x3() @ -eixo_loc).normalized()               # normal da face (para cima e para o jogador)
EIXO_W = -N
UP = Vector((0, 0, 1))
FRENTE = Vector((0, -1, 0))
ESQ = Vector((1, 0, 0))
perto = (Vector((0, 0, C.z)) - C)
perto = (perto - N * perto.dot(N)).normalized()            # direção do aro mais perto do jogador
lat = N.cross(perto).normalized()
if lat.dot(ESQ) < 0:
    lat = -lat

def ang_valvula(f):
    j = lambda f, a: 0.35 * math.sin(f * 2.3 + a) * math.sin(f * 0.9)   # tranco de válvula emperrada
    if f <= F_TRAVA1:
        return 0.0
    if f <= F_SOLTA1:
        u = (f - F_TRAVA1) / (F_SOLTA1 - F_TRAVA1)
        return TRAVA_GRAUS * u * u + j(f, 0) * TRAVA_GRAUS * u
    if f <= F_FIM1:
        u = (f - F_SOLTA1) / (F_FIM1 - F_SOLTA1)
        return TRAVA_GRAUS + (120.0 - TRAVA_GRAUS) * (1 - (1 - u) ** 2)
    if f <= F_TRAVA2:
        return 120.0
    if f <= F_SOLTA2:
        u = (f - F_TRAVA2) / (F_SOLTA2 - F_TRAVA2)
        return 120.0 + TRAVA_GRAUS * u * u + j(f, 1.3) * TRAVA_GRAUS * u
    if f <= F_FIM2:
        u = (f - F_SOLTA2) / (F_FIM2 - F_SOLTA2)
        return 120.0 + TRAVA_GRAUS + (120.0 - TRAVA_GRAUS) * (1 - (1 - u) ** 2)
    return 240.0

def ang_maos(f):
    # as mãos acompanham a roda nos giros e voltam 120° na troca de pegada
    if f <= F_FIM1:
        return ang_valvula(f)
    if f <= F_REPEGA1:
        return 120.0 * (1 - janela(f, F_REPEGA0 + 1, F_REPEGA1 - 1))
    return ang_valvula(f) - 120.0

def pegada(lado, f):
    """Punho (IK) e orientação da mão segurando o aro pelo lado de fora."""
    s = 1 if lado == 'L' else -1
    a = math.radians(ANG_PEGADA)
    d0 = (lat * s * math.cos(a) - perto * math.sin(a)).normalized()
    giro = Quaternion(EIXO_W, math.radians(ang_maos(f) - 60.0))   # cada giro vai de -60° a +60° da lateral
    d = giro @ d0                                          # direção radial da pegada
    tang = EIXO_W.cross(d).normalized()
    if tang.dot(-perto) < 0:
        tang = -tang                                       # tangente rumo ao lado de longe
    palma = -d                                             # palma virada para o centro
    dedos = (tang - N * 0.35).normalized()
    dedos = (dedos - palma * dedos.dot(palma)).normalized()
    contato = C + d * (ARO_R + TUBO_R + PALMA)
    # troca de pegada: mãos afastam do aro
    if F_REPEGA0 < f < F_REPEGA1:
        k = math.sin(math.pi * (f - F_REPEGA0) / (F_REPEGA1 - F_REPEGA0))
        contato = contato + (d * 0.04 + N * 0.05) * k
    punho = contato - dedos * MAO_COMP
    return punho, orient(palma, dedos, s), contato

def orient(palma, dedos, s):
    palma = palma.normalized()
    dedos = (dedos - palma * dedos.dot(palma)).normalized()
    x = palma * s                                          # eixo X do controle = palma (L) / -palma (R)
    y = dedos
    z = x.cross(y).normalized()
    return Matrix((x, y, z)).transposed()

def polo_de(punho, dedos, s):
    # cotovelo para baixo e um pouco para fora, atrás do antebraço
    return punho - dedos * 0.30 - UP * 0.12 + ESQ * s * 0.08

# ---------------- montagem das matrizes alvo (mundo) ----------------
alvos = {n: [None] * (F_ULT + 1) for n in ctrls}

p_quad0, r_quad0 = v1_mundo('CTRL_Quadril', 0)
p_raiz0, r_raiz0 = v1_mundo('CTRL_Raiz', 0)
pe0 = {l: v1_mundo('IK_Pe_' + l, 0) for l in 'LR'}
mao0 = {l: v1_mundo('IK_Mao_' + l, 0) for l in 'LR'}
polo0 = {l: v1_mundo('Polo_Cotovelo_' + l, 0)[0] for l in 'LR'}

def set_mundo(n, f, pos, rot):
    alvos[n][f] = (pos, rot)

def rot_local(n, eixo_arm, graus):
    b = arm.data.bones[n]
    eixo = (b.matrix_local.to_3x3().inverted() @ eixo_arm).normalized()
    return Quaternion(eixo, math.radians(graus))

def bezier(a, c, b, u):
    return (1 - u) ** 2 * a + 2 * (1 - u) * u * c + u * u * b

def fk(n, f, delta):
    # ajustes somados à pose de idle (v1 frame 0), não ao repouso em T
    fk_rot[(n, f)] = v1_local[(n, 0)] @ delta

EIXO_X_ARM = Vector((1, 0, 0))   # flexão para a frente
EIXO_UP_ARM = Vector((0, 1, 0))  # torção
fk_rot = {}                      # (controle, frame) -> quaternion local (FK)

for f in range(0, F_FIM2 + 1):
    passo = janela(f, F_PASSO0, F_PASSO1)
    alcance = janela(f, F_MAO0, F_PEGA)
    trava = janela(f, F_TRAVA1, F_SOLTA1) * (1 - janela(f, F_SOLTA1, F_SOLTA1 + 4)) \
        + janela(f, F_TRAVA2, F_SOLTA2) * (1 - janela(f, F_SOLTA2, F_SOLTA2 + 4))
    girando = math.sin(math.pi * janela(f, F_SOLTA1, F_FIM1)) + math.sin(math.pi * janela(f, F_SOLTA2, F_FIM2))
    tremor = math.sin(f * 2.1) * 0.004 * trava

    # pé esquerdo dá o passo (arco), direito fica plantado
    p, r = pe0['L']
    sobe = math.sin(math.pi * passo) * 0.07
    set_mundo('IK_Pe_L', f, p + FRENTE * PASSO * passo + UP * sobe, r)
    set_mundo('IK_Pe_R', f, *pe0['R'])
    # quadril: transfere peso para o pé direito, depois vai à frente e desce; recua na força
    lado_peso = math.sin(math.pi * janela(f, 0, F_PASSO1)) * -0.035
    pos_q = p_quad0 + ESQ * lado_peso + FRENTE * (QUADRIL_FRENTE * passo - 0.035 * trava) \
        - UP * (QUADRIL_DESCE * passo + 0.012 * trava) + ESQ * tremor
    torcao = 5.0 * girando
    rq = Quaternion(UP, math.radians(-torcao)).to_matrix() @ Quaternion(ESQ, math.radians(6.0 * alcance)).to_matrix() @ r_quad0
    set_mundo('CTRL_Quadril', f, pos_q, rq)
    # raiz acompanha o quadril no chão (root motion)
    set_mundo('CTRL_Raiz', f, p_raiz0 + FRENTE * (QUADRIL_FRENTE * passo), r_raiz0)
    # polos dos joelhos: à frente e um pouco para fora de cada pé
    for l, s in (('L', 1), ('R', -1)):
        pp = alvos['IK_Pe_' + l][f][0]
        set_mundo('Polo_Joelho_' + l, f, pp + FRENTE * 0.5 + UP * 0.45 + ESQ * s * 0.08, Matrix.Identity(3))
    # mãos: do idle ao aro, por um arco à frente do corpo
    for l, s in (('L', 1), ('R', -1)):
        pg, rg, _ = pegada(l, max(f, F_PEGA))
        p0, r0 = mao0[l]
        meio = (p0 + pg) / 2 + FRENTE * 0.08 + UP * 0.06
        u = alcance
        pos = (1 - u) ** 2 * p0 + 2 * (1 - u) * u * meio + u * u * pg
        if f >= F_PEGA:
            pos, rg, _ = pegada(l, f)
            rot = rg
        else:
            rot = r0.to_quaternion().slerp(rg.to_quaternion(), u).to_matrix()
        set_mundo('IK_Mao_' + l, f, pos, rot)
        # cotovelo: do idle (para trás) para baixo da pegada, suave (sem o "quebrado" da v1)
        alvo_polo = polo_de(pg, rg.col[1], s) if f < F_PEGA else polo_de(pos, rg.col[1], s)
        fora = (polo0[l] + alvo_polo) / 2 + ESQ * s * 0.30          # cotovelo passa por fora do corpo
        set_mundo('Polo_Cotovelo_' + l, f, bezier(polo0[l], fora, alvo_polo, alcance), Matrix.Identity(3))
    # FK: coluna inclina com o alcance, torce no giro, endireita um pouco na força
    for i, nome in enumerate(('FK_Spine_01', 'FK_Spine_02', 'FK_Spine_03')):
        flex = INCLINA[i] * alcance - 2.5 * trava
        fk(nome, f, rot_local(nome, EIXO_UP_ARM, torcao * 0.5 * (1 if i else 0.5)) @ rot_local(nome, EIXO_X_ARM, flex))
    fk('FK_Neck', f, rot_local('FK_Neck', EIXO_X_ARM, -4.0 * alcance))
    fk('FK_Head', f, rot_local('FK_Head', EIXO_X_ARM, 14.0 * alcance + 3.0 * trava))
    for l, s in (('L', -1), ('R', 1)):
        fk('FK_Clavicle_' + l, f, rot_local('FK_Clavicle_' + l, EIXO_UP_ARM, s * 12.0 * alcance))

# dedos: fecham na pegada, abrem na troca e ao soltar
def fechamento(f):
    a = janela(f, F_PEGA - 2, F_FECHA)
    a *= 1 - janela(f, F_REPEGA0, F_REPEGA0 + 2) * (1 - janela(f, F_REPEGA1 - 2, F_REPEGA1))
    return a * (1 - janela(f, F_FIM2, F_FIM2 + 3))

DOBRA = {'Thumb': (15, 25, 20), 'IndexFinger': (55, 60, 40, 0), 'Finger': (60, 65, 45, 0)}
dedos_fk = [n for n in ctrls if n.startswith(('FK_Thumb', 'FK_IndexFinger', 'FK_Finger'))]
def eixo_dobra(n):
    b = arm.data.bones[n]
    lado = n[-1]
    palma_arm = Vector((0, -1, 0))                      # palmas para baixo na T-pose
    y = b.matrix_local.to_3x3().col[1].normalized()
    ax = y.cross(palma_arm).normalized()
    return (b.matrix_local.to_3x3().inverted() @ ax).normalized()

for f in range(0, F_ULT + 1):
    for n in dedos_fk:
        base = n[3:].rsplit('_', 1)[0]                  # ex.: Finger_01
        tipo, idx = base.rsplit('_', 1)
        ang = DOBRA[tipo][int(idx) - 1] * fechamento(f)
        fk(n, f, Quaternion(eixo_dobra(n), math.radians(ang)))

# ---------------- recuperação: solta, volta o pé, passa a mão na testa, idle ----------------
fim = {n: alvos[n][F_FIM2] for n in ctrls if alvos[n][F_FIM2] is not None}
fk_fim = {n: fk_rot[(n, F_FIM2)] for (n, ff) in list(fk_rot) if ff == F_FIM2}
testa = CABECA0 + UP * 0.10 + FRENTE * 0.12
T0 = testa - ESQ * 0.11 + FRENTE * 0.055               # punho direito no lado direito da testa
T1 = testa - ESQ * 0.01 + FRENTE * 0.055 + UP * 0.01   # ... e termina no meio (a mão cobre o lado esquerdo)
palma_w = FRENTE                                       # costas da mão encostam na testa
rot_testa0 = orient(palma_w, (ESQ * 0.85 + UP * 0.5).normalized(), -1)
rot_testa1 = orient(palma_w, (ESQ * 0.95 + UP * 0.3).normalized(), -1)
polo_testa = OMBRO0['R'] - ESQ * 0.45 + FRENTE * 0.15 - UP * 0.05   # cotovelo para fora, na altura do ombro

def slerp_m(a, b, u):
    qa, qb = a.to_quaternion(), b.to_quaternion()
    if qa.dot(qb) < 0:
        qb.negate()                                    # caminho mais curto
    return qa.slerp(qb, u).to_matrix()

def slerp3(a, m, b, u):
    # passa por uma orientação intermediária natural (evita giro de quase 180° da mão)
    return slerp_m(a, m, u * 2) if u < 0.5 else slerp_m(m, b, u * 2 - 1)

# mão direita "de lado": palma para o meio do corpo, dedos para cima-frente (subindo) / baixo-frente (descendo)
rot_sobe = orient(FRENTE * 0.5 + ESQ * 0.5, UP * 0.8 + ESQ * 0.3, -1)
rot_desce = orient(FRENTE * 0.7 + ESQ * 0.5, -UP, -1)

for f in range(F_FIM2 + 1, F_ULT + 1):
    v = janela(f, F_FIM2, F_VOLTA)
    # pé esquerdo volta (arco), quadril e raiz voltam ao idle, com um respiro aliviado depois
    pL, rL = fim['IK_Pe_L']
    set_mundo('IK_Pe_L', f, pL.lerp(pe0['L'][0], v) + UP * math.sin(math.pi * v) * 0.06, slerp_m(rL, pe0['L'][1], v))
    set_mundo('IK_Pe_R', f, *pe0['R'])
    respiro = math.sin(math.pi * janela(f, F_VOLTA, F_DESCE)) * 0.012
    pq, rq = fim['CTRL_Quadril']
    set_mundo('CTRL_Quadril', f, pq.lerp(p_quad0, v) + UP * respiro, slerp_m(rq, r_quad0, v))
    set_mundo('CTRL_Raiz', f, fim['CTRL_Raiz'][0].lerp(p_raiz0, v), r_raiz0)
    for l, s in (('L', 1), ('R', -1)):
        pp = alvos['IK_Pe_' + l][f][0]
        set_mundo('Polo_Joelho_' + l, f, pp + FRENTE * 0.5 + UP * 0.45 + ESQ * s * 0.08, Matrix.Identity(3))
    # FK: coluna endireita e respira; cabeça inclina e dá uma balançada enquanto a mão passa na testa
    passa = janela(f, F_TESTA0 - 4, F_TESTA0) * (1 - janela(f, F_TESTA1, F_TESTA1 + 6))
    w = janela(f, F_TESTA0, F_TESTA1)
    for i, nome in enumerate(('FK_Spine_01', 'FK_Spine_02', 'FK_Spine_03')):
        q1 = v1_local[(nome, 0)] @ rot_local(nome, EIXO_X_ARM, -3.0 * respiro / 0.012)
        fk_rot[(nome, f)] = fk_fim[nome].slerp(q1, v)
    fk_rot[('FK_Neck', f)] = fk_fim['FK_Neck'].slerp(v1_local[('FK_Neck', 0)], v)
    cab = rot_local('FK_Head', EIXO_UP_ARM, passa * (6.0 - 12.0 * w)) @ rot_local('FK_Head', EIXO_X_ARM, 10.0 * passa)
    fk_rot[('FK_Head', f)] = fk_fim['FK_Head'].slerp(v1_local[('FK_Head', 0)], v) @ cab
    fk_rot[('FK_Clavicle_L', f)] = fk_fim['FK_Clavicle_L'].slerp(v1_local[('FK_Clavicle_L', 0)], v)
    sobeR = janela(f, F_FIM2 + 6, F_TESTA0) * (1 - janela(f, F_TESTA1, F_DESCE))
    fk_rot[('FK_Clavicle_R', f)] = fk_fim['FK_Clavicle_R'].slerp(v1_local[('FK_Clavicle_R', 0)], v) \
        @ rot_local('FK_Clavicle_R', Vector((0, 0, 1)), -8.0 * sobeR)

def maos_recuperacao(fim):
  for f in range(F_FIM2 + 1, F_ULT + 1):
    # mão esquerda: do aro ao idle, por fora
    u = janela(f, F_FIM2, F_MAO_L)
    pm, rm = fim['IK_Mao_L']
    set_mundo('IK_Mao_L', f, bezier(pm, (pm + mao0['L'][0]) / 2 + ESQ * 0.15 + FRENTE * 0.10, mao0['L'][0], u), slerp_m(rm, mao0['L'][1], u))
    pp0 = fim['Polo_Cotovelo_L'][0]
    set_mundo('Polo_Cotovelo_L', f, bezier(pp0, (pp0 + polo0['L']) / 2 + ESQ * 0.35, polo0['L'], u), Matrix.Identity(3))
    # mão direita: sobe à testa por fora/à frente, passa devagar, desce por fora
    pm, rm = fim['IK_Mao_R']
    ppR = fim['Polo_Cotovelo_R'][0]
    if f <= F_TESTA0:
        u = janela(f, F_FIM2 + 2, F_TESTA0)
        c1 = T0 + FRENTE * 0.22 - UP * 0.30 - ESQ * 0.12     # recolhe à frente do peito e sobe
        pos, rot = bezier(pm, c1, T0, u), slerp3(rm, rot_sobe, rot_testa0, u)
        polo = bezier(ppR, (ppR + polo_testa) / 2 - ESQ * 0.30, polo_testa, u)
    elif f <= F_TESTA1:
        u = janela(f, F_TESTA0, F_TESTA1)
        pos = T0.lerp(T1, u) + FRENTE * 0.012 * math.sin(math.pi * u)
        rot = slerp_m(rot_testa0, rot_testa1, u)
        polo = polo_testa + ESQ * 0.08 * u
    else:
        u = janela(f, F_TESTA1, F_DESCE)
        c2 = (T1 + mao0['R'][0]) / 2 + FRENTE * 0.12 - ESQ * 0.25    # desce perto do corpo, pelo lado
        pos, rot = bezier(T1, c2, mao0['R'][0], u), slerp3(rot_testa1, rot_desce, mao0['R'][1], u)
        pt = polo_testa + ESQ * 0.08
        polo = bezier(pt, (pt + polo0['R']) / 2 - ESQ * 0.40 - UP * 0.10, polo0['R'], u)
    set_mundo('IK_Mao_R', f, pos, rot)
    set_mundo('Polo_Cotovelo_R', f, polo, Matrix.Identity(3))

maos_recuperacao(fim)

# ---------------- aplica e grava (chave por frame, depois reduz) ----------------
act = bpy.data.actions.new(NAME)
arm.animation_data.action = act
sc.frame_start, sc.frame_end = 0, F_ULT
ordem = [b.name for b in arm.data.bones]
dados = {}


# direção "neutra" da mão no espaço do antebraço (relação de repouso RES_Elbow -> IK_Mao)
NEUTRO = {l: (arm.data.bones['RES_Elbow_' + l].matrix_local.to_3x3().inverted()
              @ arm.data.bones['IK_Mao_' + l].matrix_local.to_3x3().col[1]).normalized() for l in 'LR'}
# no repouso, eixo do controle de mão/pé que coincide com o Z do antebraço/canela
REF_TORCAO = {}
for l in 'LR':
    for osso, ref in (('Elbow_' + l, 'IK_Mao_' + l), ('LowerLeg_' + l, 'IK_Pe_' + l)):
        zr = arm.data.bones['RES_' + osso].matrix_local.to_3x3().col[2]
        REF_TORCAO[osso] = (ref, (arm.data.bones[ref].matrix_local.to_3x3().inverted() @ zr).normalized())

for f in range(0, F_ULT + 1):
    for b in pb:
        if b.name in ctrls and not b.name.startswith('MCH_Torcao_'):
            b.matrix_basis = Matrix()
    for passo in range(2):
        for n in ordem:
            if n not in ctrls or n.startswith('MCH_Torcao_'):
                continue
            if n.startswith('FK_'):
                if (n, f) in fk_rot:
                    q = fk_rot[(n, f)]
                elif f <= F_FIM2:
                    q = v1_local[(n, round(f * V1_SOLTA / F_FIM2))]   # FK dos membros: v1 no tempo proporcional
                else:
                    q = v1_local[(n, round(V1_SOLTA * (1 - janela(f, F_FIM2, F_VOLTA))))]
                pb[n].rotation_quaternion = q
            elif alvos[n][f] is not None:
                pos, rot = alvos[n][f]
                pb[n].matrix = arm_mat(pos, rot)
            bpy.context.view_layer.update()
    # punho: a mão segue o antebraço (no máx. PUNHO_MAX) e o punho é reposto para a palma tocar o aro
    if True:
        for it in range(3):
            for l, s in (('L', 1), ('R', -1)):
                pos, rd = alvos['IK_Mao_' + l][f]
                re = pb['RES_Elbow_' + l].matrix.to_3x3().normalized()
                neutro = (WR @ re @ NEUTRO[l]).normalized()
                y = rd.col[1].normalized()
                ang = neutro.angle(y)
                if ang > math.radians(PUNHO_MAX):
                    q = neutro.rotation_difference(y)
                    y_lim = Quaternion(q.axis, math.radians(PUNHO_MAX)) @ neutro
                    rd = y.rotation_difference(y_lim).to_matrix() @ rd
                if F_PEGA <= f <= F_FIM2:
                    _, _, contato = pegada(l, f)
                    pos = contato - rd.col[1] * MAO_COMP
                    polo = polo_de(pos, rd.col[1], s)
                    pb['Polo_Cotovelo_' + l].matrix = arm_mat(polo, Matrix.Identity(3))
                elif F_MAO0 <= f < F_PEGA:
                    # converge suavemente para a pegada corrigida (sem salto no frame da pegada)
                    k = janela(f, F_MAO0, F_PEGA) ** 2
                    _, _, contato = pegada(l, F_PEGA)
                    pos_g = contato - rd.col[1] * MAO_COMP
                    pos = pos.lerp(pos_g, k)
                    polo_atual = alvos['Polo_Cotovelo_' + l][f][0]
                    polo = polo_atual.lerp(polo_de(pos_g, rd.col[1], s), k)
                    pb['Polo_Cotovelo_' + l].matrix = arm_mat(polo, Matrix.Identity(3))
                pb['IK_Mao_' + l].matrix = arm_mat(pos, rd)
                bpy.context.view_layer.update()
    if f == F_FIM2:
        real = {}
        for n in ('IK_Mao_L', 'IK_Mao_R', 'Polo_Cotovelo_L', 'Polo_Cotovelo_R'):
            m = W @ pb[n].matrix
            real[n] = (m.to_translation(), m.to_3x3().normalized())
        maos_recuperacao(real)
    # alvos de torção: braço/coxa ficam com a torção natural do IK; antebraço/canela seguem a mão/pé
    for n in ctrls:
        if not n.startswith('MCH_Torcao_'):
            continue
        osso = n[len('MCH_Torcao_'):]
        m = pb['RES_' + osso].matrix
        y = m.to_3x3().col[1].normalized()
        if osso in REF_TORCAO:
            ref, eixo_ref = REF_TORCAO[osso]
            z = pb[ref].matrix.to_3x3().normalized() @ eixo_ref
        else:
            z = pb['MCH_' + osso].matrix.to_3x3().col[2]
        z = (z - y * z.dot(y)).normalized()
        alvo = m.to_translation() + z * 15.0
        pb[n].matrix = Matrix.Translation(alvo) @ arm.data.bones[n].matrix_local.to_3x3().to_4x4()
    bpy.context.view_layer.update()
    for n in ctrls:
        q = pb[n].rotation_quaternion.copy()
        ant = dados.get((n, 'rot'))
        if ant and sum(a * b for a, b in zip(ant[-1], q)) < 0:
            q.negate()
        dados.setdefault((n, 'rot'), []).append(tuple(q))
        dados.setdefault((n, 'loc'), []).append(tuple(pb[n].location))

# válvula com o novo tempo
va = val.animation_data.action
cbv = va.layers[0].strips[0].channelbag(va.slots[0])
for i, fc in enumerate(sorted(cbv.fcurves, key=lambda c: c.array_index)):
    fc.keyframe_points.clear()
    fc.keyframe_points.add(F_ULT + 1)
    prev = None
    for f, k in enumerate(fc.keyframe_points):
        q = Quaternion(eixo_loc, math.radians(ang_valvula(f)))
        k.co = (f, q[i])
        k.interpolation = 'LINEAR'
    fc.update()

# redução de chaves (mesmo critério do rig)
def curvas(n, path, comps):
    cb = act.layers[0].strips[0].channelbag(act.slots[0])
    return [cb.fcurves.find(f'pose.bones["{n}"].{path}', index=i) for i in range(comps)]

def escrever(n, frames, loc):
    for tipo, path, comps in (('rot', 'rotation_quaternion', 4), ('loc', 'location', 3)):
        if tipo == 'loc' and not loc:
            continue
        vals = dados[(n, tipo)]
        for i in range(comps):
            fc = act.fcurve_ensure_for_datablock(arm, f'pose.bones["{n}"].{path}', index=i, group_name=n)
            fc.keyframe_points.clear()
            fc.keyframe_points.add(len(frames))
            for k, fr in zip(fc.keyframe_points, frames):
                k.co = (fr, vals[fr][i])
                k.interpolation = 'BEZIER'
                k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
            fc.update()

total = 0
for n in ctrls:
    loc = not n.startswith('FK_')
    dedo = n.startswith(('FK_Thumb', 'FK_IndexFinger', 'FK_Finger'))
    tol_r = math.radians(1.5 if dedo else 0.5)
    tol_l = 0.25
    frames = [0, F_ULT]
    while True:
        escrever(n, sorted(frames), loc)
        cr = curvas(n, 'rotation_quaternion', 4)
        cl = curvas(n, 'location', 3) if loc else None
        pior, pf = 0.0, None
        for f in range(0, F_ULT + 1):
            if f in frames:
                continue
            q = Quaternion([c.evaluate(f) for c in cr]).normalized()
            e = q.rotation_difference(Quaternion(dados[(n, 'rot')][f])).angle
            e = min(e, 2 * math.pi - e) / tol_r
            if cl:
                v = Vector([c.evaluate(f) for c in cl])
                e = max(e, (v - Vector(dados[(n, 'loc')][f])).length / tol_l)
            if e > pior:
                pior, pf = e, f
        if pior <= 1.0 or pf is None:
            break
        frames.append(pf)
    total += len(frames)

sc.frame_set(0)
bpy.ops.wm.save_mainfile(filepath=str(BLEND))
# ---------------- verificação (no arquivo salvo e reaberto) ----------------
bpy.ops.wm.open_mainfile(filepath=str(BLEND))
sc = bpy.context.scene
arm = bpy.data.objects['Personagem_Synty']
pb = arm.pose.bones
def osso_mundo(n):
    return W @ pb[n].head

pior_mao, pior_punho, onde_mao = 0.0, 0.0, ''
for f in range(0, F_ULT + 1):
    sc.frame_set(f)
    if F_PEGA <= f <= F_FIM2 and not (F_REPEGA0 < f < F_REPEGA1):
        for l in 'LR':
            _, _, contato = pegada(l, f)
            rh = pb['RES_Hand_' + l].matrix
            palma = W @ (rh.to_translation() + rh.to_3x3().col[1].normalized() * (MAO_COMP * 100))
            e = (palma - contato).length
            if e > pior_mao:
                pior_mao, onde_mao = e, f'{l}@{f}'
    for l in 'LR':
        ra = arm.data.bones['Hand_' + l].matrix_local.to_quaternion()
        re = arm.data.bones['Elbow_' + l].matrix_local.to_quaternion()
        rel_rest = re.inverted() @ ra
        rel = pb['Elbow_' + l].matrix.to_quaternion().inverted() @ pb['Hand_' + l].matrix.to_quaternion()
        a = math.degrees(rel_rest.rotation_difference(rel).angle)
        pior_punho = max(pior_punho, min(a, 360 - a))
def dist_seg(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length
dentro, saltos, ant = [], [], {}
for f in range(0, F_ULT + 1):
    sc.frame_set(f)
    a, b = osso_mundo('Spine_01'), osso_mundo('Neck')
    for l in 'LR':
        for o in ('Elbow_' + l, 'Hand_' + l):
            d = dist_seg(osso_mundo(o), a, b)
            if d < 0.14:
                dentro.append(f'{o}@{f}:{d * 100:.0f}cm')
        for o in ('Shoulder_' + l, 'Elbow_' + l, 'Hand_' + l):
            q = (W.to_3x3().normalized() @ pb[o].matrix.to_3x3().normalized()).to_quaternion()
            if o in ant:
                ang = math.degrees(ant[o].rotation_difference(q).angle)
                ang = min(ang, 360 - ang)
                if ang > 14:
                    saltos.append(f'{o}@{f}:{ang:.0f}°')
            ant[o] = q
print('DENTRO', dentro[:20], len(dentro), flush=True)
print('SALTOS', saltos[:20], len(saltos), flush=True)
print(f'V2 frames=0..{F_ULT} chaves={total} mao_aro_max={pior_mao * 100:.1f}cm ({onde_mao}) punho_max={pior_punho:.1f}°', flush=True)

print('V2 OK', BLEND, flush=True)
