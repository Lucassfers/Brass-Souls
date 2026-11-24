Goal: tirar a árvore de cima do "Caminho Casa Leste 1" e fazer a grama de runtime crescer rente à borda das pedras dos caminhos curvos
(hoje sobra 0,5–1,5 m de terra sem grama em volta deles).

Contexto: árvore de trabalho com alterações locais do usuário; você está autorizado a trabalhar sobre elas (não reverta nada).
A Unity está fora do Play Mode (cena aberta: Scene_Main_Menu_01). Use o unityMCP; abra `Assets/Scenes/Scene_World_02.unity` quando precisar
da cena e reabra o menu no fim. Terreno "Terreno" em (-206.5, -10, -171), 400 x 60 x 400, TerrainData
`Assets/Scenes/Scene_World_02/Terrain_Vila_Steampunk.asset`, alphamap 512 (camadas 0 Grass A, 1 Dirt B, 2 Grass B, 3 Dirt A).
O Terrain desenha o texel i no ponto normalizado i/(res-1) (passo s = 400/511 = 0,7828 m).

Files (só estes):
- `Assets/Tools/GrassTool MinionsART/GrassRuntimeGen.cs`
- `Assets/Scenes/Scene_World_02/Terrain_Vila_Steampunk.asset` (árvores + alphamap)
- backup em `UIReview/Backup/Terrain_Vila_Steampunk_antes_caminhos.asset` (copie ANTES de mexer; UIReview/ é ignorada pelo git)

1. Código (`GrassRuntimeGen.cs`, só o laço de geração no TERRENO e `GetRandomPointOnTerrain`), no estilo dos trechos "BRASS SOULS":
   - Problema: o índice do alphamap é `RoundToInt(u * alphamapWidth)` (vizinho mais próximo e desalinhado ~meio texel do que o Terrain desenha).
   - `GetRandomPointOnTerrain` passa a devolver coordenadas contínuas de texel: `fx = u * (alphamapWidth - 1)`, `fz = v * (alphamapHeight - 1)`
     (limitadas a [0, w-1] / [0, h-1]) no lugar de `terrainx/terrainz`. A ordem e a quantidade de chamadas a `Random` NÃO mudam (a semente fixa tem de
     reproduzir a mesma grama em todos os clientes).
   - Função estática pequena que amostra uma camada de `maps[z, x, layer]` com interpolação bilinear nos 4 texels vizinhos (cuidado na borda).
   - No laço, `layerBlocking` e `layerFading` usam o valor bilinear de cada camada no lugar do texel único. Nada mais muda.
   - Comentário de uma linha: bilinear alinhado ao Terrain deixa o corte da grama seguir a borda pintada abaixo de um texel.
   - Compile e confira o Console sem erros.
2. Backup do TerrainData (arquivo .asset) para `UIReview/Backup/Terrain_Vila_Steampunk_antes_caminhos.asset`.
3. Árvore: a instância 709 do TerrainData ("Arvore Genshin A", em mundo ≈ (8.35, 0, 5.51)) está com o tronco em cima do "Caminho Casa Leste 1".
   Mova-a (SetTreeInstance, mesma escala/cor/rotação, y pela altura do terreno) para o primeiro ponto válido andando na perpendicular ao caminho
   (teste os dois lados, passos de 0,25 m, até 6 m), onde: distância 2D do tronco à pegada de qualquer caminho/estrada >= 1,8 m; >= 2,5 m de
   qualquer outra árvore do terreno; nenhum collider que não seja do Terrain num OverlapSphere(r 1,2, centro y+1,2) (casas etc.).
   Sem ponto válido: remova a instância e relate. Relate a posição final. Termine com `terrain.Flush()`.
4. Splat em rampa nos caminhos curvos (os 11 filhos de `Mapa Novo/Vila Steampunk/Caminhos Curvos`; NÃO as estradas `SM_Estrada_*`):
   - Pegada de cada caminho: rasterize os triângulos virados para cima (normal.y > 0,5, em mundo) da malha (sharedMesh x localToWorld) numa grade
     2D de 0,1 m, depois um fechamento (dilata e erode) de 0,3 m para tapar as frestas entre as pedras. Pegada das estradas: mesma coisa para os
     renderers `SM_Estrada_*` (só para proteger, ver abaixo).
   - Distância assinada d (m) de cada centro de texel até a borda da pegada dos caminhos (negativa dentro), pela grade de 0,1 m.
   - Para cada texel com d < 2,5 m que NÃO esteja a menos de 2,5 m da pegada de uma estrada: Dirt B = clamp01(0.5 + (0.1 - d) / (2 * s)).
     O resto (1 - Dirt B) vai para as outras camadas na proporção que o texel já tinha nelas; se elas somavam ~0, use a proporção Grass A/Grass B
     do texel de grama pura (Dirt B < 0,05 e Dirt A < 0,05) mais próximo (busca até 6 texels; sem candidato, tudo em Grass A).
     Assim a linha de 0,5 (onde a grama é bloqueada, `layerBlocking` Dirt B = 0,5) fica 0,1 m fora da borda das pedras.
   - Texels perto de estrada e todo o resto do mapa ficam intactos. Relate quantos texels mudaram.
   - Prova: para o "Caminho Casa Leste 1", na área x ∈ [-1, 17], z ∈ [-1, 14], amostre a cada 0,2 m o valor bilinear de Dirt B (mesma fórmula do
     código novo) e imprima um mapa ASCII (P = dentro da pegada, '#' = bloqueado fora da pegada, 'x' = NÃO bloqueado dentro da pegada, '.' = grama).
     Relate a maior distância de um ponto '#' até a pegada e quantos 'x' existem (esperado: '#' só até ~0,3 m da borda, quase nenhum 'x').
5. Salve os assets, reabra `Scene_Main_Menu_01`, confira `git diff --stat ProjectSettings/` (sem mudanças; se houver, restaure).

Rules: não mexa em mais nada (cena, prefabs, estradas, outros scripts); sem scripts novos no projeto (use execute_code para o trabalho de Editor);
sem commit; Console sem erros novos. Não entre em Play Mode.
Done when: compila sem erro; árvore 709 fora do caminho (posição relatada); mapa ASCII e números do passo 4; backup feito;
`git diff -- "Assets/Tools/GrassTool MinionsART/GrassRuntimeGen.cs"` pequeno e só com o descrito.
