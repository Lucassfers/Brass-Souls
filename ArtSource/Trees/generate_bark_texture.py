"""Generate painted toroidal bark and +Y normals using Python, NumPy and Pillow.

Run: python -B ArtSource/Trees/generate_bark_texture.py
UV tiling is measured from build_genshin_tree.py without importing Blender.
"""
from pathlib import Path
import ast
import json
import math
import random
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'ArtSource/Pincel'))
from pincel import Canvas, family, lavender, scatter, calibrated_normal
import numpy as np
from PIL import Image

OUT = ROOT/'Assets/Art/Environment/Trees'
REVIEW = ROOT/'.boss/pincel'


def trunk_tiling():
    """v advances 1/3 per ring: a UV unit spans three mean ring intervals."""
    tree = ast.parse((ROOT/'ArtSource/Trees/build_genshin_tree.py').read_text(encoding='utf-8'))
    specs = next(n.value for n in tree.body if isinstance(n,ast.Assign)
                 and any(isinstance(t,ast.Name) and t.id == 'TREES' for t in n.targets))
    build = next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name == 'build_trunk')
    levels_node = next(n.value for n in build.body if isinstance(n,ast.Assign)
                       and any(isinstance(t,ast.Name) and t.id == 'levels' for t in n.targets))
    spacings = {}
    for key, call in zip(specs.keys,specs.values):
        cfg = {kw.arg:ast.literal_eval(kw.value) for kw in call.keywords}
        height = cfg['trunk_height']
        levels = eval(compile(ast.Expression(levels_node), '<trunk-levels>', 'eval'),
                      {'__builtins__':{}}, {'height':height})
        t = np.array(levels)/height
        sign = -1 if cfg['seed']%2 else 1
        points = np.column_stack((sign*(.20*np.sin(t*2.9)+.10*t), .10*np.sin(t*4), levels))
        points[1,:2] = points[0,:2]
        spacing = np.linalg.norm(np.diff(points,axis=0),axis=1)
        spacings[ast.literal_eval(key)] = dict(levels_m=levels, mean_vertical_m=float(np.diff(levels).mean()),
                                              mean_ring_spacing_m=float(spacing.mean()))
    mean = np.mean([s['mean_ring_spacing_m'] for s in spacings.values()])
    return {'x':math.pi*.5/.8, 'y':float(3*mean/.8)}, spacings


def generate():
    palette = family((107,71,46), value_step=.044)
    rng = random.Random('Arvore_Casca')
    canvas = Canvas(256,.8,(107,71,46),seed='Arvore_Casca',palette=palette)
    canvas.paint(scatter(rng,.8,palette,3,2.4,90,3,(.15,.4),(.02,.05),cross_frac=0))
    cracks = scatter(rng,.8,palette,0,.4,90,3,(.15,.4),(.003,.008),cross_frac=0)
    color = lavender(palette[0],.2)
    cracks = [s._replace(color=color) for s in cracks]
    # Exactly the same fissure strokes in a parallel height canvas.
    fissures = Canvas(256,.8,(0,0,0),seed='Arvore_Casca:fendas')
    fissures.paint(cracks)
    canvas.paint(cracks)
    height = canvas.height() - 2*fissures.height()
    sys.path.insert(0,str(ROOT/'Assets/Art/Models/Vilarejo/Fonte~'))
    from gerar_texturas_vila import calibrate, periodic_origin, to_image, normal_sheet
    raw = np.asarray(canvas.image(),float)
    target = np.array((107,71,46))
    factor = 12.5/(raw @ np.array((.2126,.7152,.0722))).std()
    im = calibrate(to_image(target+(raw-raw.mean(axis=(0,1)))*factor),target)
    im,height = periodic_origin(im,height)
    a = np.asarray(im,float)
    y = a @ np.array((.2126,.7152,.0722))
    assert 9 <= y.std() <= 16, y.std()
    assert im.size == (256,256) and im.mode == 'RGB'
    assert np.max(np.abs(a.mean(axis=(0,1))-target)) < 1
    for axis in (0,1):
        assert np.abs(np.take(a,0,axis)-np.take(a,-1,axis)).mean() <= 1.5*np.abs(np.diff(a,axis=axis)).mean()
    normal,strength,slope = calibrated_normal(height,(.10,.25))
    OUT.mkdir(parents=True,exist_ok=True)
    REVIEW.mkdir(parents=True,exist_ok=True)
    im.save(OUT/'Arvore_Casca.png')
    normal.save(OUT/'Arvore_Casca_Normal.png')
    tiling,spacings = trunk_tiling()
    (REVIEW/'casca_tiling.json').write_text(json.dumps(tiling,indent=2),encoding='utf-8')
    stats = dict(variants=spacings,normal_strength=strength,normal_abs_xy=slope,desvio_Y=float(y.std()),
                 formula='x = pi * 0.5 / 0.8; y = 3 * mean(3D ring intervals, A/B/C) / 0.8')
    (ROOT/'.boss/tex/casca_validacao.json').write_text(json.dumps(stats,indent=2),encoding='utf-8')
    normal_sheet()
    print('CASCA OK:', json.dumps(stats), 'tiling:',tiling)


if __name__ == '__main__':
    generate()
