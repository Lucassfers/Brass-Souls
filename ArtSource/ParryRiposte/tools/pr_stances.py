"""Poses compartilhadas entre os clipes (para os inícios/fins casarem exatamente)."""
from pr_lib import V


def stunned(ank):
    """Inimigo atordoado (fim do Parried_01 = quadro 0 do Riposted_01): curvado, braços caídos, cabeça baixa."""
    return dict(
        hips=V(0, 0.05, 0.80), pel=(0, 14, 0), spine=(0, 24, 0), neck=(0, -10, 0),
        clavL=(-2, 5), clavR=(-2, 5),
        armR=dict(grip=V(-0.27, -0.12, 0.74), blade=V(-0.15, -0.77, -0.62), edge=V(-1, 0, 0), pole=V(-0.4, 1, 0)),
        armL=dict(wrist=V(0.25, -0.10, 0.80), aim=V(0.05, -0.25, -1), back=V(1, 0, 0.1), pole=V(0.4, 1, 0)),
        footL=dict(pos=V(0.15, -0.05, ank), yaw=10, pitch=0, toe=0),
        footR=dict(pos=V(-0.16, 0.10, ank), yaw=-14, pitch=0, toe=0),
        gripR=1.0, gripL=0.35)


def guard(ank):
    """Guarda do jogador com espada e escudo (início do Riposte_01 e do Parry_01)."""
    return dict(
        hips=V(0, -0.02, 0.85), pel=(8, 4, 0), spine=(-8, 6, 0), neck=(0, -6, 0), clavL=(0, 5), clavR=(0, 0),
        armR=dict(grip=V(-0.30, -0.10, 0.90), blade=V(-0.15, -0.85, -0.45), edge=V(0, 0, 1), pole=V(-0.5, 0.8, -0.2)),
        armL=dict(grip=V(0.22, -0.30, 1.05), normal=V(0.25, -0.95, 0.1), long=V(0, 0, 1), pole=V(0.7, 0.5, -0.4)),
        footL=dict(pos=V(0.17, -0.10, ank), yaw=12, pitch=0, toe=0),
        footR=dict(pos=V(-0.20, 0.14, ank), yaw=-30, pitch=0, toe=0),
        gripL=0.9, gripR=1.0)
