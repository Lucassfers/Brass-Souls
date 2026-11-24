# Revisão do despertar, sem salvar o .blend nem exportar animações.
# Uso: blender -b ArtSource/Orc/Orc_Boss_Intro.blend --python .boss/check_wake.py
# Acrescente -- --numbers para iterar somente as medidas, sem gerar os PNGs.
import bpy, json, math, os, sys, shutil, traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / 'ArtSource/Orc/tools'
OUT = ROOT / '.boss/renders'

def load(names):
    ns = {}
    for name in names:
        p = TOOLS / name
        exec(compile(p.read_text(encoding='utf-8'), str(p), 'exec'), ns)
    return ns

def report(name, value):
    print(name + ': ' + json.dumps(value, ensure_ascii=False), flush=True)

def main():
    ns = load(('orc_core.py', 'orc_anim.py', 'orc_check.py', 'orc_muscles.py', 'orc_fkfit.py'))
    rv = load(('orc_review.py',))
    end = ns['END']; pose = ns['pose_start']; frames = range(1, end+1)
    failures = []
    def require(ok, why):
        if not ok: failures.append(why)
    report('timeline', {'END': end, 'impacto': ns['STRIKES'],
        'batidas': [(n,a,b,b-a,round((b-a)/30,3)) for n,a,b in ns['WAKE_BEATS']]})
    require(170 <= end <= 200, 'END fora de 170–200')
    rep = ns['analyze'](pose, frames, ns['TRACKS'])
    report('analyze', rep)
    for k in ('reach_n','axe_pen_n','foot_pen_n','slide_n','elbow_jump_n'):
        require(rep[k] == 0, k)
    worst, ranges = ns['muscle_scan'](ns, pose, frames, lim=1.0)
    report('muscle_scan', {'worst_base_zero': worst, 'acima_1_base_zero': ranges})
    require(not ranges, 'Músculo previsto > 1')
    ns['reset_state']()
    samples = {}; lows = []; outside = []; pops = []; previous = None; pivot = []; contacts = []
    muscle_max = (0, 0, ''); muscle_outside_max = (0, 0, '')
    for fr in frames:
        q, loc, info = pose(fr)
        samples[fr] = (q,loc)
        if previous is not None:
            for n in q:
                # atan2 evita a perda de precisão de acos junto ao quatérnio identidade.
                dq = previous[n].rotation_difference(q[n])
                deg = math.degrees(2*math.atan2(math.sqrt(dq.x**2+dq.y**2+dq.z**2),abs(dq.w)))
                if deg > 22: pops.append((fr,n,round(deg,3)))
        previous = q
        for s in 'lr':
            D = info['D']
            ms = ns['muscles'](s,*ns['hand_anat'](D['hand.'+s],s),ns['arm_twist'](D['arm_stretch.'+s],s))
            for k,v in ms.items():
                limit = 1.0 if 65 <= fr <= 86 else 0.9
                muscle_max = max(muscle_max, (abs(v),fr,s+'_'+k))
                if not 65 <= fr <= 86:
                    muscle_outside_max = max(muscle_outside_max, (abs(v),fr,s+'_'+k))
                if abs(v) > limit: outside.append((fr,s+'_'+k,round(v,4)))
        if 18 <= fr <= 38:
            pivot.append((fr,(info['grip']+info['axe_G'] @ ns['POMMEL']-ns['Vector'](ns['PIVOT'])).length))
        if 71 <= fr <= 86:
            contacts.append((fr,info['axe_low'],tuple(info['grip'])))
        if fr % 2 == 1 or fr == end:
            rv['apply_pose'](ns,q,loc)
            lows.append((fr,rv['mesh_lowest']()))
    report('musculos_fora_limite', outside)
    report('musculos_maximos_sem_arredondar', {'geral':muscle_max, 'fora_golpe_impacto':muscle_outside_max,
        'escopo':'braços/punhos estimados por MUSCLE_FIT; frames base 1'})
    require(not outside, 'Músculos fora dos limites por fase')
    unexpected = [p for p in pops if not (66 <= p[0] <= 71 or 111 <= p[0] <= 116)]
    report('pops_todos', pops); report('pops_fora_explosoes', unexpected)
    require(not unexpected, 'Pops fora das explosões')
    report('mesh_lowest', {'minimo_m': min(lows,key=lambda x:x[1]), 'abaixo_menos_001': [x for x in lows if x[1]<-0.01]})
    require(min(x[1] for x in lows) >= -0.01, 'Malha abaixo de -0,01 m')
    report('pivot_18_38_max_cm', max(pivot,key=lambda x:x[1]))
    require(max(x[1] for x in pivot) <= 0.3, 'Ponta do cabo desliza mais de 0,3 cm no apoio')
    contact_height = max(abs(x[1]) for x in contacts)
    contact_drift = max((ns['Vector'](x[2])-ns['Vector'](contacts[0][2])).length for x in contacts)
    report('impacto_71_86_cm', {'altura_maxima':contact_height, 'deriva_pegada':contact_drift})
    require(contact_height <= 0.5 and contact_drift <= 0.5, 'Machado se move durante o hold de impacto')
    require(all(abs(ns['TRACKS']['axe_contact'](f)-1) < 1e-6 for f in range(71,87)), 'Contato desligado durante o impacto')
    ns['reset_state'](); qi,li,_ = ns['pose_idle'](1)
    def difference(a,b,la,lb):
        angles = []
        for n in a:
            dq = a[n].rotation_difference(b[n])
            angles.append(math.degrees(2*math.atan2(math.sqrt(dq.x**2+dq.y**2+dq.z**2),abs(dq.w))))
        return max(angles),(la-lb).length
    initial = difference(samples[1][0],qi,samples[1][1],li)
    final = difference(samples[end][0],ns['TARGET_Q'],samples[end][1]-ns['ROOT_SHIFT'],ns['TARGET_LOC'])
    report('bordas_graus_cm', {'inicio': initial, 'fim': final})
    require(initial[0]<0.01 and initial[1]<0.01 and final[0]<0.01 and final[1]<0.01, 'Bordas diferentes')
    if '--numbers' not in sys.argv:
        OUT.mkdir(parents=True,exist_ok=True)
        assert shutil.disk_usage(OUT).free > 256*1024*1024, 'Sem espaço para renders'
        rv['SP'] = str(OUT)
        sc = bpy.context.scene
        sc.render.engine = 'BLENDER_WORKBENCH'
        sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = 'PNG'
        sc.display.shading.light = 'STUDIO'
        sc.display.shading.color_type = 'MATERIAL'
        sc.display.shading.show_shadows = True
        sc.display.shading.show_cavity = True
        sc.render.film_transparent = False
        sc.camera = rv['CAM']; sc.camera.data.type = 'ORTHO'
        sc.camera.data.ortho_scale = 4.1
        bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,0))
        ground = bpy.context.object; ground.name = 'Revisao_Despertar_Chao'
        mat = bpy.data.materials.new('Revisao_Despertar_Chao')
        mat.diffuse_color = (0.19,0.20,0.22,1); ground.data.materials.append(mat)
        rv['VIEWS'].update(front=((0,-4.2,1.2),(0,-0.15,1.0)),
            side=((4.4,-0.15,1.2),(0,-0.15,1.0)),
            q34=((2.8,-3.2,1.9),(0,-0.15,1.0)))
        sc.render.use_stamp = True
        for name in ('date','time','render_time','frame','filename','scene','camera','hostname','memory','marker','lens'):
            setattr(sc.render,'use_stamp_'+name,False)
        sc.render.use_stamp_note = True; sc.render.stamp_font_size = 22
        wanted = sorted(set(range(1,end+1,4)) | {end})
        paths = []
        for view in ('q34','side','front'):
            tag = 'wake_'+view
            paths.append(rv['sheet'](ns,pose,wanted,view,tag,res=320,cols=7))
            for fr in wanted:
                path = (OUT/f'_tmp_{tag}_{fr:04d}.png').resolve()
                assert path.parent == OUT.resolve()
                path.unlink()
        report('renders',paths)
    report('resultado',{'aprovado':not failures,'falhas':failures})
    assert not failures, '; '.join(failures)

try:
    main()
except Exception:
    traceback.print_exc()
    sys.stdout.flush(); sys.stderr.flush()
    os._exit(1)
