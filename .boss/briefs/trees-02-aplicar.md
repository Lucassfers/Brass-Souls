# trees-02-aplicar — trocar árvores do terreno pelas anime

Autorizado trabalhar sobre a árvore suja. Sem git add/commit/checkout/reset. Faça TUDO via a ferramenta unityMCP `execute_code`
(C# no Editor). Outras ferramentas do unityMCP são rejeitadas. Se mcpforunity://editor/state disser ready_for_tools:false
com stale_status, isso NÃO bloqueia: confira EditorApplication.isCompiling/isPlaying e prossiga.

A cena Assets/Scenes/Scene_World_02.unity já está aberta (se não estiver, abra com EditorSceneManager.OpenScene).
No Terrain "Terreno" (TerrainData Assets/Scenes/Scene_World_02/Terrain_Mapa_Novo.asset), troque SOMENTE o campo prefab
dos 3 tree prototypes, mantendo índices, instâncias, bendFactor e navMeshLod:
- [0] Tree1 -> Assets/Art/Environment/Trees/Arvore Anime Redonda A.prefab
- [1] Tree2 -> Assets/Art/Environment/Trees/Arvore Anime Redonda B.prefab
- [2] Tree3 -> Assets/Art/Environment/Trees/Pinheiro Anime.prefab
Depois: terrainData.RefreshPrototypes(); terrain.Flush(); EditorUtility.SetDirty(terrainData); AssetDatabase.SaveAssets().
NÃO salve a cena (não é necessário; o TerrainData é um asset separado). Não altere mais nada.
Confirme lendo de volta os caminhos dos 3 prefabs e treeInstanceCount (deve continuar 535).
