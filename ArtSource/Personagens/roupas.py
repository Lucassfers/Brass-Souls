"""Pecas facetadas em metros, ajustadas ao corpo e aos eixos dos ossos.

Cada construtor devolve uma malha com UV constante por face. Pecas rigidas
recebem um unico osso; tecido e couro conservam Data Transfer interpolado.
As proporcoes abaixo sao razoes dos segmentos do rig, salvo folgas em metros.
"""
import math
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from corpo_base import active, clean_weights
from paleta import uv_da_cor

FOLGA = .015
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def pintar(obj, cores):
    uv = obj.data.uv_layers.get("UVMap") or obj.data.uv_layers.new(name="UVMap")
    for face, cor in zip(obj.data.polygons, cores):
        face.use_smooth = False
        face.material_index = 0
        for loop in face.loop_indices:
            uv.data[loop].uv = uv_da_cor(cor)


class Roupeiro:
    def __init__(self, corpo, armature, material):
        self.corpo, self.arm, self.material = corpo, armature, material
        self.ossos = armature.data.bones
        self.pecas = []
        self.faces_cobertas = set()
        self.altura = max(v.co.z for v in corpo.data.vertices) - min(v.co.z for v in corpo.data.vertices)
        self.sola = min(v.co.z for v in corpo.data.vertices)
        # A referencia inflada e imutavel e nao participa da exportacao.
        self.superficie = BVHTree.FromPolygons(
            [v.co + v.normal * FOLGA for v in corpo.data.vertices],
            [tuple(p.vertices) for p in corpo.data.polygons])

    def ponto(self, osso, t=0):
        b = self.ossos[osso]
        return b.head_local.lerp(b.tail_local, t)

    def comprimento(self, osso):
        return self.ossos[osso].length

    def pesos(self, obj, rigido=None):
        for grupo in self.corpo.vertex_groups:
            obj.vertex_groups.new(name=grupo.name)
        active(obj)
        transfer = obj.modifiers.new("Pesos_Corpo_Face_Interpolada", "DATA_TRANSFER")
        transfer.object = self.corpo
        transfer.use_vert_data = True
        transfer.data_types_verts = {"VGROUP_WEIGHTS"}
        transfer.vert_mapping = "POLYINTERP_NEAREST"
        transfer.layers_vgroup_select_src = "ALL"
        transfer.layers_vgroup_select_dst = "NAME"
        transfer.mix_mode = "REPLACE"
        bpy.ops.object.modifier_apply(modifier=transfer.name)
        if rigido:
            assert rigido in self.ossos
            indices = list(range(len(obj.data.vertices)))
            for grupo in obj.vertex_groups:
                grupo.remove(indices)
            obj.vertex_groups[rigido].add(indices, 1, "REPLACE")
            obj["osso_rigido"] = rigido
        clean_weights(obj, self.arm)
        obj.parent = self.arm

    def malha(self, nome, vertices, faces, cores, rigido=None):
        bm = bmesh.new()
        vs = [bm.verts.new(v) for v in vertices]
        uv = bm.loops.layers.uv.new("UVMap")
        for indices, cor in zip(faces, cores):
            face = bm.faces.new([vs[i] for i in indices])
            for loop in face.loops:
                loop[uv].uv = uv_da_cor(cor)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        mesh = bpy.data.meshes.new(nome)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(nome, mesh)
        bpy.context.collection.objects.link(obj)
        mesh.materials.append(self.material)
        self.pesos(obj, rigido)
        self.pecas.append(obj)
        return obj

    def ajustar(self, centro, deslocamento):
        direcao = deslocamento.normalized()
        ponto, _, _, distancia = self.superficie.ray_cast(centro, direcao, deslocamento.length * 1.8)
        if ponto is not None:
            return centro + direcao * max(deslocamento.length, distancia + FOLGA)
        return centro + deslocamento

    def anelar(self, nome, secoes, u, v, cor, osso=None, lados=12,
               ajustar=True, cor_face=None, tampas=True, forma=None):
        """Loft de secoes (centro, raio_u, raio_v); raio medido desde o osso."""
        vertices, faces, cores = [], [], []
        for centro, ru, rv in secoes:
            for j in range(lados):
                ang = j * math.tau / lados
                delta = u * (math.sin(ang) * ru) + v * (math.cos(ang) * rv)
                if forma:
                    delta = forma(len(vertices)//lados, j, delta)
                vertices.append(self.ajustar(centro, delta) if ajustar else centro + delta)
        for i in range(len(secoes) - 1):
            for j in range(lados):
                faces.append((i*lados+j, i*lados+(j+1)%lados,
                              (i+1)*lados+(j+1)%lados, (i+1)*lados+j))
                cores.append(cor_face(i, j) if cor_face else cor)
        if tampas:
            faces.extend((tuple(reversed(range(lados))),
                          tuple((len(secoes)-1)*lados+j for j in range(lados))))
            cores.extend((cor, cor))
        return self.malha(nome, vertices, faces, cores, osso)

    def segmento(self, nome, osso, perfil, cor, rigido=True, lados=12, borda=False):
        comprimento = self.comprimento(osso)
        eixo = (self.ponto(osso, 1) - self.ponto(osso)).normalized()
        u = eixo.cross(Y).normalized()
        secoes = [(self.ponto(osso, t), a*comprimento, b*comprimento) for t,a,b in perfil]
        return self.anelar(nome, secoes, u, -Y, cor, osso if rigido else None, lados,
                           cor_face=(lambda i,j: "latao" if i == len(perfil)-2 else cor) if borda else None)

    def caixa(self, nome, centro, tamanho, cor, osso):
        vertices = [centro + Vector((x*tamanho[0]/2, y*tamanho[1]/2, z*tamanho[2]/2))
                    for z in (-1,1) for y in (-1,1) for x in (-1,1)]
        faces = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
        return self.malha(nome, vertices, faces, [cor]*6, osso)

    def camada_corpo(self, nome, regioes, cor):
        """Copia a topologia da superficie, removendo apenas faces substituidas."""
        atributo = self.corpo.data.attributes["regiao"]
        faces_originais = [p for p in self.corpo.data.polygons if atributo.data[p.index].value in regioes]
        indices = sorted({i for p in faces_originais for i in p.vertices})
        mapa = {antigo: novo for novo, antigo in enumerate(indices)}
        vertices = []
        for i in indices:
            v = self.corpo.data.vertices[i]
            co = v.co + v.normal * FOLGA
            co.z = max(self.sola, co.z)
            vertices.append(co)
        obj = self.malha(nome, vertices, [tuple(mapa[i] for i in p.vertices) for p in faces_originais],
                         [cor]*len(faces_originais))
        self.faces_cobertas.update(p.index for p in faces_originais)
        return obj


def elmo(r):
    head = r.ponto("Head")
    h = r.comprimento("Head")
    # O perfil frontal forma o bico; duas faixas finas delimitam a viseira.
    perfil = [(-.40,.50,.50),(-.20,.59,.64),(.10,.62,.84),(.38,.62,.67),
              (.42,.62,.65),(.47,.62,.64),(.52,.62,.61),(.76,.56,.53),
              (.94,.37,.36),(1.015,.12,.13)]
    secoes = [(head + Z*h*t, h*a, h*b) for t,a,b in perfil]
    def cor(i,j):
        frente = j in (0,1,14,15)
        if i == 4 and frente:
            return "preto"
        if i == 1 and frente:
            return "metal_medio"
        return "metal_claro"
    def forma(i,j,delta):
        if delta.y > 0:
            delta.y *= min(1,.54/perfil[i][2])
        return delta
    casco = r.anelar("Elmo_fechado_viseira", secoes, X, -Y, "metal_claro", "Head", 16,
                     cor_face=cor, forma=forma)
    # Crista curta com perfil de cunha, integrada a silhueta da calota.
    centro = head + Z*h*.85
    vertices = [centro + Vector((sx*h*.045, y*h, z*h))
                for sx in (-1,1) for y,z in ((-.48,-.03),(-.30,.20),(.14,.23),(.40,-.04))]
    r.malha("Crista", vertices, [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],
            ["metal_medio"]*6, "Head")
    # Rebites laterais da viseira, dimensionados pelo cranio.
    for sinal in (-1,1):
        r.caixa("Pivo_viseira", head + Vector((sinal*h*.635, -h*.12, h*.43)),
                (h*.065,h*.12,h*.12), "latao", "Head")
    # Confere o envolvimento antes de eliminar as faces da cabeca.
    bm = bmesh.new()
    bm.from_mesh(casco.data)
    volume = BVHTree.FromBMesh(bm)
    regiao = r.corpo.data.attributes["regiao"]
    for p in r.corpo.data.polygons:
        if regiao.data[p.index].value == 0:
            pontos = [r.corpo.data.vertices[i].co for i in p.vertices] + [p.center]
            if all(dentro(volume, co) for co in pontos):
                r.faces_cobertas.add(p.index)
    bm.free()


def dentro(volume, ponto):
    proximo, normal, _, distancia = volume.find_nearest(ponto)
    return proximo is not None and (ponto-proximo).dot(normal) <= 1e-6


def tronco(r):
    quadril = r.ponto("Hips")
    pescoco = r.ponto("Neck")
    h = pescoco.z - quadril.z
    largura = abs(r.ponto("LeftUpperArm").x)
    def secoes(perfil):
        return [(Vector((0, quadril.lerp(pescoco,t).y, quadril.z+h*t)), largura*w, largura*d)
                for t,w,d in perfil]
    r.anelar("Peitoral_quilha_e_costas", secoes([(.45,.78,.65),(.53,.88,.77),
              (.70,1.04,.81),(.84,1.02,.70),(.92,.58,.48)]), X, -Y, "metal_claro", "UpperChest", 16)
    for n,(a,b,osso) in enumerate(((.15,.30,"Hips"),(.26,.41,"Spine"),(.37,.51,"Chest"))):
        r.anelar("Lamina_abdominal_"+str(n+1), secoes([(a,.85,.64),(a+.025,.87,.66),
                  (b,.80,.65)]), X, -Y, "metal_claro", osso, 16,
                  cor_face=lambda i,j: "metal_medio" if i==0 else "metal_claro")
    neck = r.comprimento("Neck")
    r.anelar("Gorjal", [(pescoco+Z*neck*t, neck*w, neck*d) for t,w,d in
              ((-.32,1.12,.92),(-.1,.87,.76),(.15,.77,.73),(.44,.73,.71))],
              X, -Y, "metal_medio", "Neck", 12)
    cinto = secoes([(.075,.98,.65),(.09,1.0,.68),(.18,.96,.67),(.19,.94,.65)])
    r.anelar("Cinto", cinto, X, -Y, "couro_marrom", "Hips", 16)
    centro = quadril + Vector((0,-largura*.73,h*.135))
    r.caixa("Fivela", centro, (largura*.31, FOLGA, h*.10), "latao", "Hips")
    r.caixa("Miolo_fivela", centro-Y*FOLGA*.6, (largura*.17,FOLGA*.4,h*.052), "couro_escuro", "Hips")


def ombreiras(r, lado):
    osso = lado+"UpperArm"
    for i in range(3):
        inicio = -.11 + i*.18
        raio = .56 - i*.065
        r.segmento(lado+"_Ombreira_"+str(i+1), osso,
                   [(inicio,raio*.78,raio*.88),(inicio+.09,raio,raio),
                    (inicio+.24,raio*.99,raio*.94),(inicio+.27,raio*.99,raio*.94)],
                   "metal_claro", borda=True)


def membros(r, lado):
    r.segmento(lado+"_Bracal", lado+"LowerArm",
               [(.13,.25,.25),(.19,.27,.27),(.38,.26,.26),(.69,.20,.20),(.89,.15,.16)], "metal_medio")
    r.segmento(lado+"_Couter", lado+"LowerArm",
               [(-.14,.19,.20),(-.03,.29,.28),(.08,.28,.26),(.18,.22,.22)], "metal_medio")
    r.segmento(lado+"_Coxote", lado+"UpperLeg",
               [(.17,.26,.30),(.23,.28,.31),(.43,.27,.30),(.65,.23,.25),(.85,.18,.20)], "metal_medio")
    r.segmento(lado+"_Joelho", lado+"LowerLeg",
               [(-.13,.15,.17),(-.03,.20,.24),(.07,.20,.23),(.17,.16,.18)], "metal_medio")
    r.segmento(lado+"_Greva", lado+"LowerLeg",
               [(.13,.18,.20),(.19,.21,.25),(.38,.22,.26),(.57,.19,.22),
                (.79,.14,.17),(.96,.12,.14)], "metal_claro")
    # Tiras visiveis atras das articulacoes, derivadas dos mesmos eixos.
    for n,t in enumerate((.26,.73)):
        r.segmento(lado+"_Correia_coxa_"+str(n), lado+"UpperLeg",
                   [(t,.285 if n==0 else .225,.325 if n==0 else .26),
                    (t+.035,.285 if n==0 else .225,.325 if n==0 else .26)], "couro_marrom")


def saia(r):
    hip = r.ponto("Hips")
    largura = abs(r.ponto("LeftUpperArm").x)
    comprimento = r.comprimento("LeftUpperLeg")
    topo = hip.z + (r.ponto("Spine").z-hip.z)*.60
    base = hip.z - comprimento*.49
    # Quatro abas independentes, com espessura e abertura entre si.
    for nome, ang, cor in (("Frente",0,"tecido_cinza_azulado"),("Costas",math.pi,"tecido_cinza_azulado"),
                            ("Esquerda",math.pi/2,"couro_marrom"),("Direita",-math.pi/2,"couro_marrom")):
        vertices, faces, cores = [], [], []
        dividida = nome in ("Frente","Costas")
        colunas, linhas = (6 if dividida else 5), 4
        angulos = [-.65,-.33,-.025,.025,.33,.65] if dividida else [-.65,-.325,0,.325,.65]
        for camada in (0,1):
            for row in range(linhas):
                t = row/(linhas-1)
                for col in range(colunas):
                    a = ang + angulos[col]
                    rx = largura*(1.01+.22*t) + camada*FOLGA*.4
                    ry = largura*(.73+.25*t) + camada*FOLGA*.4
                    z = topo*(1-t)+base*t + abs(angulos[col])*comprimento*.055*t
                    vertices.append(Vector((math.sin(a)*rx, hip.y-math.cos(a)*ry, z)))
        stride = colunas*linhas
        for camada in (0,1):
            for row in range(linhas-1):
                for col in range(colunas-1):
                    if dividida and col == 2:
                        continue
                    i = camada*stride + row*colunas+col
                    faces.append((i,i+1,i+1+colunas,i+colunas))
                    cores.append("couro_escuro" if row==linhas-2 else cor)
        for inicio,fim in ([(0,2),(3,5)] if dividida else [(0,colunas-1)]):
            contorno = list(range(inicio,fim+1)) + [row*colunas+fim for row in range(1,linhas)]
            contorno += [(linhas-1)*colunas+col for col in range(fim-1,inicio-1,-1)]
            contorno += [row*colunas+inicio for row in range(linhas-2,0,-1)]
            for i,j in zip(contorno,contorno[1:]+contorno[:1]):
                faces.append((i,j,j+stride,i+stride)); cores.append("couro_escuro")
        obj = r.malha("Aba_"+nome,vertices,faces,cores)
        # Transferencia e ponto de partida; a barra acompanha a coxa de seu lado.
        for vert in obj.data.vertices:
            t = max(0,min(1,(topo-vert.co.z)/(topo-base)))
            # Fenda central permite que cada metade abra com sua propria coxa.
            # A mistura fica so junto ao cinto, antes da parte volumosa da placa.
            coxa = min(1,t*3)
            esquerda = 1 if vert.co.x > 0 else 0
            pesos = {"Hips":1-coxa,"LeftUpperLeg":coxa*esquerda,
                     "RightUpperLeg":coxa*(1-esquerda)}
            for grupo in obj.vertex_groups:
                grupo.remove([vert.index])
            for nome_osso,peso in pesos.items():
                if peso > 1e-6:
                    obj.vertex_groups[nome_osso].add([vert.index],peso,"REPLACE")


def cavaleiro(corpo, armature, material):
    r = Roupeiro(corpo, armature, material)
    r.camada_corpo("Gambeson", {1,2,4}, "tecido_cinza_azulado")
    r.camada_corpo("Manoplas", {3}, "couro_escuro")
    r.camada_corpo("Botas", {5}, "couro_escuro")
    elmo(r)
    tronco(r)
    for lado in ("Left","Right"):
        ombreiras(r,lado)
        membros(r,lado)
    saia(r)
    return r


ROUPAS = {"cavaleiro": cavaleiro}
