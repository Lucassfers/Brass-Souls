"""Montagem de pose a partir de controles (dicionário de valores por quadro).

Controles (todos no espaço do personagem, metros/graus):
  hips: Vector posição do osso Hips | pel: (yaw, pitch, roll) da pelve
  spine: (yaw, pitch, roll) total distribuído em Spine_01..03 | neck: (yaw, pitch, roll) pescoço+cabeça
  clavL / clavR: (sobe, frente) em graus
  armR: dict(grip=Vector, blade=Vector, edge=Vector, pole=Vector)  -> mão da espada (pivot da arma)
  armL: dict(grip=Vector, normal=Vector, long=Vector, pole=Vector) -> mão do escudo
     ou dict(wrist=Vector, aim=Vector, back=Vector, pole=Vector)   -> mão livre
  footL / footR: dict(pos=Vector (tornozelo), yaw=graus, pitch=graus (+ = ponta para cima),
                      roll=graus, toe=graus (flexão dos dedos), pole=Vector opcional)
  gripL / gripR: 0..1 fechamento dos dedos
"""
import math
from mathutils import Vector, Quaternion
from pr_lib import (Rig, Track, rot, Rx, Ry, Rz, frame_rot, FWD, UP, LEFT)


class Kit:
    def __init__(self, rig, sword=None, shield=None):
        self.rig = rig
        self.sw = sword
        self.sh = shield

    # orientação da mão -------------------------------------------------
    def sword_q(self, blade, edge):
        return frame_rot(self.sw['axis'], self.sw['edge'], blade.normalized(), edge.normalized())

    def shield_q(self, normal, long):
        return frame_rot(self.sh['normal'], self.sh['long'], normal.normalized(), long.normalized())

    def free_q(self, side, aim, back):
        aim0 = Vector((1, 0, 0)) if side == 'L' else Vector((-1, 0, 0))
        return frame_rot(aim0, UP, aim.normalized(), back.normalized())

    def wrist_from_pivot(self, side, q, pivot_pos):
        h0 = self.rig.h0['Hand_' + side]
        o = self.sw['origin'] if side == 'R' else self.sh_pivot_origin
        return pivot_pos - q @ (o - h0)

    def tip(self, q, wrist):
        h0 = self.rig.h0['Hand_R']
        return wrist + q @ (self.sw['tip'] - h0)

    def pivot(self, q, wrist):
        h0 = self.rig.h0['Hand_R']
        return wrist + q @ (self.sw['origin'] - h0)

    # pose ---------------------------------------------------------------
    def build(self, c):
        rig = self.rig
        D = {}
        hips = c['hips']
        y, p, r = c.get('pel', (0, 0, 0))
        Dh = rot(y, p, r)
        D['Root'] = Quaternion()
        D['Hips'] = Dh
        sy, sp, sr = c.get('spine', (0, 0, 0))
        q = Dh
        for n, k in (('Spine_01', 0.30), ('Spine_02', 0.35), ('Spine_03', 0.35)):
            q = q @ rot(sy * k, sp * k, sr * k)
            D[n] = q
        ny, np_, nr = c.get('neck', (0, 0, 0))
        qn = q @ rot(ny * 0.4, np_ * 0.4, nr * 0.4)
        D['Neck'] = qn
        D['Head'] = qn @ rot(ny * 0.6, np_ * 0.6, nr * 0.6)
        for side, sgn in (('L', 1), ('R', -1)):
            up, fw = c.get('clav' + side, (0, 0))
            # sobe = gira em torno do eixo frente (sinal por lado); frente = gira em torno de Z
            D['Clavicle_' + side] = q @ Ry(-up * sgn) @ Rz(-fw * sgn)
        # camada de mocap (deltas de rotação no mundo, ver MocapDeltas) por cima da pose chaveada
        for n, dq in c.get('addq', {}).items():
            if n in D:
                D[n] = dq @ D[n]
        out = {}
        # braços
        aR = c.get('armR')
        if aR is not None:
            if 'grip' in aR:
                hq = self.sword_q(aR['blade'], aR['edge'])
                wrist = aR['grip'] - hq @ (self.sw['origin'] - rig.h0['Hand_R'])
            else:
                hq = self.free_q('R', aR['aim'], aR['back'])
                wrist = aR['wrist']
            E, W = rig.solve_arm(D, hips, 'R', wrist, aR['pole'], hq, twist_share=aR.get('twist', 1.0))
            out['wristR'] = W
            out['tip'] = W + hq @ (self.sw['tip'] - rig.h0['Hand_R']) if self.sw else None
            out['pivotR'] = W + hq @ (self.sw['origin'] - rig.h0['Hand_R']) if self.sw else None
            out['handqR'] = hq
        aL = c.get('armL')
        if aL is not None:
            if 'grip' in aL:
                hq = self.shield_q(aL['normal'], aL['long'])
                wrist = aL['grip'] - hq @ (self.sh['center'] - rig.h0['Hand_L'])
            else:
                hq = self.free_q('L', aL['aim'], aL['back'])
                wrist = aL['wrist']
            E, W = rig.solve_arm(D, hips, 'L', wrist, aL['pole'], hq, twist_share=aL.get('twist', 1.0),
                                 max_reach=aL.get('reach', 0.9995))
            out['wristL'] = W
            out['handqL'] = hq
            if self.sh:
                out['shield_center'] = W + hq @ (self.sh['center'] - rig.h0['Hand_L'])
                out['shield_normal'] = hq @ self.sh['normal']
        # pernas
        for side in ('L', 'R'):
            f = c.get('foot' + side)
            if f is None:
                continue
            fy, fp, fr = f.get('yaw', 0.0), f.get('pitch', 0.0), f.get('roll', 0.0)
            fq = Rz(fy) @ Rx(-fp) @ Ry(fr)
            ball = fq @ Rx(f.get('toe', 0.0))
            pole = f.get('pole')
            if pole is None:
                pole = Rz(fy) @ FWD + Vector((0.12 if side == 'L' else -0.12, 0, 0))
            rig.solve_leg(D, hips, side, f['pos'], pole, fq, ball)
        for side in ('L', 'R'):
            g = c.get('grip' + side)
            if g is not None and 'Hand_' + side in D:
                rig.fingers(D, side, g)
        return D, hips, out


def ground_ankle(rig, side, x, y, yaw=0.0, ground=0.0):
    """Tornozelo para um pé plano no chão (altura de repouso do tornozelo)."""
    return Vector((x, y, rig.h0['Ankle_' + side].z + ground))


def heel_up_ankle(rig, side, ball_xy, yaw, pitch_up_heel, ground=0.0):
    """Pé apoiado na bola (dedos) com o calcanhar levantado `pitch_up_heel` graus.
    Devolve (pos_tornozelo, pitch) para usar em foot{pos, pitch}."""
    h0 = rig.h0
    off = h0['Ankle_' + side] - h0['Ball_' + side]  # do apoio da bola ao tornozelo, em repouso
    fq = Rz(yaw) @ Rx(pitch_up_heel)
    ball = Vector((ball_xy[0], ball_xy[1], h0['Ball_' + side].z + ground))
    return ball + fq @ off, -pitch_up_heel


# ----------------------------------------------------------------------------- key clips
def _flatten(d, prefix=''):
    out = {}
    for k, v in d.items():
        p = prefix + k
        if isinstance(v, dict):
            out.update(_flatten(v, p + '.'))
        elif isinstance(v, (tuple, list)):
            out[p] = Vector(v)
        else:
            out[p] = v.copy() if hasattr(v, 'copy') else v
    return out


def _unflatten(flat):
    out = {}
    for p, v in flat.items():
        parts = p.split('.')
        cur = out
        for k in parts[:-1]:
            cur = cur.setdefault(k, {})
        cur[parts[-1]] = v
    return out


class KeyClip:
    """keys: lista de (quadro, dict de controles, ease opcional). Folhas ausentes herdam da chave anterior.
    ease da chave = curva do trecho que CHEGA nela ('smooth', 'lin', 'in', 'out', 'snap', 'step')."""

    def __init__(self, keys, default_ease='smooth'):
        flat_keys = []
        prev = {}
        for k in keys:
            f, d = k[0], k[1]
            ease = k[2] if len(k) > 2 else default_ease
            cur = dict(prev)
            cur.update(_flatten(d))
            flat_keys.append((f, cur, ease))
            prev = cur
        paths = set()
        for _, d, _ in flat_keys:
            paths.update(d.keys())
        self.tracks = {}
        for p in paths:
            ks = [(f, d[p], e) for f, d, e in flat_keys if p in d]
            self.tracks[p] = Track(ks, default_ease)
        self.first = flat_keys[0][0]
        self.last = flat_keys[-1][0]

    def at(self, f):
        return _unflatten({p: t(f) for p, t in self.tracks.items()})


def shifted(c, s):
    """Translada uma pose inteira (posições) por s."""
    c = dict(c)
    c['hips'] = c['hips'] + s
    for k in ('footL', 'footR'):
        if k in c:
            c[k] = dict(c[k]); c[k]['pos'] = c[k]['pos'] + s
    for k in ('armL', 'armR'):
        if k in c:
            c[k] = dict(c[k])
            for q in ('grip', 'wrist'):
                if q in c[k]:
                    c[k][q] = c[k][q] + s
    return c
