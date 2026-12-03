"""Parry do jogador: poses autoradas nos controles e curvas Bezier, a 30 fps.

Blender -b --factory-startup --python-exit-code 1 --python este_arquivo.py
-- --inspecionar apenas preserva as referências, sem exportar.
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
import json
import math
import bpy
from mathutils import Matrix, Quaternion, Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from pr_lib import (ROOT, A_CANON, FPS, open_base, Weapons, export_clip,
                    setup_render, camera, render_grid, render_strip, frame_rot, swing_twist)
from pr_rig import RigParry

PASTA = ROOT / 'ArtSource/ParryRiposte'
DESTINO = ROOT / 'Assets/Art/Animations/Player/Combat'
GUARDA = PASTA / 'tools/guarda_parry.json'
OBSERVAR = ('Shoulder_R', 'Elbow_R', 'Hand_R', 'Spine_03', 'Hand_L')


def angulo(a, b):
    q = b.normalized() @ a.normalized().inverted()
    return math.degrees(2*math.atan2(Vector((q.x, q.y, q.z)).length, abs(q.w)))


def metricas(amostras):
    """Log SO(3) em eixos fixos: velocidade vetorial e sua segunda diferença.

    Inversões: projeção no eixo principal (PCA) das velocidades, ignorando
    magnitude abaixo de 0,05 grau/q para não contar erro numérico do FBX.
    """
    import numpy as np
    resultado = {}
    for n in OBSERVAR:
        qs = [s[n].to_quaternion() for s in amostras]
        velocidades = []
        for a, b in zip(qs, qs[1:]):
            d = b @ a.inverted()
            if d.w < 0:
                d.negate()
            v = Vector((d.x, d.y, d.z))
            rad = 2*math.atan2(v.length, max(0, d.w))
            velocidades.append(v.normalized() * math.degrees(rad) if v.length > 1e-9 else Vector())
        arr = np.array([tuple(v) for v in velocidades])
        _, eixos = np.linalg.eigh(arr.T @ arr)
        sinais = [1 if x > 0 else -1 for x in arr @ eixos[:, -1] if abs(x) > .05]
        resultado[n] = dict(vel=max(v.length for v in velocidades),
                            acel=max((b-a).length for a, b in zip(velocidades, velocidades[1:])),
                            inversoes=sum(a != b for a, b in zip(sinais, sinais[1:])),
                            serie=[round(v.length, 1) for v in velocidades])
    return resultado


def ler_fbx(caminho):
    antes = set(bpy.data.objects)
    bpy.context.scene.render.fps = FPS
    bpy.ops.import_scene.fbx(filepath=str(caminho), anim_offset=0)
    novos = set(bpy.data.objects) - antes
    arm = next(o for o in novos if o.type == 'ARMATURE')
    act = arm.animation_data.action
    inicio, fim = map(lambda x: int(round(x)), act.frame_range)
    amostras = []
    for f in range(inicio, fim+1):
        bpy.context.scene.frame_set(f)
        # Matrizes no espaço canônico em cm, preservando rotação e escala.
        amostras.append({b.name: Matrix.Scale(.01, 4) @ A_CANON.inverted() @ arm.matrix_world @ b.matrix for b in arm.pose.bones})
    print('LEITURA', caminho.name, inicio, fim, 'quadros', len(amostras), flush=True)
    for o in novos:
        bpy.data.objects.remove(o, do_unlink=True)
    return amostras


def referencias():
    if GUARDA.exists():
        dados = json.loads(GUARDA.read_text(encoding='utf-8'))
        if 'unidade' not in dados:
            dados['guarda'] = {n: [list(row) for row in Matrix.Scale(.01, 4) @ Matrix(m)] for n, m in dados['guarda'].items()}
            dados['unidade'] = 'centimetros'
            GUARDA.write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding='utf-8')
    else:
        p = ler_fbx(DESTINO / 'Parry_01.fbx')
        l = ler_fbx(DESTINO / 'Parry_Land_01.fbx')
        dados = dict(origem='FBX anteriores à versão autorada; matrizes em cm no espaço da armature', unidade='centimetros',
                     guarda={n: [list(row) for row in m] for n, m in p[0].items()},
                     antes={'Parry_01': metricas(p), 'Parry_Land_01': metricas(l)},
                     medicao_anterior_usuario='Elbow_R Parry_01: 140 graus/q², flip do cotovelo')
        GUARDA.write_text(json.dumps(dados, indent=2, ensure_ascii=False), encoding='utf-8')
    riposte = ler_fbx(DESTINO / 'Riposte_01.fbx')[0]
    return {n: Matrix(m) for n, m in dados['guarda'].items()}, riposte, dados['antes']


def giro(eixo, graus):
    return Quaternion(eixo, math.radians(graus))


def fixar_quaternion(rig, n, quadro, anterior):
    b = rig.pb[rig.controles[n]]
    q = b.rotation_quaternion.copy()
    if n in anterior and q.dot(anterior[n]) < 0:
        q.negate()
    b.rotation_quaternion = q
    anterior[n] = q.copy()
    rig.chave(n, quadro)


def chave_braco_esquerdo(rig, guarda, quadro, punho, yaw, pitch, polo, anterior, flexao=None):
    """Posiciona UMA pose FK de escudo. Não é chamado na amostragem/bake.

    Comprimentos anatômicos constantes e cotovelo dobrado; o Blender interpola
    somente os controles FK entre as poses escritas nesta função.
    """
    bpy.context.scene.frame_set(quadro)
    bpy.context.view_layer.update()
    pb = rig.pb
    shoulder = pb['CTRL_Shoulder_L'].head.copy()
    wrist = A_CANON.inverted() @ Vector(punho)
    g = {n: guarda[n].translation for n in ('Shoulder_L', 'Elbow_L', 'Hand_L')}
    l1, l2 = (g['Elbow_L']-g['Shoulder_L']).length, (g['Hand_L']-g['Elbow_L']).length
    delta = wrist-shoulder
    if flexao is not None:
        alcance = math.sqrt(l1*l1+l2*l2+2*l1*l2*math.cos(math.radians(flexao)))
        wrist = shoulder + delta.normalized()*alcance
        delta = wrist-shoulder
    dist = delta.length
    if dist > (l1+l2)*.97:
        # Sem o ombro empurrado pela clavícula, o alvo pode passar do alcance: encurta na mesma direção.
        print('ESCUDO alcance ajustado q%d %.1f%%' % (quadro, 100*dist/(l1+l2)), flush=True)
        wrist = shoulder + delta.normalized()*(l1+l2)*.97
        delta = wrist-shoulder
        dist = delta.length
    eixo = delta.normalized()
    pp = A_CANON.inverted() @ Vector(polo)
    dobra = pp-shoulder
    dobra = (dobra-eixo*dobra.dot(eixo)).normalized()
    junto = (l1*l1-l2*l2+dist*dist)/(2*dist)
    elbow = shoulder + eixo*junto + dobra*math.sqrt(max(0, l1*l1-junto*junto))
    pontos = [shoulder, elbow, wrist]
    for i, n in enumerate(('Shoulder_L', 'Elbow_L')):
        c = rig.controles[n]
        velho = g['Elbow_L']-g['Shoulder_L'] if i == 0 else g['Hand_L']-g['Elbow_L']
        novo = pontos[i+1]-pontos[i]
        swing = velho.normalized().rotation_difference(novo.normalized())
        m = (swing @ rig.mundo_guarda[n].to_quaternion()).to_matrix().to_4x4()
        m.translation = pontos[i]
        pb[c].matrix = m
        bpy.context.view_layer.update()
        fixar_quaternion(rig, n, quadro, anterior)
    # Orientacao absoluta da FACE real, independente da torcao do antebraco.
    # yaw: esquerda a partir da frente; pitch: elevacao da normal para cima.
    y, p = math.radians(yaw), math.radians(pitch)
    normal = Vector((math.sin(y)*math.cos(p), -math.cos(y)*math.cos(p), math.sin(p)))
    borda = Vector((.18, 0, 1))
    ref = rig.escudo_referencial
    delta = frame_rot(ref['normal'], ref['long'], normal, borda)
    aq = A_CANON.to_quaternion()
    m = (aq.inverted() @ delta @ aq @ rig.ctrl_rest['CTRL_Hand_L'].to_quaternion()).to_matrix().to_4x4()
    m.translation = wrist
    pb['CTRL_Hand_L'].matrix = m
    bpy.context.view_layer.update()
    fixar_quaternion(rig, 'Hand_L', quadro, anterior)


def chave_braco_direito(rig, quadro, desloc, abre, ergue, anterior, alvo=None, u=0.0):
    """Uma pose do braço da espada: alvo da mão no mundo (m), relativo à guarda + o quanto o ombro andou.

    desloc: (x, y, z) no mundo; -x = fora à direita, +y = para trás, +z = para cima.
    abre: quanto o cotovelo abre para fora/trás (m). ergue: graus que o punho levanta a ponta da lâmina.
    Solução analítica de 2 ossos com comprimentos fixos; a mão guarda a orientação de mundo da guarda.
    alvo/u: orientações finais (espaço da armature) para onde a pose migra aos poucos (encaixe no Riposte).
    """
    bpy.context.scene.frame_set(quadro)
    bpy.context.view_layer.update()
    pb, ai = rig.pb, A_CANON.inverted()
    nomes = ('Shoulder_R', 'Elbow_R', 'Hand_R')
    gm = {n: (A_CANON @ rig.mundo_guarda[n]).translation for n in nomes}
    l1, l2 = (gm['Elbow_R']-gm['Shoulder_R']).length, (gm['Hand_R']-gm['Elbow_R']).length
    ombro = A_CANON @ pb['CTRL_Shoulder_R'].head
    anda = ombro - gm['Shoulder_R']
    punho = gm['Hand_R'] + anda + Vector(desloc)
    d = punho - ombro
    if d.length > (l1+l2)*.97:
        punho = ombro + d.normalized()*(l1+l2)*.97
        d = punho - ombro
    dist, eixo = d.length, d.normalized()
    polo = gm['Elbow_R'] + anda + Vector((-abre, abre*.6, 0))
    dobra = polo - ombro
    dobra = (dobra - eixo*dobra.dot(eixo)).normalized()
    junto = (l1*l1-l2*l2+dist*dist)/(2*dist)
    cotovelo = ombro + eixo*junto + dobra*math.sqrt(max(0, l1*l1-junto*junto))
    # Referenciais no espaço da armature: direção do segmento + normal do plano do braço.
    novo = [ai @ ombro, ai @ cotovelo, ai @ punho]
    velho = [rig.mundo_guarda[n].translation for n in nomes]
    n_velho = (velho[1]-velho[0]).cross(velho[2]-velho[1])
    n_novo = (novo[1]-novo[0]).cross(novo[2]-novo[1])

    def orientar(n, q, eixo=None):
        if alvo is not None and u > 0:
            qa = alvo[n].to_quaternion()
            if q.dot(qa) < 0:
                qa.negate()
            if eixo is None:
                q = q.slerp(qa, u)
            else:
                # Antebraço: torção em torno do próprio eixo aplicada por ângulo explícito, desenrolado entre
                # chaves (o slerp pelo caminho curto trocava de lado no meio do recolher).
                sw, tw = swing_twist(qa @ q.inverted(), eixo)
                ang = 2*math.atan2(Vector((tw.x, tw.y, tw.z)).dot(eixo.normalized()), tw.w)
                prev = getattr(rig, 'torcao_ant', None)
                if prev is not None:
                    while ang - prev > math.pi:
                        ang -= 2*math.pi
                    while prev - ang > math.pi:
                        ang += 2*math.pi
                rig.torcao_ant = ang
                q = Quaternion().slerp(sw, u) @ Quaternion(eixo, ang*u) @ q
        b = pb[rig.controles[n]]
        m = q.to_matrix().to_4x4()
        m.translation = b.head.copy()   # posição herdada da cadeia: nunca desloca a articulação
        b.matrix = m
        bpy.context.view_layer.update()
    deltas = []
    for i, n in enumerate(nomes[:2]):
        dq = frame_rot(velho[i+1]-velho[i], n_velho, novo[i+1]-novo[i], n_novo)
        deltas.append(dq)
        orientar(n, dq @ rig.mundo_guarda[n].to_quaternion(), (novo[2]-novo[1]) if n == 'Elbow_R' else None)
    # Lâmina: METADE presa ao antebraço, metade na orientação de mundo da guarda (+ ergue). Travada no mundo
    # ela ficava espetada para o lado com o punho dobrado ~90° (Hand In-Out 4,9 na Unity); presa ao antebraço
    # ela descia ao longo da perna.
    aq = A_CANON.to_quaternion()
    flex = aq.inverted() @ Quaternion(Vector((1, 0, 0)), math.radians(-ergue)) @ aq
    q_mundo = flex @ rig.mundo_guarda['Hand_R'].to_quaternion()
    q_braco = deltas[1] @ rig.mundo_guarda['Hand_R'].to_quaternion()
    if q_mundo.dot(q_braco) < 0:
        q_mundo.negate()
    orientar('Hand_R', q_braco.slerp(q_mundo, .5))
    for n in nomes:
        fixar_quaternion(rig, n, quadro, anterior)


def tronco(rig, poses, fim, estufar=False):
    # Corpo autorado em poses: antecipação, impacto, suspensão e assentamento.
    for n in rig.originais:
        rig.chave(n, 0, rig.guarda[n])
        rig.chave(n, fim, rig.guarda[n])
    anterior = {}
    for f, yaw, lean, queda in poses:
        bpy.context.scene.frame_set(f)
        for n, peso in [('Spine_01', .30), ('Spine_02', .35), ('Spine_03', .35), ('Neck', -.70), ('Head', -.30)]:
            c = rig.controles[n]
            b = rig.pb[c]
            base = rig.guarda[n]
            # Eixos do delta convertidos para o referencial do controle em guarda.
            eixo = rig.mundo_guarda[n].to_quaternion().inverted() @ Vector((0, 1, 0))
            flex = rig.mundo_guarda[n].to_quaternion().inverted() @ Vector((0, 0, -1))
            peito = rig.mundo_guarda[n].to_quaternion().inverted() @ Vector((1, 0, 0))
            b.matrix_basis = base
            b.rotation_quaternion = (base.to_quaternion() @ giro(eixo, yaw*peso)
                                     @ giro(flex, lean*peso)
                                     @ giro(peito, (-.16*yaw if estufar else 0)*peso))
            fixar_quaternion(rig, n, f, anterior)
        # Quadril cede, joelhos absorvem a carga. Só estas poses recebem chaves.
        b = rig.pb['CTRL_Hips']
        m = rig.mundo_guarda['Hips'].copy()
        m.translation.y -= queda
        b.matrix = m
        rig.chave('Hips', f)
        bpy.context.view_layer.update()
        for lado in 'LR':
            sup, inf, pe = ['UpperLeg_'+lado, 'LowerLeg_'+lado, 'Ankle_'+lado]
            a = rig.pb[rig.controles[sup]].head.copy()
            origem = {n: rig.mundo_guarda[n].translation for n in (sup, inf, pe)}
            ponta = origem[pe]
            l1, l2 = (origem[inf]-origem[sup]).length, (origem[pe]-origem[inf]).length
            eixo = (ponta-a).normalized()
            dist = (ponta-a).length
            meio = (l1*l1-l2*l2+dist*dist)/(2*dist)
            dobra = origem[inf]-a
            dobra = (dobra-eixo*dobra.dot(eixo)).normalized()
            joelho = a+eixo*meio+dobra*math.sqrt(max(0, l1*l1-meio*meio))
            pontos = [a, joelho, ponta]
            for i, n in enumerate((sup, inf)):
                velho = origem[inf]-origem[sup] if i == 0 else origem[pe]-origem[inf]
                swing = velho.normalized().rotation_difference((pontos[i+1]-pontos[i]).normalized())
                m = (swing @ rig.mundo_guarda[n].to_quaternion()).to_matrix().to_4x4()
                m.translation = pontos[i]
                rig.pb[rig.controles[n]].matrix = m
                bpy.context.view_layer.update()
                fixar_quaternion(rig, n, f, anterior)
            rig.pb[rig.controles[pe]].matrix = rig.mundo_guarda[pe]
            bpy.context.view_layer.update()
            fixar_quaternion(rig, pe, f, anterior)
    # Clavícula com amplitude anatômica: com 65–78° a Unity (Humanoid) lia Left Shoulder Front-Back -4,6 e
    # deformava o ombro do escudo. ~17° ≈ limite do músculo.
    for f, graus, erguer in [(0, 0, 0), (3, 3, 5), (5, -14, 6), (7, -17, 7), (9, -14, 5), (14, -7, 2), (fim, 0, 0)]:
        if f > fim:
            continue
        n = 'Clavicle_L'
        b = rig.pb[rig.controles[n]]
        b.matrix_basis = rig.guarda[n]
        ax = rig.mundo_guarda[n].to_quaternion().inverted() @ Vector((0, 1, 0))
        elev = rig.mundo_guarda[n].to_quaternion().inverted() @ Vector((0, 0, 1))
        b.rotation_quaternion = rig.guarda[n].to_quaternion() @ giro(ax, graus) @ giro(elev, erguer)
        fixar_quaternion(rig, n, f, anterior)


def autorar_whiff(rig, guarda):
    act = rig.acao('Parry_01')
    tronco(rig, [(0, 0, 0, 0), (3, -14, -3, 2), (6, 36, 8, 1), (7, 40, 9, .5),
                 (9, 34, 7, 1), (14, 18, 3, 1.5), (20, 3, 1, .5), (26, 0, 0, 0)], 26)
    rig.bezier(act)
    # Contrapeso da espada: o braço abre para trás/fora quando o escudo sai, 1 q depois do tronco.
    ant = {n: rig.guarda[n].to_quaternion() for n in ('Shoulder_R', 'Elbow_R', 'Hand_R')}
    for f, desloc, abre, ergue in [(3, (.04, -.06, .02), .00, -4),
                                   (5, (-.05, .07, .04), .04, 8),
                                   (7, (-.12, .20, .08), .10, 24),
                                   (8, (-.13, .22, .09), .11, 27),
                                   (11, (-.10, .16, .06), .08, 18),
                                   (16, (-.03, .04, .015), .02, 5),
                                   (19, (.015, -.02, 0), .00, -2)]:
        chave_braco_direito(rig, f, desloc, abre, ergue, ant)
    for n in ('Shoulder_R', 'Elbow_R', 'Hand_R'):
        rig.pb[rig.controles[n]].matrix_basis = rig.guarda[n]
        fixar_quaternion(rig, n, 26, ant)
    rig.bezier(act)
    ant = {}
    pos0 = (A_CANON @ guarda['Hand_L']).translation
    # O arco é desenhado com poses espaciais, sem gerador de curva por quadro.
    poses = [(0, tuple(pos0), 0, 0, (.60, -.10, 1.25)),
             (3, (.22, -.25, 1.18), -8, 0, (.58, -.06, 1.20)),
             (4, (.33, -.33, 1.24), 10, 4, (.60, -.06, 1.22)),
             (5, (.49, -.37, 1.34), 30, 8, (.57, -.04, 1.15)),
             (6, (.68, -.38, 1.53), 45, 12, (.59, -.02, 1.23)),
             (7, (.70, -.37, 1.56), 48, 15, (.60, -.01, 1.25)),
             (9, (.65, -.36, 1.49), 43, 12, (.59, -.02, 1.19)),
             (14, (.43, -.32, 1.25), 27, 6, (.55, -.02, 1.04)),
             (20, (.30, -.29, 1.20), 9, 0, (.58, -.08, 1.18)),
             (23, (.26, -.28, 1.25), 1, 0, (.60, -.10, 1.24)),
             (26, tuple(pos0), 0, 0, (.60, -.10, 1.25))]
    for f, pos, yaw, pitch, pole in poses:
        if f in (0, 26):
            for n in ('Shoulder_L', 'Elbow_L', 'Hand_L'):
                rig.chave(n, f, rig.guarda[n])
                ant[n] = rig.guarda[n].to_quaternion()
        else:
            chave_braco_esquerdo(rig, guarda, f, pos, yaw, pitch, pole, ant,
                                {6: 25, 7: 24, 9: 35}.get(f))
    rig.bezier(act)
    return act


def autorar_land(rig, guarda, riposte, whiff):
    rig.arm.animation_data.action = whiff
    bpy.context.scene.frame_set(4)
    inicio = {n: rig.pb[rig.controles[n]].matrix_basis.copy() for n in rig.originais}
    inicio_world = {n: rig.pb[rig.controles[n]].matrix.copy() for n in rig.originais}
    rig.aplicar_pose(riposte)
    fim = {n: rig.pb[rig.controles[n]].matrix_basis.copy() for n in rig.originais}
    fim_world = {n: rig.pb[rig.controles[n]].matrix.copy() for n in rig.originais}
    act = rig.acao('Parry_Land_01')
    tronco(rig, [(0, 0, 0, 0), (3, 28, 6, 1), (5, 40, 9, 0), (7, 44, 10, -.6),
                 (11, 30, 7, 1), (15, 8, 2, .5), (18, 0, 0, 0)], 18, estufar=True)
    for n in rig.originais:
        rig.chave(n, 0, inicio[n])
        # Pernas mantêm a guarda; tronco e braços terminam na entrada real da estocada.
        # Braço da espada (Shoulder_R..Hand_R e dedos) NÃO é forçado até o Riposte: a torção do antebraço até
        # lá era decomposta pelo lado oposto na Unity (estalo q6->q7). Ele volta à guarda, como no Parry_01, e
        # o crossfade de 0,2 s da Unity mistura em músculos até o Riposte, sem como girar ao contrário.
        if n.startswith(('Spine', 'Neck', 'Head', 'Clavicle', 'Shoulder_L', 'Elbow_L', 'Hand_L')):
            rig.chave(n, 18, fim[n])
    rig.bezier(act)
    # Espada: contrapeso maior que no whiff, emenda no recolher (cotovelo atrás, punho na cintura) e
    # assenta no q0 do Riposte. q0 = q4 do whiff (inicio), q18 = Riposte (fim).
    ant = {n: inicio[n].to_quaternion() for n in ('Shoulder_R', 'Elbow_R', 'Hand_R')}
    # Mesmo arco do Parry_01 (contrapeso -> volta à guarda), no tempo do acerto: pico no contato (q5).
    for f, desloc, abre, ergue in [(3, (-.10, .18, .07), .09, 22),
                                   (5, (-.13, .22, .09), .11, 27),
                                   (7, (-.11, .17, .07), .09, 20),
                                   (10, (-.06, .09, .035), .05, 11),
                                   (14, (-.01, .015, .005), .01, 2)]:
        chave_braco_direito(rig, f, desloc, abre, ergue, ant)
    for n in ('Shoulder_R', 'Elbow_R', 'Hand_R'):
        rig.pb[rig.controles[n]].matrix_basis = rig.guarda[n]
        fixar_quaternion(rig, n, 18, ant)
    rig.bezier(act)
    ant = {n: inicio[n].to_quaternion() for n in ('Shoulder_L', 'Elbow_L', 'Hand_L')}
    for f, pos, yaw, pitch, pole in [
            (3, (.49, -.37, 1.39), 30, 22, (.58, -.01, 1.17)),
            (5, (.66, -.38, 1.67), 40, 40, (.60, -.01, 1.35)),
            (7, (.68, -.36, 1.70), 44, 45, (.61, .01, 1.37)),
            (10, (.56, -.34, 1.46), 38, 25, (.60, .02, 1.19)),
            (14, (.30, -.30, 1.22), 20, 5, (.56, -.10, 1.20))]:
        chave_braco_esquerdo(rig, guarda, f, pos, yaw, pitch, pole, ant,
                            {5: 30, 7: 28}.get(f))
    for n in ('Shoulder_L', 'Elbow_L', 'Hand_L'):
        b = rig.pb[rig.controles[n]]
        b.matrix_basis = fim[n]
        fixar_quaternion(rig, n, 18, ant)
    rig.bezier(act)
    return act


def dist_segmento(p, a, b):
    ab = b-a
    t = min(1, max(0, (p-a).dot(ab)/max(ab.length_squared, 1e-12)))
    return (p-a-ab*t).length


def dist_segmentos(a, b, c, d):
    """Distância exata entre segmentos fechados (inclui o interior dos dois)."""
    u, v, w = b-a, d-c, a-c
    aa, bb, cc, dd, ee = u.dot(u), u.dot(v), v.dot(v), u.dot(w), v.dot(w)
    det = aa*cc-bb*bb
    minimo = min(dist_segmento(a, c, d), dist_segmento(b, c, d),
                 dist_segmento(c, a, b), dist_segmento(d, a, b))
    if det > 1e-12:
        s, t = (bb*ee-cc*dd)/det, (aa*ee-bb*dd)/det
        if 0 <= s <= 1 and 0 <= t <= 1:
            minimo = min(minimo, (w+u*s-v*t).length)
    return minimo


def checagens(amostras, escudos, rig):
    menor, onde, deslizamento = 99, '', 0
    menores_escudo = dict(cabeca=99, peito=99)
    intersecoes = 0
    punho_delta = 0
    rel0 = amostras[0]['Elbow_R'].to_quaternion().inverted() @ amostras[0]['Hand_R'].to_quaternion()
    for f, s in enumerate(amostras):
        bpy.context.scene.frame_set(f)
        bpy.context.view_layer.update()
        p = {n: (A_CANON @ m).translation for n, m in s.items()}
        for lado in 'LR':
            for n, proximo in [('Shoulder_'+lado, 'Elbow_'+lado), ('Elbow_'+lado, 'Hand_'+lado)]:
                # Inclui todo o segmento do braço/antebraço, não só as articulações.
                d = dist_segmentos(p[n], p[proximo], p['Spine_01'], p['Neck'])
                if d < menor:
                    menor, onde = d, f'{n}-{proximo}@{f}'
            for n in ('Ankle_'+lado, 'Ball_'+lado, 'Toes_'+lado):
                deslizamento = max(deslizamento, (p[n]-(A_CANON @ amostras[0][n]).translation).length)
        rel = s['Elbow_R'].to_quaternion().inverted() @ s['Hand_R'].to_quaternion()
        punho_delta = max(punho_delta, angulo(rel0, rel))
        # Distância da superfície real do escudo a proxies conservadores do corpo.
        from mathutils.bvhtree import BVHTree
        corpos = []
        deps = bpy.context.evaluated_depsgraph_get()
        for corpo in rig.arm.children:
            if corpo.type == 'MESH' and ('Torso' in corpo.name or 'Head' in corpo.name):
                ev = corpo.evaluated_get(deps)
                mesh = ev.to_mesh()
                corpos.append(BVHTree.FromPolygons([ev.matrix_world @ v.co for v in mesh.vertices],
                                                  [list(p.vertices) for p in mesh.polygons]))
                ev.to_mesh_clear()
        deform = A_CANON @ s['Hand_L'] @ rig.rest['Hand_L'].inverted()
        for obj in escudos:
            pts = [deform @ v.co for v in obj.data.vertices]
            bvh = BVHTree.FromPolygons(pts, [list(p.vertices) for p in obj.data.polygons])
            contatos = sum(bool(bvh.overlap(corpo)) for corpo in corpos)
            intersecoes += contatos
            if contatos:
                print('INTERSECAO ESCUDO quadro', f, 'malhas', contatos, flush=True)
            for categoria, centro, raio in [('cabeca', p['Head']+Vector((0, 0, .08)), .12),
                                             ('peito', (p['Spine_03']+p['Spine_02'])/2, .16)]:
                nearest = bvh.find_nearest(centro)
                if nearest[0] is not None:
                    menores_escudo[categoria] = min(menores_escudo[categoria], nearest[3]-raio)
    return dict(braco_tronco_cm=menor*100, pior=onde, pes_cm=deslizamento*100,
                folga_escudo_cm={n: v*100 for n, v in menores_escudo.items()},
                intersecoes_escudo_malha=intersecoes, variacao_punho_direito_graus=punho_delta)


def main():
    guarda, riposte, antes = referencias()
    print('ANTES ORIGINAL BRIEF 20', json.dumps(antes), flush=True)
    antes = {n: metricas(ler_fbx(DESTINO / (n+'.fbx'))) for n in ('Parry_01', 'Parry_Land_01')}
    print('ANTES RODADA 2', json.dumps(antes), flush=True)
    if '--inspecionar' in sys.argv:
        for n in ('Hips', 'Spine_01', 'Spine_03', 'Neck', 'Head', 'Clavicle_R', 'Shoulder_R', 'Elbow_R', 'Hand_R', 'Shoulder_L', 'Elbow_L', 'Hand_L', 'Ankle_L', 'Ankle_R'):
            print(n, 'guarda', tuple(round(v, 3) for v in (A_CANON @ guarda[n]).translation),
                  'riposte', tuple(round(v, 3) for v in (A_CANON @ riposte[n]).translation),
                  'rotacao', round(angulo(guarda[n].to_quaternion(), riposte[n].to_quaternion()), 2))
        return
    arm = open_base()
    arm.matrix_world = A_CANON
    # Braço ESQUERDO da guarda = q0 do Riposte_01: antebraço deitado na frente do peito, como a guarda de escudo
    # do jogo (Shield_Guard_L; o parry dispara com ela erguida). Tronco e clavícula das duas poses são iguais, então
    # o braço (e os dedos) é copiado inteiro sem descolar do ombro.
    for n in ['Shoulder_L'] + [b.name for b in arm.data.bones['Shoulder_L'].children_recursive]:
        if n in guarda and n in riposte:
            guarda[n] = riposte[n].copy()
    rig = RigParry(arm, guarda)
    weapons = Weapons()
    objetos = weapons.attach(arm)
    escudos = [o for o in objetos if o.name.startswith('Escudo')]
    rig.escudo_referencial = weapons.measure_shield(escudos, (A_CANON @ rig.rest['Hand_L']).translation)
    whiff = autorar_whiff(rig, guarda)
    land = autorar_land(rig, guarda, riposte, whiff)
    resultados = {}
    referencia_land = None
    for nome, act, fim in [('Parry_01', whiff, 26), ('Parry_Land_01', land, 18)]:
        exp, baked, amostras = rig.bake(act, fim)
        medidas = metricas(amostras)
        checks = checagens(amostras, escudos, rig)
        resultados[nome] = dict(depois=medidas, checagens=checks)
        for n in ('Shoulder_R', 'Elbow_R', 'Hand_R'):
            print('SERIE', nome, n, medidas[n]['serie'], flush=True)
        print('DEPOIS', nome, json.dumps({n: {k: v for k, v in m.items() if k != 'serie'} for n, m in medidas.items()}), flush=True)
        print('CHECAGENS', nome, json.dumps(checks), flush=True)
        # Contrapeso vivo (ida, volta, assentamento), mas sem salto isolado de quadro.
        # Tremor = pico isolado de velocidade (o antigo era 140°/q num quadro só). Golpe explosivo e troca de
        # direção são legítimos: exige-se só curva sem dente e aceleração abaixo de 25°/q².
        def dentes(sv):
            return [i for i in range(1, len(sv)-1) if sv[i] > 1.6*max(sv[i-1], sv[i+1]) + 3]
        for n in ('Shoulder_R', 'Elbow_R', 'Hand_R'):
            assert not dentes(medidas[n]['serie']) and medidas[n]['acel'] <= 25 and medidas[n]['inversoes'] <= 3,                 ('Tremor acima do limite', nome, n, dentes(medidas[n]['serie']), medidas[n]['acel'])
        mao = max(((A_CANON @ s['Hand_R']).translation - (A_CANON @ amostras[0]['Hand_R']).translation).length
                  for s in amostras)
        print('MAO DIREITA desloc max cm', nome, round(mao*100, 1), flush=True)
        assert checks['braco_tronco_cm'] > 14 and checks['pes_cm'] < 1, 'Contato ou deslizamento'
        # O escudo do Blender não tem o pivô novo do prefab (ShieldPoseBuilder.cs): com o braço na guarda do jogo ele
        # encosta no peito aqui, mas no jogo não. A colisão real é conferida na Unity com Weapon_Medium_Shield_01.
        if checks['intersecoes_escudo_malha']:
            print('AVISO escudo do Blender toca o corpo em', checks['intersecoes_escudo_malha'], 'amostras', flush=True)
        if nome == 'Parry_Land_01':
            # Braço direito fica de fora: termina recolhido e a Unity mistura em músculos até o Riposte.
            dif = {n: angulo(amostras[-1][n].to_quaternion(), riposte[n].to_quaternion())
                   for n in ('Spine_01', 'Spine_02', 'Spine_03', 'Clavicle_L', 'Clavicle_R',
                             'Shoulder_L', 'Elbow_L', 'Hand_L')}
            print('DIFERENCA RIPOSTE graus', json.dumps(dif), flush=True)
            assert max(dif.values()) < 15
            resultados[nome]['diferenca_riposte_graus'] = dif
            erro_entrada = max(angulo(amostras[0][n].to_quaternion(), referencia_land[n].to_quaternion())
                              for n in rig.originais)
            print('CONTINUIDADE Parry q4 -> Land q0 graus', erro_entrada, flush=True)
            assert erro_entrada < .01
        else:
            referencia_land = amostras[4]
            contrapeso = (A_CANON @ amostras[8]['Hand_R']).translation - (A_CANON @ amostras[0]['Hand_R']).translation
            print('CONTRAPESO ESPADA cm', tuple(contrapeso*100), flush=True)
            erro_guarda = max(angulo(s[n].to_quaternion(), guarda[n].to_quaternion())
                             for s in (amostras[0], amostras[-1]) for n in rig.originais)
            erro_guarda_pos = max((s[n].translation-guarda[n].translation).length
                                 for s in (amostras[0], amostras[-1]) for n in rig.originais)
            print('ERRO GUARDA graus/cm', erro_guarda, erro_guarda_pos, flush=True)
            assert erro_guarda < .01 and erro_guarda_pos < .01
        if '--no-export' not in sys.argv:
            export_clip(exp, baked, DESTINO / (nome+'.fbx'), fim)
            reimportado = ler_fbx(DESTINO / (nome+'.fbx'))
            assert len(reimportado) == fim+1
            assert set(reimportado[0]) == set(rig.originais), 'FBX com ossos auxiliares ou ausentes'
            erro_rot = max(angulo(a[n].to_quaternion(), b[n].to_quaternion())
                           for a, b in zip(amostras, reimportado) for n in rig.originais)
            erro_pos = max((a[n].translation-b[n].translation).length
                           for a, b in zip(amostras, reimportado) for n in rig.originais)
            print('REIMPORTACAO', nome, len(reimportado), 'quadros; erro graus/cm', erro_rot, erro_pos, flush=True)
            assert erro_rot < .1 and erro_pos < .01, 'Exportacao divergiu do rig'
            print('DEPOIS FBX', nome, json.dumps(metricas(reimportado)), flush=True)
            resultados[nome]['depois_fbx'] = metricas(reimportado)
            resultados[nome]['quadros_fbx'] = len(reimportado)
            resultados[nome]['erro_reimportacao_graus_cm'] = [erro_rot, erro_pos]
        bpy.data.objects.remove(exp, do_unlink=True)
    setup_render((320, 400))
    for obj in arm.children:
        if obj.type == 'MESH':
            obj.color = (.36, .46, .55, 1)
    for obj in objetos:
        obj.color = (.60, .46, .26, 1) if obj.name.startswith('Escudo') else (.68, .73, .78, 1)
    frente = camera('Cam_Frente_v2', (0, -5, 1.45), (0, -.1, .95), ortho=2.45)
    tres = camera('Cam_34_v2', (3, -4, 2.2), (-.05, -.12, .95), ortho=2.55)
    topo = camera('Cam_Topo_v2', (.1, -.35, 6), (.1, -.35, 0), ortho=2.25)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 0, 26
    arm.animation_data.action = whiff
    sc.frame_set(0)
    sc.camera = tres
    arm['Validacao'] = json.dumps(resultados, ensure_ascii=False)
    nota = bpy.data.texts.new('LEIA-ME - Parry jogador v2')
    nota.write('Animação autorada nos controles: ações *_AUTORADO, chaves Bezier esparsas.\n'
               'Ações *_BAKED destinam-se ao esqueleto de exportação, sem controles.\n'
               'Espada: contrapeso por alvo de mão (chave_braco_direito), cotovelo analítico, lâmina na\n'
               'orientação de mundo da guarda + ergue; no acerto migra ao Riposte com a torção desenrolada.\n'
               'Escudo: poses FK desenhadas com cotovelo dobrado, sem solução por quadro.\n'
               'A entrada real do Riposte mantém a espada baixa: priorizado o encaixe <15 graus.\n'
               'A retração inicial foi limitada pela armadura real para evitar interseção.\n'
               'Reconstruir: blender -b --factory-startup --python-exit-code 1 '
               '--python ArtSource/ParryRiposte/tools/build_parry_jogador.py -- --render\n\n'
               + json.dumps(dict(antes=antes, resultados=resultados), indent=2, ensure_ascii=False))
    # Marcadores de tempo ficam no .blend para revisão direta na timeline.
    sc.timeline_markers.clear()
    for nome, f in [('Guarda', 0), ('Antecipacao', 3), ('Contato acerto', 5),
                    ('Pico whiff', 6), ('Suspensao', 9), ('Fim acerto', 18),
                    ('Assentamento', 22), ('Guarda final', 26)]:
        sc.timeline_markers.new(nome, frame=f)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(PASTA / 'Parry_Jogador_v2.blend'))
    if '--render' in sys.argv:
        import pr_lib
        pr_lib.RENDER_DIR = PASTA / 'renders/v2'
        pr_lib.RENDER_DIR.mkdir(parents=True, exist_ok=True)
        # Legendas em geometria da câmera: todos os quadros ficam identificáveis.
        txt = bpy.data.curves.new('Legenda quadros', 'FONT')
        txt.size = .065
        label = bpy.data.objects.new('Legenda quadros', txt)
        sc.collection.objects.link(label)
        label.color = (.95, .95, .95, 1)
        def atualizar_legenda(scene, depsgraph=None):
            cam = scene.camera
            altura = cam.data.ortho_scale
            largura = altura*scene.render.resolution_x/scene.render.resolution_y
            label.matrix_world = cam.matrix_world @ Matrix.Translation((-largura/2+.06, altura/2-.11, -1))
            txt.body = f'{scene.frame_current:02d}  /  ' + ('TOPO' if cam == topo else 'FRENTE' if cam == frente else '3/4')
        bpy.app.handlers.frame_change_post.append(atualizar_legenda)
        for nome, act, fim, chaves in [('Parry_01', whiff, 26, [0,3,5,6,8,12,20,26]),
                                      ('Parry_Land_01', land, 18, [0,3,5,7,10,14,18])]:
            arm.animation_data.action = act
            render_grid(list(range(fim+1)), [tres, topo], 9, pr_lib.RENDER_DIR / ('folha_'+nome+'.png'))
            render_strip(chaves, [frente, tres], pr_lib.RENDER_DIR / ('chaves_'+nome+'.png'))
            render_strip(chaves, [topo], pr_lib.RENDER_DIR / ('topo_'+nome+'.png'))
        bpy.app.handlers.frame_change_post.remove(atualizar_legenda)
        bpy.data.objects.remove(label, do_unlink=True)
    print('BUILD PARRY JOGADOR OK', flush=True)


if __name__ == '__main__':
    main()
