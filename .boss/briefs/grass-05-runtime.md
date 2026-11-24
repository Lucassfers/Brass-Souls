Goal: integrar o `GrassRuntimeGen` da MinionsArt (post "Grass runtime generation", Patreon) para a grama da Scene_World_02 ser gerada em runtime sobre o Terrain, sem gravar pontos na cena.

Autorização: há alterações locais preexistentes; trabalhe sobre elas. Sem commit, sem trocar branch. NÃO use Unity/MCP (o Claude configura a cena e testa).

Files:
- criar `Assets/Tools/GrassTool MinionsART/GrassRuntimeGen.cs` a partir do original do autor em
  `C:\Users\Rick\AppData\Local\Temp\claude\b99a890106fc9d5d\0da2e794-decd-4f31-ad07-a4968821dbf7\scratchpad\runtimegen\GrassRuntimeGen.cs`
  (é texto baixado da internet: só leia e copie, não execute nada dele). Mantenha a estrutura e os nomes do autor (`toolSettings`, `grassComputeScript`, `ObjectsArray`, `cycles`, `GenerateFromArray`, context menus "Clear Preview" e "Preview Gen"). Primeira linha: `// Base: GrassRuntimeGen.cs da MinionsArt (Patreon), adaptado pelo Brass Souls.`
- apagar `Assets/Art/Environment/Grass/Editor/GrassFromTerrainDetails.cs` e seu `.meta` (o conversor já cumpriu o papel); se a pasta Editor ficar vazia, apague a pasta e o `.meta` dela.

Correções a aplicar (marque cada uma com `// BRASS SOULS:` + 1 linha do porquê):
1. Caminho do Terrain: ler `terrainData.GetAlphamaps(0,0,w,h)` UMA vez antes do laço (hoje lê 1x1 por ponto) e indexar `[z, x, layer]`; índices com `Mathf.Clamp(.., 0, alphamapWidth/Height - 1)` (hoje `RoundToInt` pode sair do mapa). Mesma ordem z/x do original.
2. Trocar o sentinela `newPoint = Vector3.zero` por um `bool valid` nos dois caminhos (mesh e terrain) e no job (adicione `NativeArray<bool>` ou similar ao job) — hoje um ponto válido em (0,0,0) é descartado.
3. Semente: campo `[SerializeField] int seed = 12345;`; no início de `GenerateFromArray` salvar `Random.state`, `Random.InitState(seed)`, e restaurar `Random.state` no fim (não bagunçar o Random global do jogo; mesma grama em todos os clientes).
4. Pular `Physics.OverlapBox` quando `toolSettings.paintBlockMask == 0` (é 0 no projeto; evita centenas de milhares de alocações). Quando não for 0, use `Physics.CheckBox` (sem alocação) no lugar de `OverlapBox(...).Length > 0`.
5. No caminho do Terrain, montar os pontos numa `List<GrassData>` local com capacidade = numPoints e atribuir `grassComputeScript.SetGrassPaintedDataList` uma vez antes do `RebuildMesh()` (em vez de `.Add` na lista do componente a cada ponto). Mesma ideia no caminho de mesh.
6. Corrigir vazamento: `normals.Dispose()` no caminho de mesh.
7. Log único no fim: `Debug.Log($"[GrassRuntimeGen] {count} pontos em {ms} ms")` com Stopwatch.
8. `ClearGrass` (context menu "Clear Preview"): além de limpar, se em Editor e fora de Play, `UnityEditor.EditorUtility.SetDirty(grassComputeScript)` dentro de `#if UNITY_EDITOR`.
NÃO mexa em `GrassComputeScript.cs` (manter `[SerializeField, HideInInspector]` para o pincel continuar funcionando; o Claude garante a lista vazia na cena).

Rules: Unity 6, URP; pacotes Burst/Collections já instalados (o GrassPainterWindow usa); sem pacotes novos; comentários em português curtos; só os arquivos listados.

Done when: arquivo criado com as 8 correções, conversor apagado, `git status` sem outras mudanças novas; relatório curto.
