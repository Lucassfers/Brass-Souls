Goal: Gerador procedural em Blender da "Caldeira da Ordem" (checkpoint/bonfire do jogo), exportando FBX e renders de prévia.

Contexto: jogo Unity low poly, estilo anime colorido (Genshin) com acabamento pixelado. Linguagem visual do Éter purificado = `docs/espada_eter.png` (latão envelhecido + núcleo ciano brilhante, facetas low poly). PROIBIDO fogo, laranja ou chamas. Use `ArtSource/Trees/build_genshin_tree.py` como referência de estrutura, CLI e exportação FBX (copie o bloco export_scene.fbx, sem as normais customizadas: aqui mesh_smooth_type="FACE", shading flat).

Files (só estes):
- ArtSource/Caldeira/build_caldeira.py (novo)
- ArtSource/Caldeira/Caldeira_Ordem.blend (gerado)
- Assets/Art/Environment/Props/Caldeira/Models/Caldeira_Ordem.fbx (gerado)
- .boss/renders/caldeira_*.png (gerados)

Design (Z up, metros, origem no chão no centro da base, frente = -Y):
- Altura total ~1,35 m, pegada ~1,0 x 1,0 m. Silhueta legível de longe: corpo arredondado + chaminé.
- Base: bloco de pedra rústico octogonal/irregular (~0,30 m de altura), cantos chanfrados, levemente rachado/assimétrico (seed fixa).
- Corpo: tanque de latão cilíndrico com tampas abauladas (~0,70 m de diâmetro), 3 cintas de ferro com rebites (pequenos cubos/esferas low poly).
- Frente (-Y): escotilha redonda com moldura de latão grossa + vidro (disco) = núcleo de Éter. Moldura no estilo do pomo da espada (anel + 4 pontas).
- 2 ou 3 canos curvos saindo das laterais e descendo até a base, com flanges.
- Topo: chaminé curta (~0,30 m) com aba, válvula de roda (aro + raios) ao lado e manômetro (disco com mostrador) na lateral.
- Veios: 2-4 tiras finas embutidas no corpo/canos que usam o material de Éter (brilham junto com o núcleo).
- Low poly: cilindros de 10-16 lados, flat shading, total <= 6000 triângulos. Peças podem se interpenetrar (é prop estático), mas nada flutuando.

Materiais (slots com estes nomes exatos, cores base em sRGB):
- Caldeira_Latao  #B08A3A (latão dourado levemente esverdeado)
- Caldeira_Ferro  #3A3D42
- Caldeira_Pedra  #8C8A84
- Caldeira_Eter   #2EE6F0 emissivo (vidro do núcleo + veios)
Um único objeto mesh "Caldeira_Ordem" com os 4 slots (submeshes), UVs simples (smart project) suficientes.

CLI: `"D:\Steam\steamapps\common\Blender\blender.exe" -b --factory-startup --python-exit-code 1 --python ArtSource/Caldeira/build_caldeira.py` ; opção `-- --no-render`.
Renders (Workbench ou Eevee, 1000 px, fundo cinza neutro): caldeira_front.png, caldeira_34.png (3/4 frontal elevado), caldeira_side.png, caldeira_back.png. Imprimir no fim: contagem de triângulos, bounding box em metros.

Rules: determinístico (seed fixa), parâmetros do artista no topo do script em constantes, sem dependências fora do Blender 5.3. Trabalhe sobre a árvore suja do git: há muitas alterações locais preexistentes de outras tarefas, NÃO toque nelas e não rode comandos git que alterem estado. Crie as pastas que faltarem.

Done when: o comando CLI acima termina com exit 0, o FBX existe, os 4 renders existem, triângulos <= 6000 e bounding box ~1,0 x 1,0 x 1,35 m (±0,15).
