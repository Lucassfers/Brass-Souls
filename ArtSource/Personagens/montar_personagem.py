"""Monta roupas sobre corpo_base.blend, mantendo o rig Humanoid original.

blender.exe -b --python ArtSource/Personagens/montar_personagem.py -- --roupa cavaleiro --saida Assets/Art/Personagens/Modelos/SM_Cavaleiro.fbx

Saidas adicionais: cavaleiro.blend, previa_cavaleiro.png e validacao_cavaleiro.json.
Nao requer extensoes, instalacoes nem modificacoes na Unity.
"""
import argparse
import json
import math
from pathlib import Path
import shutil
import sys

sys.dont_write_bytecode = True
SOURCE = Path(__file__).resolve().parent
ROOT = SOURCE.parents[1]
sys.path.insert(0, str(SOURCE))

import bpy
import bmesh
from mathutils import Vector
from corpo_base import active, export_fbx, triangle_count
import paleta
from roupas import ROUPAS, pintar


def assinatura(arm):
    return {b.name: b.parent.name if b.parent else None for b in arm.data.bones}


def validar(obj, arm, ossos, total_esperado=None):
    total = triangle_count(obj.data)
    assert 4000 <= total <= 6000, f"Orcamento: {total} triangulos"
    if total_esperado is not None:
        assert total == total_esperado, (total, total_esperado)
    assert assinatura(arm) == ossos, "Nomes ou hierarquia do rig alterados"
    assert obj.data.shape_keys is None, "Shape keys inesperadas"
    assert len(obj.data.materials) == 1
    assert obj.data.materials[0].name.split(".")[0] == "M_Personagens"
    # FBX reimporta normais por canto como custom normals, com use_smooth=True.
    # O criterio visual e cada normal continuar paralela a normal da sua face.
    assert all(obj.data.corner_normals[i].vector.dot(p.normal) > .9999
               for p in obj.data.polygons for i in p.loop_indices), "Normais nao planas"
    assert len(obj.modifiers) == 1 and obj.modifiers[0].type == "ARMATURE"
    assert obj.modifiers[0].object == arm
    for v in obj.data.vertices:
        assert 1 <= len(v.groups) <= 4, f"Influencias: vertice {v.index}"
        assert abs(sum(g.weight for g in v.groups)-1) < 1e-5
        assert all(obj.vertex_groups[g.group].name in ossos for g in v.groups)
    uv = obj.data.uv_layers.active
    assert uv is not None
    centros = [Vector(paleta.uv_da_cor(nome)) for nome in paleta.CORES]
    for p in obj.data.polygons:
        amostra = uv.data[p.loop_start].uv
        assert all((uv.data[i].uv-amostra).length < 1e-6 for i in p.loop_indices)
        assert min((amostra-c).length for c in centros) < 1e-6
        assert p.area > 1e-10, f"Face degenerada: {p.index}"
    return total


def remover_cobertas(corpo, indices):
    bm = bmesh.new()
    bm.from_mesh(corpo.data)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in sorted(indices)], context="FACES")
    soltos = [v for v in bm.verts if not v.link_faces]
    if soltos:
        bmesh.ops.delete(bm, geom=soltos, context="VERTS")
    bm.to_mesh(corpo.data)
    bm.free()


def previa(obj, path):
    original = bpy.context.window.scene
    cena = bpy.data.scenes.new("Previa_Cavaleiro")
    bpy.context.window.scene = cena
    largura = max(v.co.x for v in obj.data.vertices)-min(v.co.x for v in obj.data.vertices)
    copias = []
    for nome,x,angulo in (("Frente",-largura*1.12,0),("Costas",0,math.pi),
                          ("Perfil",largura*.9,math.pi/2)):
        copia = bpy.data.objects.new(nome,obj.data)
        cena.collection.objects.link(copia)
        copia.location.x = x
        copia.rotation_euler.z = angulo
        copias.append(copia)
    camera_data = bpy.data.cameras.new("Camera_Previa")
    camera = bpy.data.objects.new("Camera_Previa",camera_data)
    cena.collection.objects.link(camera)
    bpy.context.view_layer.update()
    pontos = [c.matrix_world @ Vector(p) for c in copias for p in c.bound_box]
    xmin,xmax = min(p.x for p in pontos),max(p.x for p in pontos)
    zmin,zmax = min(p.z for p in pontos),max(p.z for p in pontos)
    camera.location = ((xmin+xmax)/2,-8,(zmin+zmax)/2)
    camera.rotation_euler = (math.pi/2,0,0)
    camera_data.type = "ORTHO"
    camera_data.ortho_scale = max((xmax-xmin)*1.10,(zmax-zmin)*1.8*1.15)
    cena.camera = camera
    cena.render.engine = "BLENDER_WORKBENCH"
    cena.render.resolution_x, cena.render.resolution_y = 1800,1000
    cena.render.resolution_percentage = 100
    cena.render.image_settings.file_format = "PNG"
    cena.render.filepath = str(path)
    shade = cena.display.shading
    shade.light = "STUDIO"
    shade.studiolight_rotate_z = math.radians(20)
    shade.color_type = "TEXTURE"
    shade.show_shadows = True
    shade.show_cavity = True
    shade.cavity_type = "WORLD"
    shade.cavity_ridge_factor = .7
    shade.cavity_valley_factor = .8
    shade.show_specular_highlight = False
    shade.background_type = "WORLD"
    mundo = bpy.data.worlds.new("Fundo_Previa_Cavaleiro")
    mundo.color = (.035,.045,.065)
    cena.world = mundo
    cena.view_settings.view_transform = "Standard"
    cena.render.film_transparent = False
    try:
        bpy.ops.render.render(write_still=True)
    finally:
        bpy.context.window.scene = original
        for copia in copias+[camera]:
            bpy.data.objects.remove(copia,do_unlink=True)
        bpy.data.scenes.remove(cena)
        bpy.data.cameras.remove(camera_data)
        bpy.data.worlds.remove(mundo)


def validar_fbx(path, ossos, total):
    original = bpy.context.window.scene
    dados_anteriores = {nome:set(getattr(bpy.data,nome))
                       for nome in ("meshes","armatures","materials","images")}
    cena = bpy.data.scenes.new("Validacao_FBX")
    bpy.context.window.scene = cena
    try:
        bpy.ops.import_scene.fbx(filepath=str(path), use_anim=False)
        meshes = [o for o in cena.objects if o.type == "MESH"]
        rigs = [o for o in cena.objects if o.type == "ARMATURE"]
        assert len(meshes) == len(rigs) == 1, "FBX precisa de uma malha e um armature"
        validar(meshes[0],rigs[0],ossos,total)
        return {"malhas":1,"materiais":1,"ossos":len(ossos),"triangulos":total,
                "max_influencias":max(len(v.groups) for v in meshes[0].data.vertices),
                "hierarquia_identica":True,"uv_constante_por_face":True,"shape_keys":False}
    finally:
        bpy.context.window.scene = original
        for obj in list(cena.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.scenes.remove(cena)
        # A reimportacao serve apenas a verificacao; seus dados nao vao ao .blend.
        for nome,anteriores in dados_anteriores.items():
            banco = getattr(bpy.data,nome)
            for dado in set(banco)-anteriores:
                if dado.users == 0:
                    banco.remove(dado)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roupa",choices=sorted(ROUPAS),required=True)
    parser.add_argument("--saida",type=Path,required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    output = args.saida.resolve()
    if shutil.disk_usage(ROOT).free < 256*1024*1024:
        raise RuntimeError("Sao necessarios 256 MiB livres para a montagem.")
    temporarios = ROOT/".boss/blender_tmp/roupas"
    temporarios.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.filepaths.temporary_directory = str(temporarios)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.use_preferences_save = False
    # Somente carrega dados prontos; nao executa o gerador do corpo.
    bpy.ops.wm.open_mainfile(filepath=str(SOURCE/"corpo_base.blend"),load_ui=False)
    corpo = bpy.data.objects["SM_Corpo_Base"]
    arm = corpo.find_armature()
    assert arm is not None
    ossos = assinatura(arm)
    rest = {b.name:b.matrix_local.copy() for b in arm.data.bones}
    material = paleta.material()
    roupeiro = ROUPAS[args.roupa](corpo,arm,material)
    contagem = {o.name:triangle_count(o.data) for o in roupeiro.pecas}
    for peca in roupeiro.pecas:
        if "osso_rigido" in peca:
            osso = peca["osso_rigido"]
            assert all(len(v.groups)==1 and v.groups[0].weight==1 and
                       peca.vertex_groups[v.groups[0].group].name==osso for v in peca.data.vertices)
    remover_cobertas(corpo,roupeiro.faces_cobertas)
    corpo.data.materials.clear()
    corpo.data.materials.append(material)
    pintar(corpo,["pele_media"]*len(corpo.data.polygons))
    contagem["Corpo_restante"] = triangle_count(corpo.data)
    active(corpo)
    for peca in roupeiro.pecas:
        peca.select_set(True)
    bpy.ops.object.join()
    corpo.name = corpo.data.name = "SM_"+args.roupa.capitalize()
    # Triangulacao explicita estabiliza o numero exportado e a leitura flat.
    bm = bmesh.new()
    bm.from_mesh(corpo.data)
    bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method="FIXED")
    bm.to_mesh(corpo.data)
    bm.free()
    for b in arm.data.bones:
        assert b.matrix_local == rest[b.name], "Pose de repouso alterada"
    total = validar(corpo,arm,ossos)
    assert total == sum(contagem.values())
    print("TRIANGULOS POR PECA",flush=True)
    for nome,numero in contagem.items():
        print(f"  {nome}: {numero}",flush=True)
    print(f"TOTAL: {total}; faces do corpo removidas: {len(roupeiro.faces_cobertas)}",flush=True)
    export_fbx(corpo,arm,output)
    relatorio = validar_fbx(output,ossos,total)
    relatorio.update(pecas=contagem,faces_corpo_removidas=len(roupeiro.faces_cobertas),
                     hierarquia_ossos=ossos,pesos_normalizados=True,placas_rigidas=True,normais_flat=True)
    png = SOURCE/f"previa_{args.roupa}.png"
    previa(corpo,png)
    active(corpo)
    arm.show_in_front = False
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.shading.color_type = "TEXTURE"
    blend = SOURCE/f"{args.roupa}.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),check_existing=False)
    (SOURCE/f"validacao_{args.roupa}.json").write_text(json.dumps(relatorio,ensure_ascii=False,indent=2),encoding="utf-8")
    for path in (output,paleta.DESTINO,png,blend):
        assert path.is_file() and path.stat().st_size > 0
        print("Arquivo:",path,flush=True)
    print("MONTAGEM E REIMPORTACAO FBX: OK",flush=True)


if __name__ == "__main__":
    main()
