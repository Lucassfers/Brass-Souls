"""Rig autorável Synty: controles orientados, helpers H_ e bake deform.

Estrutura adaptada da Caldeira, sem executar ou modificar seus arquivos.
Braços permitem FK independente do peito; IK esquerdo com polo e Locked Track.
"""
import math
import bpy
from mathutils import Matrix, Vector


class RigParry:
    def __init__(self, arm, guarda):
        self.arm = arm
        self.originais = [b.name for b in arm.data.bones]
        self.rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}
        self.controles = {n: 'CTRL_' + n for n in self.originais}
        bpy.context.view_layer.objects.active = arm
        arm.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        eb = arm.data.edit_bones
        preferidos = dict(Root='Hips', Hips='Spine_01', Spine_01='Spine_02', Spine_02='Spine_03',
                          Spine_03='Neck', Neck='Head', Head='Head_Attachment')
        for lado in 'LR':
            preferidos.update({f'Shoulder_{lado}': f'Elbow_{lado}', f'Elbow_{lado}': f'Hand_{lado}',
                              f'Hand_{lado}': 'Finger_01' + (' 1' if lado == 'R' else ''),
                              f'Clavicle_{lado}': f'Shoulder_{lado}'})
        for n in self.originais:
            original = eb[n]
            c = eb.new(self.controles[n])
            c.head = original.head
            filho = preferidos.get(n)
            c.tail = eb[filho].head if filho and filho in eb else c.head + Vector((0, 6, 0))
            if (c.tail-c.head).length < .1:
                c.tail = c.head + Vector((0, 6, 0))
            eixo = (c.tail-c.head).normalized()
            c.align_roll(Vector((0, 0, 1)) if abs(eixo.z) < .9 else Vector((0, 1, 0)))
            c.use_deform = False
        for n in self.originais:
            c = eb[self.controles[n]]
            p = eb[n].parent
            if p:
                c.parent = eb[self.controles[p.name]]
            # Os controles do braço direito preservam orientação no espaço do personagem.
            # A posição continua herdando a cadeia: nenhuma translação rompe articulações.
            if n in ('Shoulder_R', 'Elbow_R', 'Hand_R'):
                c.use_inherit_rotation = False
            h = eb.new('H_' + n)
            h.head, h.tail, h.roll = eb[n].head.copy(), eb[n].tail.copy(), eb[n].roll
            h.parent = c
            h.use_deform = False
        for nome, pos in [('IK_Mao_L', eb['Hand_L'].head.copy()),
                          ('Polo_Cotovelo_L', eb['Elbow_L'].head + Vector((0, 0, -35)))]:
            c = eb.new(nome)
            c.head, c.tail = pos, pos + Vector((0, 8, 0))
            c.use_deform = False
        # Alvo de torção preso à mão, como no rig aprovado da Caldeira.
        c = eb.new('MCH_Torcao_Elbow_L')
        c.head = eb['Elbow_L'].head + eb['CTRL_Elbow_L'].z_axis * 15
        c.tail = c.head + Vector((0, 5, 0))
        c.parent = eb['IK_Mao_L']
        c.use_deform = False
        bpy.ops.object.mode_set(mode='OBJECT')
        self.pb = arm.pose.bones
        self.ctrl_rest = {b.name: b.matrix_local.copy() for b in arm.data.bones}
        for b in self.pb:
            b.rotation_mode = 'QUATERNION'
            b.matrix_basis = Matrix.Identity(4)
        for n in self.originais:
            c = self.pb[n].constraints.new('COPY_TRANSFORMS')
            c.name = 'Segue controle'
            c.target, c.subtarget = arm, 'H_' + n
        self.ik = self.pb['CTRL_Elbow_L'].constraints.new('IK')
        self.ik.name = 'IK escudo'
        self.ik.target, self.ik.subtarget = arm, 'IK_Mao_L'
        self.ik.pole_target, self.ik.pole_subtarget = arm, 'Polo_Cotovelo_L'
        self.ik.chain_count = 2
        self.ik.use_stretch = False
        self.ik.influence = 0
        self.torcao = self.pb['CTRL_Elbow_L'].constraints.new('LOCKED_TRACK')
        self.torcao.target, self.torcao.subtarget = arm, 'MCH_Torcao_Elbow_L'
        self.torcao.lock_axis, self.torcao.track_axis = 'LOCK_Y', 'TRACK_Z'
        self.torcao.influence = 0
        self.aplicar_pose(guarda)
        self.guarda = {n: self.pb[c].matrix_basis.copy() for n, c in self.controles.items()}
        self.mundo_guarda = {n: self.pb[c].matrix.copy() for n, c in self.controles.items()}
        arm.show_in_front = True
        arm.data.display_type = 'BBONE'
        for label, nomes in [('Controles', list(self.controles.values()) + ['IK_Mao_L', 'Polo_Cotovelo_L']),
                             ('Deformacao', self.originais),
                             ('Mecanismo', ['H_' + n for n in self.originais] + ['MCH_Torcao_Elbow_L'])]:
            col = arm.data.collections.new(label)
            for n in nomes:
                col.assign(arm.data.bones[n])
            col.is_visible = label == 'Controles'
        arm['Instrucoes'] = 'Acoes AUTORADO: editar controles. BAKED: somente exportacao. Curvas Bezier esparsas.'

    def aplicar_pose(self, pose):
        for _ in range(2):
            for n, c in self.controles.items():
                self.pb[c].matrix = pose[n] @ self.rest[n].inverted() @ self.ctrl_rest[c]
                bpy.context.view_layer.update()

    def acao(self, nome):
        self.arm.animation_data_create()
        act = bpy.data.actions.new(nome + '_AUTORADO')
        act.use_fake_user = True
        self.arm.animation_data.action = act
        for n, c in self.controles.items():
            self.pb[c].matrix_basis = self.guarda[n]
        return act

    def chave(self, n, quadro, matriz=None):
        b = self.pb[self.controles.get(n, n)]
        if matriz is not None:
            b.matrix_basis = matriz
        for canal in ('location', 'rotation_quaternion', 'scale'):
            b.keyframe_insert(canal, frame=quadro, group=b.name)

    def bezier(self, act, linear_tempo=()):
        for fc in act.layers[0].strips[0].channelbag(act.slots[0]).fcurves:
            ks = fc.keyframe_points
            for k in ks:
                k.interpolation = 'BEZIER'
                k.handle_left_type = k.handle_right_type = 'AUTO_CLAMPED'
            # A rotação grande da transição precisa velocidade contínua nas pontas.
            if any('"CTRL_' + n + '"' in fc.data_path for n in linear_tempo):
                for i, k in enumerate(ks):
                    k.handle_left_type = k.handle_right_type = 'FREE'
                    prev, nxt = ks[max(0, i-1)], ks[min(len(ks)-1, i+1)]
                    slope = (nxt.co.y-prev.co.y) / max(.001, nxt.co.x-prev.co.x)
                    dl = (k.co.x-prev.co.x)/3 if i else (nxt.co.x-k.co.x)/3
                    dr = (nxt.co.x-k.co.x)/3 if i < len(ks)-1 else dl
                    k.handle_left = (k.co.x-dl, k.co.y-slope*dl)
                    k.handle_right = (k.co.x+dr, k.co.y+slope*dr)
            fc.update()

    def bake(self, act, fim):
        self.arm.animation_data.action = act
        amostras = []
        for f in range(fim+1):
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            amostras.append({n: self.pb[n].matrix.copy() for n in self.originais})
        # Exportação usa cópia sem controles: não vaza nenhum helper no FBX.
        exp = self.arm.copy()
        exp.data = self.arm.data.copy()
        bpy.context.scene.collection.objects.link(exp)
        exp.animation_data_clear()
        for b in exp.pose.bones:
            for c in list(b.constraints):
                b.constraints.remove(c)
        bpy.context.view_layer.objects.active = exp
        bpy.ops.object.mode_set(mode='EDIT')
        for b in list(exp.data.edit_bones):
            if b.name not in self.originais:
                exp.data.edit_bones.remove(b)
        bpy.ops.object.mode_set(mode='OBJECT')
        exp.animation_data_create()
        baked = bpy.data.actions.new(act.name.replace('_AUTORADO', '_BAKED'))
        baked.use_fake_user = True
        exp.animation_data.action = baked
        anterior = {}
        for f, pose in enumerate(amostras):
            bpy.context.scene.frame_set(f)
            for _ in range(2):
                for n in self.originais:
                    exp.pose.bones[n].matrix = pose[n]
                    bpy.context.view_layer.update()
            for b in exp.pose.bones:
                q = b.rotation_quaternion.copy()
                if b.name in anterior and q.dot(anterior[b.name]) < 0:
                    q.negate()
                b.rotation_quaternion = q
                anterior[b.name] = q.copy()
                for canal in ('location', 'rotation_quaternion', 'scale'):
                    b.keyframe_insert(canal, frame=f, group=b.name)
        return exp, baked, amostras
