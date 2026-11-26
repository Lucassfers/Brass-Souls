# Contexto comum — otimização de desempenho (24/11/2026)

Projeto Unity 6000.0.70f1, URP 17.3 (Forward+), Netcode for GameObjects 2.11.
Branch: `feat/otimizacao-de-desempenho` (não troque de branch).

## Alterações já presentes no working tree (CONHECIDAS e AUTORIZADAS pelo usuário; preserve, não altere, não pare por causa delas)
- `.boss/` (PLAN.md, briefs, logs, renders) e `.claude/settings.local.json`.
- `.meta` de texturas alterados pelo brief otim-02: `Assets/Art/UI/BrassSouls/Sprites/HUD/*.png.meta`,
  `Assets/Art/Environment/Textures/Stone_Floor_*.png.meta`, `Assets/Synty/PolygonGeneric/Textures/**.png.meta`.
- Arquivos criados/alterados pelos briefs otim-NN anteriores ao seu (veja `.boss/PLAN.md`, seção "Otimização de desempenho").

## Regras
- Mexa só nos arquivos listados em "Files" do seu brief. Nada de commit, push, `git add`, reset, checkout, stash.
- Nunca altere `Library/`, `Temp/`, `Logs/`, `obj/`. Não instale pacotes. Não salve cenas (.unity) salvo se o brief mandar.
- Anote no relatório o valor ANTIGO e o NOVO de todo campo de asset que alterar.
- Unity Editor: das ferramentas unityMCP só `execute_code` funciona para você. Faça tudo em C# de Editor por ela
  (AssetDatabase, PrefabUtility, ModelImporter, QualitySettings...). `ready_for_tools: false` ou `stale_status` em
  `mcpforunity://editor/state` NÃO bloqueia: confira `EditorApplication.isCompiling` / `isPlaying` via `execute_code`.
  Depois de criar/alterar .cs: `AssetDatabase.Refresh()` e, em outra chamada, `EditorUtility.scriptCompilationFailed`.
- Não entre em Play Mode. Medições em jogo e capturas são feitas pelo Claude depois.
- Textos visíveis ao jogador e comentários em português, com acentos.

## Linha de base (Scene_World_02, host, Game view 3840x2160, nível "PC")
11,29 M triângulos; 5.267 draw calls; 4.593 batches; 1.051 shadow casters; CPU main ~10,6 ms; render thread ~3,8 ms.
Causa nº 1: 1.424 árvores do terreno (prefabs `Assets/Art/Environment/Trees/Arvore Genshin A/B/C.prefab`) com LODGroup
de UM nível (6–7 mil tris, filhos Trunk + Leaves) visíveis até 220 m = 9,3 M tris.

## Relatório final (fim da sua resposta, curto)
Arquivos alterados/criados; valores antigos -> novos; o que verificou e o resultado; o que não conseguiu fazer.
