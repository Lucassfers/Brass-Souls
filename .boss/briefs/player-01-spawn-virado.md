Goal: o jogador deve entrar no mundo olhando para +Z (para a vila na Scene_World_02, mesma direção inicial da câmera), e não de costas.

Causa (já diagnosticada pelo Claude, medido em Play): a raiz do `Player.prefab` está salva com rotação Y = 180° de propósito
(o personagem aparece de frente para a câmera na tela de título). Ao entrar no mundo, `PlayerManager.LoadGameDataFromCurrentCharacterData`
só troca a posição; a rotação de 180° continua, então o jogador nasce em (0,0,0) olhando para -Z (fim da estrada / cerca),
de costas para a vila, enquanto a câmera olha para +Z.

Files: `Assets/Scripts/Character/Player/PlayerManager.cs` (só esse arquivo).

Change: em `LoadGameDataFromCurrentCharacterData`, logo depois de `transform.position = myPosition;`, adicionar:
    // O prefab fica girado 180° para aparecer de frente na tela de título; no mundo o jogador começa olhando para +Z, como a câmera.
    transform.rotation = Quaternion.identity;

Rules:
- NÃO mexer no `Player.prefab` (a tela de título depende do giro dele), nem em cenas, nem em outro arquivo.
- Não usar o Editor da Unity / unityMCP. Não fazer commit.
- Comentário em português, no estilo do arquivo.

Done when: `git diff -- Assets/Scripts/Character/Player/PlayerManager.cs` mostra só as 2 linhas novas (comentário + rotação) logo após a atribuição de posição.
