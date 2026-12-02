"""Differential primitive-call/RNG check for every original house() call, both states."""
import ast, hashlib, json, math, random
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace

here=Path(__file__).resolve().parent
before=(here/'gerar_vilarejo_antes.py').read_text(encoding='utf-8')
after=(here.parent.parent/'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py').read_text(encoding='utf-8')
names={'house','walls_hollow','house_face','omit_solid_wall_faces','face_pt','face_size'}
calls=[n for n in ast.walk(ast.parse(before)) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='house']

def capture(source,call,ruin):
    trace=[]
    env={'random':random.Random(7),'RUIN':ruin,'CUR':[],'HOUSE_FP':[],
         'contextmanager':contextmanager,'math':math,'FACE_ROT':{'F':0,'B':180,'L':-90,'R':90}}
    def primitive(name):
        def run(*args,**kwargs):
            trace.append((name,args,kwargs))
            material=args[2] if name=='box' else (args[3] if name=='cyl' else None)
            if material=='Madeira' and ruin and env['random'].random()<.35:
                material='MadeiraQueimada'
            obj=SimpleNamespace(data=SimpleNamespace(materials=[material] if material else []))
            env['CUR'].append(obj)
            return obj
        return run
    for name in ('box','cyl','gable_wall','gable_roof','window','door_at','base_plants','veg'):
        env[name]=primitive(name)
    module=ast.parse(source)
    module.body=[n for n in module.body if isinstance(n,ast.FunctionDef) and n.name in names]
    exec(compile(module,'house_defaults','exec'),env)
    args=[ast.literal_eval(n) for n in call.args]
    kwargs={n.arg:ast.literal_eval(n.value) for n in call.keywords}
    env['house'](*args,**kwargs)
    return trace,repr(env['random'].getstate())

report=[]
for call in calls:
    for ruin in (False,True):
        a,b=capture(before,call,ruin),capture(after,call,ruin)
        assert a==b,(call.lineno,ruin)
        report.append({'original_line':call.lineno,'ruin':ruin,'primitive_calls':len(a[0]),
                       'identical':True,'rng_sha256':hashlib.sha256(a[1].encode()).hexdigest()})
(here/'padrao_deterministico.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('DEFAULT_HOUSE_IDENTICAL',len(report),'cases (primitive calls and RNG)')
