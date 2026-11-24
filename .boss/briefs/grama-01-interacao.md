Goal: a grama (MinionsArt, compute) deve se abrir quando qualquer player passa por ela, com volume dos pés à cintura.

Autorização: a árvore de trabalho já tem alterações locais do usuário (inclusive no Player.prefab). Pode trabalhar sobre elas; NÃO toque, reverta nem formate nada fora de Files. Não troque de branch, não faça commit.

Files (só estes):
- Assets/Tools/GrassTool MinionsART/ShaderInteractor.cs
- Assets/Tools/GrassTool MinionsART/GrassComputeScript.cs
- Assets/Tools/GrassTool MinionsART/GrassBlades.compute
- Assets/Prefabs/Characters/Player.prefab (só via API da Unity, ver passo 4)

Rules: marque cada trecho alterado com um comentário "// BRASS SOULS: ..." de uma linha em português (padrão já usado nesses arquivos). Alterações mínimas; não reescreva o resto. Nada de NetworkBehaviour: é efeito só visual, cada cliente desenha a própria grama.

1) ShaderInteractor.cs
   - [ExecuteAlways]; campo novo `public float height = 0f;` (altura do cilindro vertical a partir da origem; 0 = esfera, comportamento antigo).
   - Registro estático: `public static readonly List<ShaderInteractor> All`; OnEnable adiciona (sem duplicar), OnDisable remove.
2) GrassComputeScript.cs
   - Pare de usar FindObjectsOfType para interatores (linha ~426) e o array `interactors`; leia ShaderInteractor.All a cada quadro em SetGrassDataUpdate.
   - Arrays pré-alocados de 100 (limite do shader): Vector4 posições (xyz, w = radius) e Vector4 extras (x = height). Preencha até min(All.Count, 100), ignorando nulos; o resto não importa.
   - Sempre: SetVectorArray("_PositionsMoving", ...), SetVectorArray("_InteractorExtras", ...) e SetFloat("_InteractorsLength", n) — inclusive com n = 0 (hoje o valor antigo fica preso quando a lista esvazia).
3) GrassBlades.compute (laço de interação, ~linha 235)
   - Declare `uniform float4 _InteractorExtras[100];` junto de _PositionsMoving.
   - Ponto do interator = ponto mais próximo do segmento vertical: `float3 c = _PositionsMoving[p].xyz; c.y += clamp(offsetWorldPos.y - c.y, 0, _InteractorExtras[p].x);` e use `c` no lugar de `_PositionsMoving[p].xyz` nas duas contas de distância.
   - Proteja o normalize: direção = playerToVertex / max(length(playerToVertex), 1e-4).
4) Player.prefab — use PrefabUtility.LoadPrefabContents / SaveAsPrefabAsset / UnloadPrefabContents (preserva as alterações locais):
   - Remova os dois ShaderInteractor de Root/Hips/UpperLeg_L/LowerLeg_L/Ankle_L/Ball_L e .../UpperLeg_R/LowerLeg_R/Ankle_R/Ball_R.
   - Adicione um ShaderInteractor no GameObject raiz do prefab: radius = 0.6, height = 1.0.
   - Não mexa no Enemy.prefab nem em nada mais do Player.

Done when (retorne no fim):
- read_console sem erros de compilação C# nem do GrassBlades.compute (force AssetDatabase.ImportAsset do .compute e confira).
- Player.prefab: lista de ShaderInteractor = exatamente 1, no root, radius 0.6, height 1.0.
- git diff --stat mostra mudança só nos 4 arquivos (além do que já estava modificado); git diff do Player.prefab sem outras mudanças além dos componentes de interação.
