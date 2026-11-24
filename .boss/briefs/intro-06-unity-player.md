Goal: Tocar a abertura em vídeo (MP4 em StreamingAssets) quando o jogador inicia um NOVO JOGO, antes de carregar a cena do mundo, com opção de pular. Carregar jogo existente NÃO toca a abertura.

Projeto Unity 6000.0.70f1, Input System 1.19, Netcode for GameObjects 2.11. Leia antes: Assets/Scripts/World Managers/WorldSaveGameManager.cs (AttemptToCreateNewGame chama LoadWorldScene(worldSceneIndex) em 9 lugares, um por slot; LoadWorldScene exige player spawnado e usa NetworkManager.SceneManager.LoadScene Single) e Assets/Scripts/Menu Scene/TittleScreenManager.cs. Nenhum comando git que altere estado.

Files (só estes):
- Assets/Scripts/Cinematics/IntroCinematicPlayer.cs (novo; crie também o .meta? NÃO — deixe a Unity gerar)
- Assets/Scripts/World Managers/WorldSaveGameManager.cs (alteração mínima)
NÃO altere cenas, prefabs, ProjectSettings, pacotes. Não crie asmdef.

IntroCinematicPlayer (MonoBehaviour criado em tempo de execução; sem nada na cena):
- API: public static bool IsPlaying { get; } ; public static void Play(System.Action onFinished)
- Caminho: Path.Combine(Application.streamingAssetsPath, "Cinematics", "BrassSouls_Intro.mp4"). Se o arquivo não existir (File.Exists; plataforma é Windows) -> Debug.LogWarning e chama onFinished() imediatamente (nada de tela preta).
- Se IsPlaying já for true, ignora a nova chamada (evita transição duplicada).
- Cria um GameObject "IntroCinematic" (NÃO DontDestroyOnLoad: deve morrer junto com a cena do menu) com: Canvas ScreenSpaceOverlay sortingOrder 32000; Image preta tela cheia (raycastTarget true, bloqueia o menu); RawImage tela cheia por cima mostrando uma RenderTexture 1920x1080 (AspectRatioFitter FitInParent 16/9 para não distorcer); VideoPlayer com source Url, renderMode RenderTexture, isLooping false, playOnAwake false, audioOutputMode None (o vídeo não tem som; a música do menu continua), skipOnDrop true, waitForFirstFrame true.
- Desabilita o EventSystem atual (EventSystem.current) enquanto toca, guardando a referência; reabilita no fim (se ainda existir).
- Fluxo: Prepare(); prepareCompleted -> Play(). RawImage invisível (alpha 0) até o primeiro quadro (started/frameReady ou time > 0) para não piscar.
- Fim (método Finish chamado UMA vez, guarda com bool): por loopPointReached, por pular, por errorReceived (LogWarning), ou timeout de preparo de 6 s realtime. No Finish: para o vídeo, esconde a RawImage, mantém a Image preta, reabilita EventSystem, IsPlaying = false, chama onFinished (try/catch com LogException). Mantém o fundo preto até a troca de cena (o objeto morre com a cena). Fallback anti-tela-preta: se após 8 s realtime a cena ativa ainda for a mesma (o carregamento falhou), destrói o overlay.
- Pular: qualquer tecla do teclado, botão do mouse (esquerdo/direito) ou botão de gamepad (buttonSouth, buttonEast, startButton, selectButton) via UnityEngine.InputSystem (Keyboard.current, Mouse.current, Gamepad.current, com checagem de null; wasPressedThisFrame), só depois de 0,75 s de vídeo (o clique do "Novo Jogo" não pode pular). Use tempo unscaled.
- Libere a RenderTexture no OnDestroy.
- Comentários e logs em português, estilo do projeto.

WorldSaveGameManager (mínimo):
- No início de AttemptToCreateNewGame(): if (IntroCinematicPlayer.IsPlaying) return;
- Nas 9 chamadas LoadWorldScene(worldSceneIndex) DENTRO de AttemptToCreateNewGame, trocar por: IntroCinematicPlayer.Play(() => LoadWorldScene(worldSceneIndex)); — e mais nada. NewGame() e LoadGame() continuam iguais.

Done when:
1) Sem erros de compilação: use o unityMCP (refresh_unity e depois read_console filtrando Error). Se a ponte Unity MCP não estiver conectada, diga isso claramente e valide a sintaxe com `dotnet build Assembly-CSharp.csproj -nologo -v q` (se falhar por ambiente, diga).
2) git diff --stat mostra só os 2 arquivos (+ o .meta gerado pela Unity, se houver).
3) Cole o diff do WorldSaveGameManager.
