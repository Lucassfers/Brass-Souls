Goal: remover da Caldeira da Ordem os puffs de partícula ("Vapor Baforadas"), mantendo o volume da boca e o seu pulso no ritmo das baforadas exatamente como estão.

AUTORIZAÇÃO: árvore de trabalho suja com trabalho do usuário; pode trabalhar sobre ela. Não faça commit/stash/checkout/restore.

Files (só estes):
- Assets/Scripts/Environment/CaldeiraVisual.cs
- Assets/Prefabs/Interactable Objects/Caldeira da Ordem.prefab (SÓ pela Unity, via execute_code)
- Apagar (pela Unity, AssetDatabase.DeleteAsset): Assets/Art/Environment/Shaders/VaporPuff.shader e Assets/Art/Environment/Props/Caldeira/Materials/Caldeira_Vapor_Puff.mat (foram criados nesta tarefa, não estão no git)

CaldeiraVisual.cs:
- Remover o campo vaporBaforadas e o campo puffsPorBaforada, e todo código que emite/para/limpa partículas desse sistema (Emit, EmitParams, Play/Stop/Clear de vaporBaforadas).
- MANTER: intervaloBaforada, chancePausa, vaporOcioso, o agendamento (proximaBaforada, baforadasDePartida, as 3 de partida a 0,3 s), tempoPulso e o pulso do volume (_Burst = max(ignição, pulso); _Fade = vaporFade * lerp(vaporOcioso, 1, pulso)). O método Baforada(float tamanho) passa a só zerar tempoPulso (o parâmetro tamanho pode sair se ficar sem uso).
- Nada mais muda.

Prefab (PrefabUtility.LoadPrefabContents/SaveAsPrefabAsset/UnloadPrefabContents): apagar o GameObject "Vapor Baforadas" (filho de Caldeira_Fumaca_Chamine). Não mexer em "Vapor Volumetrico" nem em outros objetos/valores.

Unity (unityMCP, SOMENTE via execute_code; ignore ready_for_tools/stale_status; use EditorApplication.isCompiling): Refresh; console sem erro C#; conferir que o prefab não tem mais "Vapor Baforadas", nem referência faltando (Missing) no CaldeiraVisual, e que nenhum outro asset referencia Caldeira_Vapor_Puff.mat antes de apagar (AssetDatabase.GetDependencies nos prefabs/cenas não é necessário além do prefab da caldeira). Não abra nem salve cenas.

Done when: compila sem erro; prefab sem "Vapor Baforadas"; shader e material de puff apagados (com .meta); git status sem mudanças fora da lista.
