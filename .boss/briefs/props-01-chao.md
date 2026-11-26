# props-01 — assentar no chão os props que estão flutuando (Scene_World_02)

Projeto `D:\Programacao\BrassSouls`, branch `feat/otimizacao-de-desempenho` (NÃO troque). A árvore tem alterações locais de outras
tarefas: CONHECIDAS e AUTORIZADAS; não mexa nelas nem pare por causa delas. Nada de commit/push/add/reset/checkout/stash. Nunca
altere `Library/`, `Temp/`, `Logs/`, `obj/`. Não instale pacotes. Nada de scripts novos no projeto.

Unity Editor: das ferramentas unityMCP só `execute_code` funciona para você; faça tudo em C# de Editor por ela. Compilador pode ser
C# 6 (sem funções locais, use `UnityEngine.Object`). `ready_for_tools: false`/`stale_status` NÃO bloqueia: confira
`EditorApplication.isCompiling`/`isPlaying`. O editor ESTÁ em Play (usuário testando): saia (`EditorApplication.isPlaying = false`),
espere sair, e só então mexa. Em Play os meshes estão em static batching (vértices vazios) — trabalhe em Edit mode.

## Problema (reclamação do usuário com captura)
"Arrume esses props que estão flutuando." O Claude mediu (lowest vertex − chão): os props colocados no root `História da Demo` foram
posicionados com o pivô na altura errada e ficam 5–28 cm no ar. Capturas atuais: `UIReview/Visual/props/antes_0..6.png`.

## Alvos (caminhos na cena)
A. `História da Demo/Vila Queimada`: todo filho direto que tem MeshRenderer na própria hierarquia:
   - pilhas `Tábuas queimadas N.0`..`N.4` (N=1,2,3) = UM GRUPO por N; movem junto (mesmo delta) `Fogo residual N`, `Luz do fogo N`,
     `Fumaça da casa N`. O delta do grupo vem da união das 5 tábuas.
   - os 4 conjuntos `SM_Gen_Prop_Crate_01`/`SM_Gen_Prop_Sack_01`/`SM_Gen_Prop_Barrel_Wood_01`/`SM_Gen_Prop_Plank_02`; ANTES de medir,
     os 4 `SM_Gen_Prop_Crate_01` (euler z=77, caixote tombado de lado mas inclinado no ar) passam a z=90 (mantenha x/y).
   - `SM_Gen_Prop_Table_01`, `SM_Gen_Prop_Chair_01`, `SM_Gen_Prop_Potion_01`, `Frasco abandonado 1..6`, `Rastro de correntes 1..6`.
B. `História da Demo/Acampamento`: só os 4 `SM_Gen_Prop_Bottle_03` (garrafas caídas no chão perto dos carrinhos).
C. `História da Demo/Arena`: `Corrente do Guardião *` (8).
D. `História da Demo/Pontos de História`: só os filhos com MeshRenderer das notas (ex.: `Nota - Casa/Fita de cabelo 1`, `2`,
   `Nota - Bilhete/SM_Gen_Prop_Papers_01`, e outros filhos-malha equivalentes). NÃO mova a raiz da nota (tem o gatilho de interação).
E. `Mapa Novo/Vila Steampunk/Vila (spawn)/SM_Cerca_Madeira` as 2 instâncias perto de (19.0, *, 27.1) e (19.0, *, 30.2);
   `Mapa Novo/Estruturas/Acampamento Orc/SM_Gen_Prop_Crate_01` perto de (-37.3, *, 85.6).
NÃO TOCAR: `Frasco de alma - carrinho *` (apoiados no ouro/na caçamba), `Máquina de extração`, `Plinto de alma *`,
`Batedor da Ordem`, `Éter no frasco*`, casas/estradas, qualquer coisa fora desta lista.

## Como medir (igual para todos)
1. Colisores temporários: para cada alvo, todo MeshRenderer+MeshFilter da cena cujo bounds cruza o bounds do alvo expandido 1 m em
   X/Z e 3 m para baixo, EXCETO a hierarquia do próprio alvo (e do próprio grupo) e filhos de folhagem (nome terminando em
   `_Vegetacao`, `_Hera`, `_Flores`, `_FolhasVaso`, `_Folhas`) e ParticleSystems, recebe um `MeshCollider` temporário
   (`sharedMesh` = o mesh do MeshFilter). Guarde a lista e `DestroyImmediate` TODOS no fim (inclusive em erro: try/finally).
   `Physics.SyncTransforms()` antes de raycast. O Terreno já tem TerrainCollider.
2. Vértices do alvo em mundo (todos os MeshFilters da hierarquia/grupo). Pegue a faixa de baixo (y ≤ mínimo + 0.15). Para cada um,
   `RaycastAll` para baixo a partir de `v + up*0.02`, 2 m; ignore triggers e colisores do próprio alvo/grupo; o hit mais alto dá
   `folga = v.y - hit.y`. `queda = min(folga)` dos vértices que acertaram algo.
3. Se `queda > 0.02`: desça o alvo/grupo `queda + 0.02` (afunda 2 cm). Nunca suba nada. Se `queda > 0.6`, NÃO mova e relate.
4. `Undo.RecordObject` em cada Transform, `EditorSceneManager.MarkSceneDirty`, `SaveScene`.

## Files
`Assets/Scenes/Scene_World_02.unity`. Mais nada.

## Done when
1. Tabela: alvo, y antes -> depois, queda medida, nome do apoio (terreno/estrada/...).
2. Re-medição com o mesmo método depois de mover: TODO alvo com folga entre -0.05 e 0.01 (prova impressa).
3. Diff da cena só com mudanças de `m_LocalPosition`/`m_LocalRotation` desses alvos (confira com `git diff --stat` e amostre).
   Nenhum MeshCollider temporário salvo (conte `MeshCollider` na cena antes/depois: igual).
4. Capturas (câmera temporária com `UniversalAdditionalCameraData.renderPostProcessing = true`, FOV 60, near 0.1, RenderTexture
   1280x720, PNG; destrua câmera/RT depois) em `UIReview/Visual/props/depois_K.png`, mesmas poses do antes (pos -> olha para):
   0 `(12.4,2.6,90.8)->(11.6,0.2,83.0)`, 1 `(14.5,1.6,86.5)->(10.5,0.3,82.0)`, 2 `(6.0,1.8,86.0)->(9.5,0.3,80.5)`,
   3 (FOV 50, near 0.05) `(-39.0,2.2,96.0)->(-42.5,0.8,99.5)`, 5 (FOV 50) `(-38.5,1.5,103.5)->(-37.0,0.1,106.5)`,
   6 (FOV 50) `(9.5,1.6,105.5)->(7.0,0.3,101.5)`.
5. Console sem erros novos. Deixe o editor fora do Play.
