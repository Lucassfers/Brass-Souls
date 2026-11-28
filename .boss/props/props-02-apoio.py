import ast, math
from pathlib import Path
from mathutils import Euler, Vector

root = Path(__file__).resolve().parents[2]
source = (root / 'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py').read_text(encoding='utf-8')
tree = ast.parse(source)
functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ('face_pt', 'face_size', 'door_at')]
objects = []
class Box:
    def __init__(self, size, loc, mat):
        self.size, self.location, self.material = size, Vector(loc), mat
        self.rotation_euler = (0, 0, 0)
    def __setitem__(self, key, value): pass
def box(size, loc, mat):
    obj = Box(size, loc, mat); objects.append(obj); return obj
ns = {'math': math, 'RUIN': True, 'box': box, '_open': lambda *a: None,
      'cyl': lambda *a, **kw: None, 'cutter_box': lambda *a: None}
exec(compile(ast.Module(body=functions, type_ignores=[]), '<helpers>', 'exec'), ns)
for face, hw, hd, u, width, height in [('F', 3.25, 3.5, 0, 1.3, 2.7), ('L', 2.5, 3, 1.5, 1, 2.2), ('R', 3, 3, 1.6, 1, 2.2), ('B', 3.25, 3.5, 0, 1.3, 2.7)]:
    objects.clear(); ns['door_at'](face, hw, hd, u, width, height)
    door = next(o for o in objects if o.material == 'Porta')
    rot = Euler(door.rotation_euler).to_matrix()
    points = [door.location + rot @ Vector((x*door.size[0]/2, y*door.size[1]/2, z*door.size[2]/2)) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    origin = Vector(ns['face_pt'](face, hw, hd, 0, 0, 0))
    normal = Vector(ns['face_pt'](face, hw, hd, 0, 0, 1)) - origin
    depth = [(p-origin).dot(normal) for p in points]
    zs = [p.z for p in points]
    assert min(depth) >= .05 - 1e-5 and abs(min(zs)+.03) < 1e-5 and max(zs) <= .25
    inner = [p for p in points if abs(p.z-.12)<1e-5]
    supported = [p for p in inner if .02 <= (p-origin).dot(normal) <= .5 and (abs(p.x-u) <= (width+.8)/2 if face in 'FB' else abs(p.y-(-u if face == 'L' else u)) <= (width+.8)/2)]
    assert supported, (face, inner)
    print(face, 'z=', round(min(zs),5), round(max(zs),5), 'min_normal=', round(min(depth),5), 'apoio=', [(round((p-origin).dot(normal), 5), round(p.z,5)) for p in supported], flush=True)
