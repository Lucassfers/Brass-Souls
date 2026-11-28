"""EEVEE contact sheets; same camera and lighting before/after, no Unity."""
import bpy, pathlib, math, numpy as np, json
from mathutils import Vector

ROOT = pathlib.Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'Assets/Art/Models/Vilarejo'
DEST = ROOT / '.boss/renders'
DEST.mkdir(parents=True, exist_ok=True)
W, H = 960, 840
TEMP = DEST / 'hera-painel-temporario.png'
NAMES = ['SM_Casa_' + n + s for s in ('', '_Destruida')
         for n in ('Pequena', 'Grande', 'Roda_Dagua')]
# (wall, half width, half depth, ivy centre, bottom, top).
SHOTS = {
 'SM_Casa_Pequena': [('F',2.5,3,2.35,.3,3.2)],
 'SM_Casa_Grande': [('F',3.25,3.5,-1,.2,4.6),('F',3.25,3.5,-3.1,.2,3.5)],
 'SM_Casa_Roda_Dagua': [('F',3,3,0,.3,3.4)],
 'SM_Casa_Pequena_Destruida': [('F',2.5,3,-2.3,.3,3.2),('B',2.5,3,.8,.3,3),('L',2.5,3,-2.4,.3,2.9)],
 'SM_Casa_Grande_Destruida': [('F',3.25,3.5,-1,.2,4.6),('F',3.25,3.5,-3.1,.2,2.8),
                            ('R',3.25,3.5,-2.8,.2,4),('B',3.25,3.5,1,.2,4.4)],
 'SM_Casa_Roda_Dagua_Destruida': [('F',3,3,-2.5,1.7,3.4),('B',3,3,0,.3,3.4)],
}
FACE_NAMES = {'F':'FRENTE','B':'FUNDOS','L':'ESQUERDA','R':'DIREITA'}
# Small bitmap font for unambiguous labels without dependencies or color grading.
FONT = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-/:.() ', [
 '01110100011000111111100011000110001','11110100011000111110100011000111110',
 '01111100001000010000100001000001111','11110100011000110001100011000111110',
 '11111100001000011110100001000011111','11111100001000011110100001000010000',
 '01111100001000010111100011000101111','10001100011000111111100011000110001',
 '11111001000010000100001000010011111','00111000100001000010100101001001100',
 '10001100101010011000101001001010001','10000100001000010000100001000011111',
 '10001110111010110101100011000110001','10001110011010110011100011000110001',
 '01110100011000110001100011000101110','11110100011000111110100001000010000',
 '01110100011000110001101011001001101','11110100011000111110101001001010001',
 '01111100001000001110000010000111110','11111001000010000100001000010000100',
 '10001100011000110001100011000101110','10001100011000110001100010101000100',
 '10001100011000110101101011101110001','10001100010101000100010101000110001',
 '10001100010101000100001000010000100','11111000010001000100010001000011111',
 '01110100011001110101110011000101110','00100011000010000100001000010001110',
 '01110100010000100010001000100011111','11110000010000101110000010000111110',
 '00010001100101010010111110001000010','11111100001000011110000010000111110',
 '01110100001000011110100011000101110','11111000010001000100010000100001000',
 '01110100011000101110100011000101110','01110100011000101111000010000101110',
 '00000000000000011111000000000000000','00001000100001000100010000100010000',
 '00000001000010000000001000010000000','00000000000000000000000000010000100',
 '00010001000100001000010000010000010','01000001000001000010000100010001000',
 '00000000000000000000000000000000000']))

def canvas(width, height):
    a = np.empty((height,width,4), dtype=np.float32)
    a[:] = (.045,.065,.09,1)
    return a

def label(a, text, x, y, scale=3):
    for char in text.upper():
        glyph = FONT.get(char, FONT[' '])
        for row in range(7):
            for col in range(5):
                if glyph[row*5+col] == '1':
                    a[y+row*scale:y+(row+1)*scale,x+col*scale:x+(col+1)*scale] = (.84,.91,.98,1)
        x += 6 * scale

def save(a, path):
    height,width,_ = a.shape
    im = bpy.data.images.new('ContactSheet', width=width, height=height, alpha=True)
    im.colorspace_settings.name = 'sRGB'
    im.pixels.foreach_set(np.ascontiguousarray(a[::-1]).ravel())
    im.file_format = 'PNG'; im.filepath_raw = str(path); im.save()
    bpy.data.images.remove(im)
    print('SHEET', path, width, height, flush=True)

def render_panel(scene, target, direction, ortho):
    cam = scene.camera
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho
    cam.location = target + direction.normalized() * 22
    cam.rotation_euler = (target - cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath = str(TEMP)
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(str(TEMP), check_existing=False)
    a = np.empty(W*H*4, np.float32); im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return a.reshape(H,W,4)[::-1].copy()

panels, overview, cameras = {}, {}, {}
for version in ('antes','depois'):
    bpy.ops.wm.open_mainfile(filepath=str(ASSETS / f'Fonte~/_hera_{version}/Fonte~/Vilarejo_Steampunk.blend'))
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0; scene.view_settings.gamma = 1
    scene.render.resolution_x = W; scene.render.resolution_y = H
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.film_transparent = False
    scene.eevee.taa_render_samples = 32
    for name in NAMES:
        root = bpy.data.objects[name]
        visible = {root, *root.children_recursive}
        for o in scene.objects:
            if o.type == 'MESH': o.hide_render = o not in visible and o.name != 'Preview_Chao'
        # Keep generator sun (energy 3.5, 50/0/-35 degrees), generator blue world (.8).
        for j,(face,hw,hd,u,z0,z1) in enumerate(SHOTS[name]):
            n = Vector({'F':(0,-1,0),'B':(0,1,0),'R':(1,0,0),'L':(-1,0,0)}[face])
            t = Vector({'F':(1,0,0),'B':(-1,0,0),'R':(0,1,0),'L':(0,-1,0)}[face])
            base = Vector({'F':(0,-hd,0),'B':(0,hd,0),'R':(hw,0,0),'L':(-hw,0,0)}[face])
            target = root.location + base + t*u + Vector((0,0,(z0+z1)/2)) + n*.12
            # View from the side nearest this strip, so corner ivy stays visible.
            side = 1 if u >= 0 else -1
            direction = n + t*(side*.48) + Vector((0,0,.16))
            ortho = max(2.3, (z1-z0+.65)*1.08)
            panels[version,name,j] = render_panel(scene,target,direction,ortho)
            cameras[name+':'+str(j)] = dict(target=list(target),direction=list(direction),ortho=ortho)
            print('PANEL', version,name,face,j, flush=True)
        coords = [o.matrix_world @ v.co for o in visible if o.type=='MESH' for v in o.data.vertices]
        mn = Vector([min(v[i] for v in coords) for i in range(3)])
        mx = Vector([max(v[i] for v in coords) for i in range(3)])
        # Reuse camera derived from original geometry for both versions.
        if version == 'antes':
            cameras[name+':overview'] = dict(target=list((mn+mx)*.5), ortho=max(mx.z-mn.z,(mx.x-mn.x)*.95)*1.35)
        cfg = cameras[name+':overview']
        overview[version,name] = render_panel(scene,Vector(cfg['target']),Vector((1,-1.6,.8)),cfg['ortho'])

for name in NAMES:
    rows = len(SHOTS[name]); sheet = canvas(W*2+30, rows*(H+64)+68)
    title = name.replace('SM_','').replace('_',' ')
    label(sheet,title+' / ANTES E DEPOIS',18,19,3)
    for j,shot in enumerate(SHOTS[name]):
        top = 68+j*(H+64)
        wall = FACE_NAMES[shot[0]]
        if name == 'SM_Casa_Roda_Dagua': wall += ' (SEM HERA NO GERADOR)'
        for col,version in enumerate(('antes','depois')):
            x = 10+col*(W+10)
            label(sheet,version.upper()+' / '+wall,x+8,top+15,3)
            sheet[top+52:top+52+H,x:x+W] = panels[version,name,j]
    save(sheet,DEST / ('hera-'+name.removeprefix('SM_').lower().replace('_','-')+'.png'))

# Overview: six houses, each with the same full-house camera before and after.
ow,oh = W//2,H//2
sheet = canvas(3*(2*ow+20)+10,2*(oh+84)+56)
label(sheet,'HERA / SEIS CASAS / ANTES E DEPOIS',18,17,3)
for index,name in enumerate(NAMES):
    x = 10+(index%3)*(2*ow+20); y = 56+(index//3)*(oh+84)
    label(sheet,name.removeprefix('SM_').replace('_',' '),x+5,y+8,2)
    for col,version in enumerate(('antes','depois')):
        xx = x+col*(ow+5)
        label(sheet,version.upper(),xx+5,y+30,2)
        sheet[y+52:y+52+oh,xx:xx+ow] = overview[version,name][::2,::2]
save(sheet,DEST / 'hera-geral.png')
(ROOT / '.boss/hera/cameras.json').write_text(json.dumps(cameras,indent=2),encoding='utf-8')
TEMP.unlink(missing_ok=True)
print('RENDER ALL DONE',flush=True)
