# trees-03-blender — árvore estilo LoBeyJon/Genshin modelada no Blender (procedural)

Autorizado trabalhar sobre a árvore suja. Sem git add/commit/checkout/reset. Não use Unity/MCP.
Blender: `D:\Steam\steamapps\common\Blender\blender.exe` (rodar em background: `blender -b --factory-startup --python <script> -- <args>`).
Confira a versão primeiro (APIs de normais personalizadas mudaram no 4.1: auto smooth removido).

## Referência (vídeos "How to Make a Stylized Tree by using Blender and Unity" e "...Ghibli Style", LoBeyJon)
1. Tronco + galhos grossos e curtos que sobem para dentro da copa.
2. Copa = 5–8 "lumps" (metaballs/esferas agrupadas e achatadas, formato de nuvem/couve-flor).
3. Centenas de planos de folha (quads) espalhados na superfície dos lumps, orientados para fora com rotação aleatória
   (como partículas hair renderizadas como objeto, depois aplicadas).
4. TRUQUE PRINCIPAL: as normais de cada quad NÃO são as do quad: são copiadas de uma esfera suave (Data Transfer).
   Versão Ghibli (vídeo 2): cada lump tem sua própria esfera de normais; mistura ~70% esfera do lump + 30% esfera global
   da copa (normal = normalize(posição - centro)), para luz macia e contínua, tipo bola de algodão.
5. Na Unity o shader recorta a folha pelo alpha da textura.

## Entregar
- Script: `ArtSource/Trees/build_genshin_tree.py` (determinístico por seed; parâmetros no topo).
  Pode construir a geometria direto com bmesh (não precisa de metaballs/partículas reais se o resultado for equivalente).
- `ArtSource/Trees/Arvore_Genshin.blend` (salvo pelo script, para o usuário abrir e ajustar).
- FBX em `Assets/Art/Environment/Trees/Models/`:
  - `Arvore_Genshin_A.fbx`: altura total ~6 m, copa ~4,5 m de largura, tronco ~0,35 m de diâmetro na base. 6 lumps.
  - `Arvore_Genshin_B.fbx`: outra seed, mais alta (~7,5 m) e copa um pouco mais aberta/assimétrica. 7–8 lumps.
  Cada FBX com 2 objetos: `Trunk` (low poly, ~300–800 tris, normais suaves) e `Leaves` (~500–800 quads, tamanho
  0,9–1,4 m, cada quad UV 0–1 inteiro, normais personalizadas exportadas). Pivô na base do tronco, Y para cima na Unity
  (eixos de exportação: forward -Z, up Y, apply transform), escala 1 = metro.
  Guarde também em vertex color R dos quads a "oclusão" do lump (0,6 no fundo/dentro da copa -> 1 no topo/fora),
  para o shader escurecer o interior.
- Textura do tufo: `ArtSource/Trees/generate_leaf_texture.py` (numpy+Pillow, Python do sistema) gerando
  `Assets/Art/Environment/Trees/Textures/Leaf_Cluster.png` 512x512 RGBA: tufo de 6–10 folhas pontudas estilizadas
  (formato de folha de carvalho/oval pontuda, bordas limpas, sem serrilhado de pixel), RGB em tons de cinza claro
  (o shader dá a cor) com veio central sutil; alpha binário/antialias leve; margem transparente nas bordas.
  Fundo transparente com RGB preenchido pela cor média (evita borda escura no mip).
- Não crie .meta (a Unity gera). Não toque em nada de `Assets/Art/Models/arvore_tutorial_lit.fbx` (árvore do usuário).

## Verificação
Rode os scripts; renderize uma prévia de cada árvore com Workbench/Eevee (luz de lado, fundo azul claro, normais
personalizadas visíveis com shading suave) em `.boss/renders/genshin_tree_A.png` e `_B.png`. A copa deve parecer
uma nuvem fofa iluminada como esfera, com borda recortada em folhas — não granulada.
Reporte contagem de tris/quads, dimensões e caminhos.
