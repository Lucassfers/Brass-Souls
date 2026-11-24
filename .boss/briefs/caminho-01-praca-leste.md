Goal: o caminho até a Casa Grande deve sair da ponta do toco de rua do braço leste da praça intacta (hoje o toco termina no capim), e o splat do terreno deve acompanhar os caminhos novos.

Autorização: a árvore de trabalho já tem alterações locais do usuário (cenas, prefabs, scripts, assets novos). Pode trabalhar sobre elas; NÃO toque, reverta nem formate nenhum arquivo fora de Files. Não troque de branch, não faça commit.

Files (só estes podem mudar):
- Assets/Art/Models/Vilarejo/Estrada/Gerados/SM_Caminho_Casa_Praca_Leste.asset (regerado pelo script; não editar à mão)
- Assets/Scenes/Scene_World_02/Terrain_Vila_Steampunk.asset (só o alphamap, via API da Unity)
- Backup: UIReview/Backup/Terrain_Vila_Steampunk.asset (pasta ignorada pelo git)
Nenhuma cena, prefab ou script do projeto muda. Não salve a cena.

Passo 1 — malha (terminal):
  python -I "C:\Users\Rick\AppData\Local\Temp\claude\b99a890106fc9d5d\728a9f4d-9c7d-424c-890d-f978bae97e18\scratchpad\caminhos_queimado.py" SM_Caminho_Casa_Praca_Leste
  Deve imprimir "SM_Caminho_Casa_Praca_Leste vertices N ..." e alterar só esse .asset.

Passo 2 — Unity (unityMCP, execute_code). O Editor está em Play Mode com o usuário; NÃO saia do Play Mode, não mexa em seleção/câmera/objetos da cena. Só você usa o Editor agora.
  a) Copie o arquivo do TerrainData para UIReview/Backup/ (System.IO.File.Copy) ANTES de alterar.
  b) AssetDatabase.ImportAsset do .asset da malha regerada (e AssetDatabase.Refresh()).
  c) Terreno: Terrain.activeTerrain (nome "Terreno"), pos (-206.5,-10,-171), size 400x60x400, alphamap 512x512 (0,78 m/texel).
     Camadas: 0 Grass A, 1 Dirt B, 2 Grass B, 3 Dirt A. Leia tudo com GetAlphamaps(0,0,512,512), altere em memória, grave com SetAlphamaps uma vez.
     Distância = distância no plano XZ do centro do texel até a polilinha.
  d) RESTAURAR GRAMA nos traçados antigos (fazer antes do passo e). Polilinhas antigas (x,z mundo):
     - leste antigo: (11.1,56.1) (9.1,56.0) (7.3,55.2) (5.5,54.4) (3.6,53.8) (2.6,53.4)
     - queimado 2 antigo: (12.5,108.4) (12.7,106.4) (12.4,104.4) (11.9,102.5) (11.3,100.6) (10.8,98.7) (9.8,96.9) (9.5,96.5)
     - queimado 3 antigo: (27.7,109.0) (27.4,107.1) (25.8,106.0) (24.0,105.0) (22.3,104.0) (20.6,103.0) (18.9,101.9) (17.2,100.8) (15.6,99.7) (13.9,98.6) (12.2,97.6) (10.4,96.6)
     Um texel só é restaurado se TODAS valerem:
       - distância à polilinha antiga <= 2,0 m;
       - distância a TODAS as linhas centrais atuais > 2,2 m (linhas centrais = de cada GameObject ativo da cena com MeshFilter cuja malha esteja em Assets/Art/Models/Vilarejo/Estrada/Gerados/: pegue a submalha 0, vértices em pares (2i, 2i+1), centro = média do par + transform.position);
       - Dirt A + Dirt B >= 0,5 hoje;
       - fora dos bounds XZ (renderer.bounds, expandidos 0,3 m) de qualquer renderer ativo cujo GameObject (ou pai) tenha nome começando com "SM_Estrada", "SM_Ponte" ou "SM_Casa";
       - existe vizinho de grama: entre os texels num raio de 4 m com Dirt A + Dirt B < 0,1 e que não estejam também marcados para restaurar. Se não houver nenhum, deixe o texel como está.
     Peso novo = média dos 4 pesos desses vizinhos de grama (calcule as médias a partir do mapa ORIGINAL, não do já alterado).
  e) PINTAR TERRA (Dirt B = 1, demais 0) nos texels a <= 2,0 m da linha central dos caminhos: SM_Caminho_Queimado_2, SM_Caminho_Queimado_3, SM_Caminho_Queimado_4 e SM_Caminho_Casa_Praca_Leste (linha central pelo mesmo método da submalha 0).
  f) EditorUtility.SetDirty(terrainData); AssetDatabase.SaveAssets().

Done when (retorne estes números no fim da resposta):
  - Contagem de texels restaurados e pintados.
  - GetAlphamaps nestes pontos, os 4 pesos de cada:
    terra esperada (Dirt B ~1): (8.6,104.0) (9.0,108.6) (16.6,99.4) (10.3,96.4) (8.2,53.4) (7.1,52.2) (9.0,55.0)
    grama esperada (Dirt < 0,1): (5.5,54.4) (4.6,54.1)
  - git status --short mostra mudança só em SM_Caminho_Casa_Praca_Leste.asset e Terrain_Vila_Steampunk.asset (além do que já estava modificado antes).
  - read_console sem erros novos.
