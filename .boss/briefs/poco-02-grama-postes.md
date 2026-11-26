# poco-02 — sem grama atravessando o poço; postes fora dos caminhos (Scene_World_02)

Projeto `D:\Programacao\BrassSouls`, branch `feat/otimizacao-de-desempenho` (NÃO troque). A árvore tem alterações locais de outras
tarefas: CONHECIDAS e AUTORIZADAS; não mexa nelas nem pare por causa delas. Nada de commit/push/add/reset/checkout/stash. Nunca
altere `Library/`, `Temp/`, `Logs/`, `obj/`. Nada de scripts novos. Unity: só `execute_code` (C# 6). O editor ESTÁ em Play (usuário
testando): saia (`EditorApplication.isPlaying = false`) e espere. NÃO chame `AssetDatabase.Refresh` (outro agente vai trocar
`SM_Poco.fbx` em paralelo; não mexa em `Assets/Art/Models/`).

## Reclamação do usuário
"Tem grama saindo de baixo do poço. O poste que está aqui do meu lado está em cima da rua."

## Fazer
1. Grama: o `GrassRuntimeGen` (em `Grass System - Holder`) tem `areasSemGrama` (Transforms = caixa de 1 m escalada; já há 3 filhos de
   `Áreas Sem Grama`). Crie 2 filhos novos de `Áreas Sem Grama`: `Sem Grama - Poço A` e `Sem Grama - Poço B`, centrados no
   `SM_Poco` (Vila (spawn), ~(-5.0, *, 24.0)), y = chão + 0.5, escala (2.5, 3, 2.5), rotação Y 0° e 45° (a união vira um octógono
   em volta da base de raio ~1.15 m). Acrescente os dois no array `areasSemGrama` (SerializedObject, sem apagar os 3 atuais).
2. Postes: `SM_Lampiao_Cristal` em (-2.40, *, 26.00) está sobre `Caminho Casa Oeste 2` e o de (2.40, *, 34.00) sobre
   `Caminho Moinho`. Prove com geometria (Edit mode, mesh legível): amostre a base do poste (centro + 8 pontos no raio 0.4 m) contra os
   triângulos do caminho em X/Z. Mova cada um, mantendo X (distância da rua principal), ao longo de Z, o MENOR deslocamento até a base
   inteira ficar ≥ 0.25 m fora de qualquer caminho/estrada e sem encostar em outro objeto; y = chão (base encostada, -0.02).
   Mova junto, com o MESMO delta, a `Luz do lampião` correspondente (filha de `Luzes da Noite`, a mais próxima, < 1.5 m).
   Confira também os outros 9 `SM_Lampiao_Cristal` com o mesmo teste e relate quais estão sobre `Caminho*`/`SM_Estrada_*` que NÃO
   sejam praça (`*Praca*`): mova-os do mesmo jeito. Os de praça ficam.
3. Salve a cena; console sem erros novos.

## Files
`Assets/Scenes/Scene_World_02.unity`. Mais nada.

## Done when
1. Relatório: áreas criadas (pos/rot/escala) e o array final; cada poste movido (antes -> depois, caminho que ocupava, prova da base
   fora do caminho) e a luz que foi junto.
2. Diff da cena só nesses objetos/no array.
3. Capturas (câmera temporária com `UniversalAdditionalCameraData.renderPostProcessing = true`, FOV 60, RenderTexture 1280x720,
   PNG; destrua tudo depois; `rt.Release()` antes de destruir) em `UIReview/Visual/poco/postes_depois.png` de `(-1.0,3.0,21.0)`
   olhando `(-3.5,0.5,26.5)`. (A grama só existe em Play; tudo bem não aparecer.)
4. Editor fora do Play.
