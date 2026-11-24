AUTORIZAÇÃO: há alterações locais do usuário (inclusive na Scene_World_02); trabalhe sobre elas, sem descartar nada.

FERRAMENTAS: no `codex exec` só `execute_code` (e leituras do `unityMCP`, como `read_console` e resources) são aprovadas. Faça tudo por `execute_code`, em chamadas curtas.
PRONTIDÃO: `StoryUI.cs` e `BrassGraphic.cs` JÁ foram recompilados sem erros. Considere o Editor pronto quando `compilation.is_compiling` e `is_domain_reload_pending` forem false
(ou quando `return EditorApplication.isCompiling;` responder false). Mesma regra ao entrar/sair do Play (`EditorApplication.isPlaying`).

Goal: ligar a paleta e o som de tecla no `StoryUI` da cena e provar com capturas a nova caixa de diálogo (faixa esfumada, nome entre filetes, letras subindo douradas).

Files: `Assets/Scenes/Scene_World_02.unity` (só 2 campos do componente `StoryUI`, em `História da Demo`); capturas novas em `UIReview/Visual/` (pasta ignorada pelo git).

Passos:
1. Antes: `git diff --numstat -- Assets/Scenes/Scene_World_02.unity` e anote.
2. Abra a Scene_World_02 (se outra cena estiver suja, pare e informe). No `StoryUI`, via `SerializedObject`:
   `palette` = `Assets/Art/UI/BrassSouls/Palettes/Bronze e Eter.asset`; `letterTick` = `Assets/Addons/Feel/MMFeedbacks/Demos/MMFeedbacksDemo/Sounds/MMFeedbacksDemoKey.wav`.
   Nada mais muda. Marque suja, salve. Rode de novo o `git diff --numstat` da cena e informe a diferença em relação ao passo 1 (esperado: poucas linhas).
3. Siga `.boss/briefs/demo-03-teste.md`, passos 0, 1 e 2 (EditorSettings + saves anotados, menu, host, mundo novo, `StartNewGame()`).
4. Com a Scene_World_02 carregada:
   - ~1,2 s depois de carregar: `dialogo_01_cartao_digitando.png` (cartão preto com a primeira linha pela metade).
   - Pule o cartão por reflexão (`skipCard = true` no `StoryUI.instance`). Quando `IsPlayingCard` virar false, capture aos ~0,6 s (`dialogo_02_objetivo_digitando.png`) e aos ~3 s (`dialogo_03_objetivo_completo.png`).
5. Teleporte o jogador (desative o CharacterController, mova, reative) para perto do `Batedor da Ordem`, de lado para ele (batedor visível), chame `Interact(player)` e capture:
   ~0,35 s `dialogo_04_batedor_entrada.png` (caixa subindo, nome assentando), ~1,0 s `dialogo_05_batedor_digitando.png`, ~4 s `dialogo_06_batedor_completo.png`.
6. Faça o mesmo com a `Nota - Casa` (sem falante: ornamento no lugar do nome) e capture aos ~3 s `dialogo_07_nota_completa.png`.
7. Saia do Play. Console: liste erros e exceções do teste (ignore avisos antigos CS0618/CS0414).
8. Passo 8 do `demo-03-teste.md` (EditorSettings e saves: conferir e restaurar o EditorSettings se mudou; não apagar saves).

Capturas: `ScreenCapture.CaptureScreenshot(caminho absoluto)` no Play (inclui a UI overlay); espere um frame e confira que o arquivo existe. Use tempo real (`Time.realtimeSinceStartup`) para os intervalos.

Rules: não altere script, prefab nem settings (exceto restaurar o passo 8). Na cena, só os 2 campos. Não mate o boss. Nada de git além de `git diff --numstat` e `git status --short` no fim.

Done when: as 7 capturas existem, e a resposta lista: diferença do numstat da cena, erros do console (ou "nenhum"), o que não apareceu como esperado, estado do EditorSettings e dos saves.
