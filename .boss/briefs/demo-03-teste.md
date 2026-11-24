AUTORIZAÇÃO: há alterações locais do usuário; trabalhe sobre elas. Este brief NÃO altera assets: só joga e captura.

FERRAMENTAS: no `codex exec` só `execute_code` (e leituras do `unityMCP`, como `read_console` e resources) são aprovadas. Faça tudo com `execute_code`, em chamadas curtas; entre a entrada no Play e cada passo, consulte `mcpforunity://editor/state` até `ready_for_tools`.

Goal: Jogar o fluxo da demo do menu até o final e provar com capturas que abertura, notas, NPC e final aparecem e funcionam.

Files: nenhum asset. Só capturas novas em `UIReview/Visual/teste_NN_nome.png` (pasta ignorada pelo git).

Passos:
0. Antes: anote o valor de `m_EnterPlayModeOptions` em `ProjectSettings/EditorSettings.asset` e liste os arquivos `characterSlot_*` em `Application.persistentDataPath`.
1. Abra `Assets/Scenes/Scene_Main_Menu_01.unity` (se houver cena suja aberta, pare e informe) e entre em Play.
2. Pelo `TittleScreenManager.Instance` (veja `Assets/Scripts/Menu Scene/TittleScreenManager.cs`): inicie o host como o botão "Press Start" faz, chame `ToggleWorldScene()` até `WorldSaveGameManager.instance.IsUsingNewWorldScene()` ser true e chame `StartNewGame()`.
3. Com `Scene_World_02` carregada: captura aos ~2 s (`teste_01_abertura.png`, cartão preto com texto). Pule o cartão (reflexão: campo `skipCard = true` no `StoryUI.instance`), espere ~2 s e capture a legenda do objetivo (`teste_02_objetivo.png`).
4. Teleporte o jogador (desative o CharacterController, mova, reative) para perto da `Nota - Casa` e chame `Interact(player)` nela; capture a legenda (`teste_03_nota_casa.png`). Faça o mesmo com o `Batedor da Ordem` (`teste_04_batedor.png`, com o nome do falante visível) e com a `Nota - Bilhete` (`teste_05_bilhete.png`).
5. Teleporte para dentro do `StoryTrigger` do acampamento e capture (`teste_06_gatilho.png`).
6. Final sem gravar save: NÃO mate o boss (a morte dele chama `SaveGame`). Invoque por reflexão `OnBossDefeated(false, true)` no `StoryDirector`, com o jogador posicionado olhando a arena. Capture as almas libertadas (~8 s depois, `teste_07_almas.png`) e o cartão final (~13 s, `teste_08_final.png`).
7. Saia do Play. Leia o console: liste erros e exceções que aconteceram durante o teste (ignore avisos antigos de CS0618/CS0414).
8. Depois: confira `m_EnterPlayModeOptions`; se mudou, restaure o valor anotado no passo 0. Liste de novo os `characterSlot_*` e informe se algum foi criado ou alterado (não apague nada).

Capturas: `ScreenCapture.CaptureScreenshot(caminho absoluto)` no Play (inclui a UI overlay); espere um frame e confira que o arquivo existe.

Rules: não altere cena, prefab, script nem settings (exceto restaurar o passo 8). Nada de git além de `git status --short` no fim para provar que nada mudou.

Done when: as 8 capturas existem, e a resposta lista: erros do console (ou "nenhum"), o que não apareceu como esperado, estado do EditorSettings e dos saves.
