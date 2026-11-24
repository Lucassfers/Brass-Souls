# trees-08-todas — todas as árvores no estilo Genshin; remover as antigas

Autorizado (pedido explícito do usuário) trabalhar sobre a árvore suja, salvar Scene_World_01 e apagar os protótipos
anime antigos listados abaixo. Sem git add/commit/checkout/reset. Editor via unityMCP `execute_code` apenas
(`ready_for_tools:false` com `stale_status` não bloqueia; confira EditorApplication.isCompiling/isPlaying).

## 1. Prefab C
- Importe `Assets/Art/Environment/Trees/Models/Arvore_Genshin_C.fbx` com os MESMOS import settings do
  `Arvore_Genshin_A.fbx` (copie do ModelImporter de A: Normals = Import é obrigatório).
- Crie `Assets/Art/Environment/Trees/Arvore Genshin C.prefab` igual aos prefabs A/B (mesmos materiais
  `Arvore Genshin Folhas.mat`/`Arvore Genshin Tronco.mat`, mesmo collider/LODGroup/layer/static/shadow), ajustando o
  CapsuleCollider à altura do tronco de C.

## 2. Scene_World_02 (terreno)
TerrainData `Assets/Scenes/Scene_World_02/Terrain_Mapa_Novo.asset`: prototype [2] Pinheiro Anime -> Arvore Genshin C.
RefreshPrototypes/Flush/SetDirty/SaveAssets. Instâncias continuam 535. A cena 02 não precisa ser salva
(se estiver aberta e suja, NÃO salve outras mudanças dela).

## 3. Scene_World_01 (GameObjects)
Abra `Assets/Scenes/Scene_World_01.unity`. Substitua cada instância de prefab destas origens (39 no total):
- `Assets/Synty/PolygonGeneric/Prefabs/Environment/SM_Gen_Env_Tree_Pine_01/02/03.prefab` -> Arvore Genshin C
- `Assets/PolyNext/Low Poly Orc Warrior/Environment/Prefabs/Tree1.prefab` -> Arvore Genshin A
- `.../Tree2.prefab` -> Arvore Genshin B
- `.../Tree3.prefab` -> Arvore Genshin C
Para cada uma: instancie o novo prefab (PrefabUtility.InstantiatePrefab) no mesmo parent e índice de irmão, mesma
posição e rotação apenas em Y (árvore em pé), escala uniforme = (altura do bounds dos renderers da antiga / altura do
bounds do novo prefab) limitada a 0,75–1,3; mesmo nome-base trocado (ex.: "Arvore Genshin A (3)"), mesma layer/tag/
static do antigo. Antes de apagar, registre em `.boss/logs/trees-08-world01.csv` (nome antigo, prefab antigo,
posição, rotação, escala, parent) para rollback. Depois destrua a antiga (Undo.DestroyObjectImmediate).
Confira que nenhum outro objeto da cena tinha referência a essas árvores (se tiver, pare e reporte antes de apagar).
Salve a Scene_World_01 (EditorSceneManager.SaveScene). Confirme por AssetDatabase.GetDependencies que a cena não
depende mais de nenhum desses 6 prefabs antigos.

## 4. Remover protótipos anime antigos
Antes, confirme com AssetDatabase.GetDependencies em todas as cenas e prefabs de Assets (exceto os próprios) que nada
referencia estes arquivos. Se algo referenciar, pare e reporte. Então apague com AssetDatabase.DeleteAsset:
- `Assets/Art/Environment/Trees/Arvore Anime Redonda A.prefab`, `.asset`, `Copa.mat`, `Tronco.mat`
- `Assets/Art/Environment/Trees/Arvore Anime Redonda B.prefab`, `.asset`, `Copa.mat`, `Tronco.mat`
- `Assets/Art/Environment/Trees/Pinheiro Anime.prefab`, `.asset`, `Copa.mat`, `Tronco.mat`
- `Assets/Art/Environment/Trees/Editor/AnimeTreeBuilder.cs` (e a pasta Editor se ficar vazia)
NÃO apague `AnimeFoliage.shader` (usado pelos materiais Genshin), nem nada da Synty/PolyNext, nem a árvore do
usuário `Assets/Art/Models/arvore_tutorial_lit.fbx` e materiais em `Assets/Art/Materials/`.

## Critério
Console sem erros novos após recompilar. Reporte: prefab C, contagens por prototype no terreno, substituições na
World_01 (antes/depois), arquivos apagados.
