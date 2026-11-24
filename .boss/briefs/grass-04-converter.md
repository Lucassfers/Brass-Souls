Goal: ferramenta de Editor que troca a grama antiga do Terrain (detalhes Grass1-4, PolyNext) da Scene_World_02 por grama da ferramenta MinionsArt (GrassComputeScript), nas mesmas áreas, com densidade de campo cheio.

Autorização: há alterações locais preexistentes; trabalhe sobre elas. Sem commit, sem trocar branch. NÃO use ferramentas da Unity/MCP: só escreva o script; o Claude o executa.

Files (só este): `Assets/Art/Environment/Grass/Editor/GrassFromTerrainDetails.cs` (criar; pasta Editor = assembly de editor).

Contexto (leia antes):
- `Assets/Tools/GrassTool MinionsART/GrassComputeScript.cs`: lista de pontos `SetGrassPaintedDataList` (List<GrassData>), `Reset()` reconstrói; `GrassData { Vector3 position; Vector3 normal; Vector2 length; Vector3 color; }`.
- `GrassPainterWindow.cs` (mesma pasta): veja como o pincel preenche `length` (largura/altura, ver sizes da ferramenta) e `color`, e como ele marca a cena suja/Undo. Imite exatamente essa convenção.
- Terrain da cena: "Terreno", TerrainData `Assets/Scenes/Scene_World_02/Terrain_Mapa_Novo.asset`, 400x400 m, detailResolution 1024; protótipos 0-4 = Stone1-5 (MANTER), 5-8 = Grass1-4 (REMOVER). Cobertura atual da grama antiga ≈ 88.680 células ≈ 13.500 m².

Interface: menu `Tools/Brass Souls/Grama/Converter grama do Terrain` com uma janela simples (EditorWindow ou diálogo) com: `spacing` (m, padrão 0.55), `jitter` (0..1, padrão 0.8), `maxPoints` (padrão 60000), `keepExistingPoints` (padrão true), botão "Converter". Também um método `public static string Convert(float spacing, float jitter, int maxPoints, bool keepExisting)` que faz tudo e devolve um relatório (para o Claude chamar por reflexão).

Comportamento de Convert:
1. Achar na cena ativa o Terrain e o GrassComputeScript (erro claro se faltar um deles).
2. Máscara: célula de detalhe coberta se qualquer protótipo cujo nome do mesh/prefab começa com "Grass" tiver valor > 0.
3. Amostrar em grade de `spacing` metros sobre a área do terreno com jitter determinístico (System.Random seed fixa); manter o ponto se a célula de detalhe correspondente estiver na máscara. Altura por `terrain.SampleHeight` + posição do terreno; normal por `terrainData.GetInterpolatedNormal`. Descartar pontos com inclinação > 40°.
4. Se exceder `maxPoints`, aumentar spacing em 10% e repetir até caber.
5. `length` e `color` como o pincel faria com o preset atual (pequena variação aleatória de cor/altura, como o pincel). 
6. Se keepExisting, manter os pontos atuais e não adicionar pontos novos a menos de spacing*0.5 de um existente (use um hash espacial simples, não O(n²)).
7. Registrar Undo (terrainData e o componente), zerar as camadas de detalhe dos protótipos Grass*, depois remover esses protótipos de `terrainData.detailPrototypes` mantendo os Stone (reatribuir as camadas de detalhe dos Stone na ordem certa, pois remover protótipos reindexa). EditorUtility.SetDirty(terrainData), marcar a cena suja. NÃO salvar cena nem assets.
8. Chamar `Reset()` do GrassComputeScript para reconstruir.
9. Relatório: pontos antes/depois, spacing final, área coberta, protótipos removidos, camadas Stone preservadas (soma antes = depois).

Rules: C# compatível com Unity 6; sem pacotes novos; só o arquivo listado; comentários em português, curtos.

Done when: o arquivo existe e não usa APIs inexistentes (confira os nomes contra GrassComputeScript.cs/GrassPainterWindow.cs); relatório curto do que fez.
