from pathlib import Path
import hashlib, json
ROOT=Path(__file__).resolve().parents[2]
D=ROOT/'.boss/poco'
proof=json.loads((D/'poco03-validado.json').read_text())
fbx=ROOT/'Assets/Art/Models/Vilarejo/SM_Poco.fbx'
assert hashlib.sha256(fbx.read_bytes()).hexdigest()==proof['fbx_sha256']
assert hashlib.sha256(fbx.with_suffix('.fbx.meta').read_bytes()).hexdigest()==(D/'poco03-meta.sha256').read_text()
before=(D/'poco03-cena-antes.unity').read_text(encoding='utf8')
scene=(ROOT/'Assets/Scenes/Scene_World_02.unity').read_text(encoding='utf8')
override='''    - target: {fileID: -5754084199372789682, guid: c101dabf33854cf4c9be6913c05c54e9, type: 3}
      propertyPath: m_Mesh
      value: 
      objectReference: {fileID: 4300000, guid: a80216578b6c3c94b97a6a21a8a9db67, type: 2}
'''
old='  m_Mesh: {fileID: 4300000, guid: a80216578b6c3c94b97a6a21a8a9db67, type: 2}'
new='  m_Mesh: {fileID: 6739960067735918512, guid: c101dabf33854cf4c9be6913c05c54e9, type: 3}'
assert before.count(override)==1 and before.count(old)==1
assert before.replace(override,'').replace(old,new)==scene,'Other scene changes'
assert scene.count('a80216578b6c3c94b97a6a21a8a9db67')==0
assert (ROOT/'Assets/Art/Models/Vilarejo/SM_Poco_SemTampa.asset').exists()
source=(ROOT/'Assets/Art/Models/Vilarejo/Fonte~/gerar_vilarejo.py').read_text(encoding='utf8')
original=(D/'poco03-gerador-antes.py').read_text(encoding='utf8')
for marker,part in [('# 5) Poço',0),('# 6) Ponte de pedra em arco',1)]:
    assert source.split(marker)[part]==original.split(marker)[part]
# Keep the temporary source copy in sync with the final generator.
head=source[:source.index('finish_model("Poco")')+len('finish_model("Poco")')]
export=source[source.index('# exportar cada modelo na origem'):source.index('# vitrine:')]
(D/'gerar_ate_poco.py').write_text(head+'\n\n'+export,encoding='utf8')
console=(D/'poco03-console-final.txt').read_text(encoding='utf8')
assert 'Counts error/warning/log=0,' in console
assert 'FINAL SAVE: bytes unchanged=True; dirty=False; Play=False' in console
for i in range(2):
    png=ROOT/('UIReview/Visual/poco/depois_%s.png'%i)
    data=png.read_bytes()
    assert data[:8]==b'\x89PNG\r\n\x1a\n'
    assert int.from_bytes(data[16:20],'big')==1280 and int.from_bytes(data[20:24],'big')==720
build=(ROOT/'Assets/Art/Models/Vilarejo/Fonte~/_poco_build').resolve()
assert build==Path('D:/Programacao/BrassSouls/Assets/Art/Models/Vilarejo/Fonte~/_poco_build').resolve()
assert build.is_relative_to(ROOT.resolve())
for p in sorted(build.rglob('*'),key=lambda p:len(p.parts),reverse=True):
    assert p.resolve().is_relative_to(build)
    p.unlink() if p.is_file() else p.rmdir()
build.rmdir()
report='''POCO-03 - boca aberta e instancia usando FBX

Arquivos de producao: gerar_vilarejo.py (somente secao do poco), SM_Poco.fbx,
Scene_World_02.unity (somente override de m_Mesh removido + MeshCollider atualizado).
Evidencias e scripts: .boss/poco/poco03-*; capturas: UIReview/Visual/poco/depois_0.png e depois_1.png.

Tubo aberto com 16 lados: exterior r=1.1, base z=0, topo z=0.9, Pedra.
Interior PedraEscura: base z=0.01, topo z=0.9, raio livre nas faces (apotema) 0.85;
raio dos vertices 0.85/cos(pi/16) = 0.86665 para nao invadir o disco r<0.84.
Anel superior Pedra z=0.9 e fundo interno PedraEscura z=0.05.
Normais verificadas: 32 tris externos para fora e 32 internos para dentro.
O helper mesh_obj recalcula para fora: orientacao interna explicitamente corrigida
no gerador. A mesma correcao foi aplicada ao build ja em curso, com transforms
aplicados antes de reexportar, como no export original. Auditoria feita no FBX final.
Nenhuma nova chamada random; 25 pedras, agua, balde/corda, telhado e estrutura preservados.
Comparacao geometrica com tolerancia de 0.000021 m para quantizacao/transform FBX.
Somente os 120 tris dos cilindros antigos removidos, 110 tris do tubo adicionados.

RANDSTATE: 8/8 iguais a .boss/det/head-randstate.txt; SM_Poco=f0adcd2ea5dc.
Tris FBX: 8940 -> 8930. Raiz: 8880 -> 8870. Filho agua: 60 -> 60.
Objetos/meshes/filhos: SM_Poco e SM_Poco_Agua, nomes e hierarquia preservados.
Materiais e ordem dos slots preservados, nenhum material novo; .meta intacto.
Prova geometrica: zero triangulos de pedra acima de z=0.6 cobrindo r<0.84;
menor raio projetado 0.849999895. Todas as demais pecas correspondem ao FBX anterior.
Auditoria completa: poco03-audit.log; dados: poco03-validado.json.

Unity execute_code / C#6: importacao sincrona do FBX; RevertPropertyOverride m_Mesh.
MeshFilter e MeshCollider: Assets/Art/Models/Vilarejo/SM_Poco.fbx / SM_Poco.
Override do MeshFilter: False. Referencias ao GUID antigo no .unity: 0.
Diff da cena validado exatamente: nenhuma alteracao adicional.
SM_Poco_SemTampa.asset mantido, agora sem referencias nesta cena.

Capturas revisadas: agua visivel, balde aberto, alca e corda.
depois_0: (-2.2,2.6,21.8) -> (-5.0,1.2,24.0).
depois_1: (-4.0,2.4,22.6) -> (-5.0,1.3,24.0).
Camera temporaria, renderPostProcessing=true, FOV 50, near 0.05, RT 1280x720, PNG.
targetTexture=null e rt.Release antes de destruir; cameras temporarias removidas.
Console final: 0 erros, sem erros novos. Editor fora do Play; cena salva e dirty=False.

OUT temporario removido; somente SM_Poco.fbx copiado para producao.
RUIN/door_at, hera, demais FBX, .blend original e trabalhos existentes preservados.
Sem pacotes, commit ou push.
Teste na Unity: abrir Scene_World_02 e conferir poco por cima/em 3/4;
MeshFilter e MeshCollider devem apontar ao SM_Poco do FBX, agua e balde visiveis.
'''
(D/'poco03-relatorio.txt').write_text(report,encoding='utf8')
print('FINAL OK: scene exact diff; zero old GUID; PNG 1280x720; meta intact; OUT removed; report written')
