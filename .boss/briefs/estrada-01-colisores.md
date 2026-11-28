Autorização: a árvore de trabalho tem alterações locais de outras tarefas (inclusive na Scene_World_02). Pode trabalhar sobre elas, mas não mexa nelas. Não faça commit.

Goal: o player afunda o pé na estrada principal da Scene_World_02 porque as peças de estrada não têm colisor
(pavimento 0,14–0,24 m acima do terreno; o player pisa no Terrain). Adicionar MeshCollider em cada peça, igual à
`SM_Ponte_Estrada`, que já tem um.

Unity: use SÓ unityMCP `execute_code`. NUNCA entre em Play. Não altere FBX, .meta, materiais nem outros objetos.
Antes de tudo confira `EditorApplication.isPlaying == false` e `isCompiling == false`; se estiver em Play, pare e reporte.
ready_for_tools:false com stale_status não bloqueia.

1. Cena ativa deve ser `Assets/Scenes/Scene_World_02.unity`. Se `scene.isDirty` for true ANTES de você mexer, pare e reporte
   (não salve alterações do usuário que não são suas).
2. Copie o arquivo da cena para `.boss/estrada/cena-antes.unity` (cópia de arquivo, para eu comparar depois).
3. Para cada filho DIRETO de `Mapa Novo/Vila Steampunk/Estradas` (são 39; NÃO os netos `*_Vegetacao`):
   - se já tiver algum Collider, pule e anote;
   - senão `Undo.AddComponent<MeshCollider>`, `convex = false`, `sharedMesh = MeshFilter.sharedMesh`.
   O sharedMesh tem de ser a malha do FBX em `Assets/Art/Models/Vilarejo/Estrada/` (confira com AssetDatabase.GetAssetPath);
   se for outra coisa (ex.: "Combined Mesh"), pare e reporte.
4. `EditorSceneManager.SaveScene(scene)`.
5. Verificação: para cada peça, raycast para baixo de (centro do renderer.bounds + 1 m em Y), 3 m, máscara Default,
   QueryTriggerInteraction.Ignore. Anote nome, collider atingido e `hit.point.y - transform.position.y`.
   Grave tudo (lista de peças, pulos, raycasts) em `.boss/estrada/colisores.txt`.

Done when: 39 peças com MeshCollider apontando para a malha do FBX; cena salva; em todos os raycasts o collider atingido é a
própria peça (não o `Terreno`) com altura relativa entre 0,05 e 0,30 m (peças `_Destruida` podem dar menos onde há buraco:
anote, não corrija); nenhum outro arquivo alterado além da cena e de `.boss/estrada/`.
