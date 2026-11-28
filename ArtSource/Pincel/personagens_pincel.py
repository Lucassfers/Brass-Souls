"""Pinceladas nos personagens (player e desalmados da Synty, orc da PolyNext).

Esses modelos não têm UV de verdade (cada face aponta para um quadradinho da paleta),
então a pincelada vem de uma textura cinza triplanar no espaço de REPOUSO da malha
(UV2 = posição, UV3 = normal, gravados por RestPoseUVPostprocessor.cs). Assim ela fica
presa ao corpo durante a animação e as máscaras de cor originais continuam iguais.

python ArtSource/Pincel/personagens_pincel.py textura
python ArtSource/Pincel/personagens_pincel.py graphs <guid de Pincel_Personagem.png>
"""
import json
import random
import re
import sys
import uuid
from pathlib import Path

from pincel import Canvas, family, scatter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'Assets/Art/Characters/Pincel'
TEX = OUT / 'Pincel_Personagem.png'
TILE_M = 3.
GRAPHS = {
    'Assets/Synty/PolygonFantasyHeroCharacters/Shaders/POLYGON_CustomCharacters.shadergraph':
        'POLYGON_CustomCharacters_Pincel.shadergraph',
    'Assets/PolyNext/Low Poly Orc Warrior/Materials/Character_Colorize_shader.shadergraph':
        'Character_Colorize_Pincel.shadergraph',
}

BODY = r"""float3 p = Rest.xyz * _PincelTile;
float3 w = pow(abs(normalize(RestN.xyz + 1e-5)), 8);
w /= w.x + w.y + w.z;
float b = SAMPLE_TEXTURE2D(_PincelTex, sampler_PincelTex, p.zy).r * w.x
        + SAMPLE_TEXTURE2D(_PincelTex, sampler_PincelTex, p.xz).r * w.y
        + SAMPLE_TEXTURE2D(_PincelTex, sampler_PincelTex, p.xy).r * w.z;
Out = Color * (1 + (b - 0.5) * 2 * _PincelForca);"""


def textura():
    """Cinza toroidal centrado em 128: 7 degraus de 20 (a força fica no material)."""
    palette = family((128, 128, 128), value_step=20 / 255)
    rng = random.Random('brass-souls:personagem-pincel')
    strokes = scatter(rng, TILE_M, palette, 3, 3., 38, 8, (.1, .26), (.03, .065))
    canvas = Canvas(512, TILE_M, (128, 128, 128), seed='personagem-cerdas', palette=palette)
    canvas.paint(strokes)
    OUT.mkdir(parents=True, exist_ok=True)
    canvas.image().convert('L').save(TEX)
    print('textura', TEX, len(strokes), 'pinceladas')


def _id():
    return uuid.uuid4().hex


def _slot(kind, sid, name, io, dims):
    zero = {'x': 0., 'y': 0., 'z': 0., 'w': 0.}
    zero = {k: zero[k] for k in 'xyzw'[:dims]}
    return {'m_SGVersion': 0, 'm_Type': f'UnityEditor.ShaderGraph.{kind}', 'm_ObjectId': _id(),
            'm_Id': sid, 'm_DisplayName': name, 'm_SlotType': io, 'm_Hidden': False,
            'm_ShaderOutputName': name, 'm_StageCapability': 3, 'm_Value': zero,
            'm_DefaultValue': dict(zero), 'm_Labels': []}


def _node(kind, name, x, y, slots, **extra):
    node = {'m_SGVersion': 0, 'm_Type': f'UnityEditor.ShaderGraph.{kind}', 'm_ObjectId': _id(),
            'm_Group': {'m_Id': ''}, 'm_Name': name,
            'm_DrawState': {'m_Expanded': True, 'm_Position': {'serializedVersion': '2', 'x': x, 'y': y,
                                                              'width': 220., 'height': 150.}},
            'm_Slots': [{'m_Id': s['m_ObjectId']} for s in slots], 'synonyms': [], 'm_Precision': 0,
            'm_PreviewExpanded': False, 'm_DismissedVersion': 0, 'm_PreviewMode': 0,
            'm_CustomColors': {'m_SerializableColors': []}}
    node.update(extra)
    return node


def _prop(kind, name, ref, **extra):
    prop = {'m_SGVersion': 0, 'm_Type': f'UnityEditor.ShaderGraph.Internal.{kind}', 'm_ObjectId': _id(),
            'm_Guid': {'m_GuidSerialized': str(uuid.uuid4())}, 'm_Name': name, 'm_DefaultRefNameVersion': 1,
            'm_RefNameGeneratedByDisplayName': name, 'm_DefaultReferenceName': ref,
            'm_OverrideReferenceName': '', 'm_GeneratePropertyBlock': True, 'm_UseCustomSlotLabel': False,
            'm_CustomSlotLabel': '', 'm_DismissedVersion': 0, 'm_Precision': 0,
            'overrideHLSLDeclaration': False, 'hlslDeclarationOverride': 0, 'm_Hidden': False}
    prop.update(extra)
    return prop


def _edge(a, a_slot, b, b_slot):
    return {'m_OutputSlot': {'m_Node': {'m_Id': a}, 'm_SlotId': a_slot},
            'm_InputSlot': {'m_Node': {'m_Id': b}, 'm_SlotId': b_slot}}


def graphs(tex_guid):
    for src, dst in GRAPHS.items():
        objs = [json.loads(o) for o in re.split(r'\n\n(?=\{)', (ROOT / src).read_text('utf8').strip())]
        graph = objs[0]
        byid = {o['m_ObjectId']: o for o in objs}
        base = next(o for o in objs if o['m_Type'].endswith('BlockNode')
                    and o['m_Name'] == 'SurfaceDescription.BaseColor')
        edge = next(e for e in graph['m_Edges'] if e['m_InputSlot']['m_Node']['m_Id'] == base['m_ObjectId'])
        graph['m_Edges'].remove(edge)
        bx = base['m_DrawState']['m_Position']['x'] if 'm_DrawState' in base else -800.

        props = [
            _prop('Texture2DShaderProperty', 'Pincel', '_PincelTex',
                  m_Value={'m_SerializedTexture': json.dumps(
                      {'texture': {'fileID': 2800000, 'guid': tex_guid, 'type': 3}}, separators=(',', ':')),
                      'm_Guid': ''},
                  isMainTexture=False, useTilingAndOffset=False, m_Modifiable=True, m_DefaultType=0),
            _prop('Vector1ShaderProperty', 'Pincel Escala', '_PincelTile', m_SGVersion=1,
                  m_Value=1 / TILE_M, m_FloatType=0, m_RangeValues={'x': 0., 'y': 1.}),
            _prop('Vector1ShaderProperty', 'Pincel Forca', '_PincelForca', m_SGVersion=1,
                  m_Value=.3, m_FloatType=1, m_RangeValues={'x': 0., 'y': 1.}),
        ]
        uv_slots = [_slot('Vector4MaterialSlot', 0, 'Out', 1, 4) for _ in range(2)]
        uvs = [_node('UVNode', 'UV', bx - 900, 300 + 160 * i, [s], m_OutputChannel=ch)
               for i, (s, ch) in enumerate(zip(uv_slots, (2, 3)))]
        cf_slots = [_slot('Vector3MaterialSlot', 0, 'Color', 0, 3),
                    _slot('Vector4MaterialSlot', 1, 'Rest', 0, 4),
                    _slot('Vector4MaterialSlot', 2, 'RestN', 0, 4),
                    _slot('Vector3MaterialSlot', 3, 'Out', 1, 3)]
        cf = _node('CustomFunctionNode', 'BrassPincel (Custom Function)', bx - 450, 200, cf_slots,
                   m_SGVersion=1, synonyms=['code', 'HLSL'], m_SourceType=1, m_FunctionName='BrassPincel',
                   m_FunctionSource='', m_FunctionBody=BODY)
        graph['m_Edges'] += [
            _edge(edge['m_OutputSlot']['m_Node']['m_Id'], edge['m_OutputSlot']['m_SlotId'], cf['m_ObjectId'], 0),
            _edge(uvs[0]['m_ObjectId'], 0, cf['m_ObjectId'], 1),
            _edge(uvs[1]['m_ObjectId'], 0, cf['m_ObjectId'], 2),
            _edge(cf['m_ObjectId'], 3, base['m_ObjectId'], 0),
        ]
        graph['m_Nodes'] += [{'m_Id': n['m_ObjectId']} for n in uvs + [cf]]
        graph['m_Properties'] += [{'m_Id': p['m_ObjectId']} for p in props]
        category = byid[graph['m_CategoryData'][0]['m_Id']]
        category['m_ChildObjectList'] += [{'m_Id': p['m_ObjectId']} for p in props]
        new = objs + props + uv_slots + uvs + cf_slots + [cf]
        (OUT / dst).write_text('\n\n'.join(json.dumps(o, indent=4, ensure_ascii=False) for o in new) + '\n',
                               'utf8')
        print('graph', OUT / dst)


if __name__ == '__main__':
    {'textura': lambda: textura(), 'graphs': lambda: graphs(sys.argv[2])}[sys.argv[1]]()
