"""EEVEE, câmeras e luz idênticas para os FBX de antes e de depois."""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[2]
A=ROOT/'Assets/Art/Models/Vilarejo'
D=ROOT/'.boss/roda'
DEST=ROOT/'.boss/renders'
version=sys.argv[sys.argv.index('--')+1]
# Face da roda: câmera exatamente a 9 m, normal ao plano YZ.
SHOTS={
    'a-face':((-4.8,1.6,3.45),(-13.8,1.6,3.45),32),
    'b-conjunto':((-2.8,1.4,3.25),(-14.5,-11,9.2),42),
    'c-boca':((-4.8,.25,4.35),(-7.6,-3,6.45),45),
    'd-bomba':((-3.7,4.45,1.0),(-1.0,3.5,2.2),45),
    'e-ruina':((-2.8,1.4,3.25),(-14.5,-11,9.2),42),
}
def texture(material, filename, tint=None, alpha=False):
    if not material: return
    nodes,links=material.node_tree.nodes,material.node_tree.links
    b=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    t=nodes.new('ShaderNodeTexImage')
    t.image=bpy.data.images.load(str(A/'Materiais'/filename),check_existing=True)
    t.interpolation='Closest'
    color=t.outputs['Color']
    if tint:
        mix=nodes.new('ShaderNodeMixRGB'); mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=1
        mix.inputs[2].default_value=(*tint,1); links.new(color,mix.inputs[1]); color=mix.outputs[0]
    if alpha:
        # Mesmos atributos de oclusão usados nas folhas pintadas do gerador.
        ao=nodes.new('ShaderNodeAttribute'); ao.attribute_name='LumpOcclusion'
        mix=nodes.new('ShaderNodeMixRGB'); mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=1
        links.new(color,mix.inputs[1]); links.new(ao.outputs['Color'],mix.inputs[2]); color=mix.outputs[0]
        clip=nodes.new('ShaderNodeMath'); clip.operation='GREATER_THAN'; clip.inputs[1].default_value=.5
        links.new(t.outputs['Alpha'],clip.inputs[0]); links.new(clip.outputs[0],b.inputs['Alpha'])
        material.surface_render_method='DITHERED'; material.use_backface_culling=False
    links.new(color,b.inputs['Base Color'])

for shot,(target,position,lens) in SHOTS.items():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    name='SM_Casa_Roda_Dagua'+('_Destruida' if shot=='e-ruina' else '')
    build=sys.argv[sys.argv.index('--')+2] if len(sys.argv)>sys.argv.index('--')+2 else 'final'
    path=D/('antes-'+name+'.fbx') if version=='antes' else A/('Fonte~/_det_build/'+build)/(name+'.fbx')
    bpy.ops.import_scene.fbx(filepath=str(path),use_anim=False)
    for key,file,tint,alpha in (
        ('MadeiraVaso','Vaso_Madeira.png',None,False),('PedraTanque','Pedra_Tanque.png',None,False),
        ('TerraVaso','Vaso_Terra.png',None,False),('HeraFolhas','Hera_Folha.png',(.30,.58,.24),True),
        ('Flores','Flor_Atlas.png',(1,1,1),True),('FolhasVaso','Folha_Vaso.png',(.24,.56,.12),True),
        ('Cortina','Cortina_Tecido.png',(.62,.12,.18),False),
        ('CortinaAzul','Cortina_Tecido.png',(.18,.28,.66),False),
        ('CortinaVerde','Cortina_Tecido.png',(.10,.46,.32),False)):
        texture(bpy.data.materials.get('M_Vil_'+key),file,tint,alpha)
    sc=bpy.context.scene; sc.render.engine='BLENDER_EEVEE'; sc.eevee.taa_render_samples=48
    sc.render.resolution_x=1100; sc.render.resolution_y=950; sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'; sc.view_settings.view_transform='Standard'
    sc.view_settings.look='None'; sc.view_settings.exposure=-.85
    world=bpy.data.worlds.new('Ceu'); sc.world=world; world.use_nodes=True
    bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
    bg.inputs[0].default_value=(.55,.70,.9,1); bg.inputs[1].default_value=.8
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.02))
    grass=bpy.data.materials.new('Chao_preview'); grass.diffuse_color=(.27,.40,.22,1)
    grass.use_nodes=True
    next(n for n in grass.node_tree.nodes if n.type=='BSDF_PRINCIPLED').inputs['Base Color'].default_value=(.27,.40,.22,1)
    bpy.context.object.data.materials.append(grass)
    bpy.ops.object.light_add(type='SUN',location=(-10,-10,15))
    bpy.context.object.data.energy=3.2
    bpy.context.object.rotation_euler=(math.radians(35),math.radians(-25),math.radians(-55))
    bpy.ops.object.light_add(type='AREA',location=(-10,-6,9))
    fill=bpy.context.object; fill.data.energy=550; fill.data.shape='DISK'; fill.data.size=7
    fill.rotation_euler=(Vector(target)-fill.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add(location=position)
    camera=bpy.context.object; camera.data.lens=lens; sc.camera=camera
    camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=str(D/('roda01-'+shot+'-'+version+'.png'))
    bpy.ops.render.render(write_still=True)
    print('RENDER',version,shot,flush=True)
