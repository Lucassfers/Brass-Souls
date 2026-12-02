Goal: Ao morrer, depois do "VOCÊ MORREU", a tela do jogador que morreu escurece até o preto, ele é teleportado/revivido no escuro, a Caldeira da Ordem solta uma rajada de vapor com flash de Éter e som de vapor (visível/audível para todos), e a tela clareia.

Files (só estes):
- Assets/Scripts/Character/Player/PlayerManager.cs (ProcessDeathEvent / RenascerNaCaldeira, linhas ~190-229)
- Assets/Scripts/Character/Player/PlayerNetworkManager.cs (novo par de RPC)
- Assets/CaldeiraDaOrdemInteractable.cs
- Assets/Scripts/Environment/CaldeiraVisual.cs
- NOVO: Assets/Scripts/Character/Player/Player UI/TelaDeRenascimento.cs
- Prefab/cena que contém o CaldeiraDaOrdemInteractable: SÓ para atribuir o novo campo de som (ver abaixo). Mais nada em prefab/cena.

Interface / comportamento:
1. TelaDeRenascimento (MonoBehaviour, singleton preguiçoso `TelaDeRenascimento.Instancia`): na primeira chamada cria por código um GameObject DontDestroyOnLoad com Canvas ScreenSpaceOverlay (sortingOrder 900), Image preta full-screen (raycastTarget=false) e CanvasGroup (blocksRaycasts=false). Nada de prefab.
   - `public IEnumerator Escurecer(float duracao)` alfa atual -> 1; `public IEnumerator Clarear(float duracao)` alfa atual -> 0, e desativa o canvas ao terminar. Usar Time.unscaledDeltaTime e curva smoothstep.
   - Ao trocar de cena ativa (SceneManager.activeSceneChanged), alfa = 0 imediatamente (nunca deixar tela presa no preto).
2. PlayerManager.ProcessDeathEvent: depois do `yield return base.ProcessDeathEvent(...)`, se IsOwner: `yield return TelaDeRenascimento.Instancia.Escurecer(1.0f)`; chamar RenascerNaCaldeira(); `yield return new WaitForSecondsRealtime(0.35f)`; `yield return TelaDeRenascimento.Instancia.Clarear(1.4f)`. Manter a guarda de isDead e o resto como está.
3. RenascerNaCaldeira: quando achar a caldeira, além de PosicionarJogador, chamar `playerNetworkManager.NotifyServerOfRenascerNaCaldeiraServerRpc(idCaldeira)`. Fallback (posicaoInicial) não toca efeito.
4. PlayerNetworkManager: `[ServerRpc] public void NotifyServerOfRenascerNaCaldeiraServerRpc(int caldeiraID)` -> `[ClientRpc] RenascerNaCaldeiraClientRpc(int caldeiraID)` que, em TODOS os clientes, faz `if (CaldeiraDaOrdemInteractable.TentarPegarCaldeira(caldeiraID, out var c)) c.TocarEfeitoDeRenascimento();`. Seguir exatamente o padrão de NotifyServerOfBreakableBrokenServerRpc já existente no arquivo.
5. CaldeiraDaOrdemInteractable: `[Header("Renascimento")] [SerializeField] AudioClip somRenascimento; [SerializeField] float volumeRenascimento = 0.8f; [SerializeField] float duracaoSomRenascimento = 1.8f;` e `public void TocarEfeitoDeRenascimento()` que chama `caldeiraVisual?.RajadaDeRenascimento()` (checar null do jeito Unity, não `?.`) e, se houver clip, cria AudioSource temporário na posição da caldeira (spatialBlend 1, minDistance 3, maxDistance 30), toca, faz fade de volume até 0 em duracaoSomRenascimento e destrói (coroutine na própria caldeira).
6. CaldeiraVisual: `public void RajadaDeRenascimento()`: vaporApito.Emit(40) e vaporChamine.Emit(25) (checar null); flash de luz: multiplicador extra na intensidade de luzEter que começa em 4 e decai exponencialmente até 1 em ~1.2 s (aplicado onde a intensidade da luz já é calculada em Aplicar; se a caldeira estiver apagada, ligar a luz só durante o flash e voltar ao estado anterior). Não alterar o comportamento existente fora do flash.
7. Atribuir `Assets/Art/Audio/Sound FX/Gerados/Vapor_Loop.wav` em `somRenascimento` no prefab da Caldeira da Ordem (procure onde CaldeiraDaOrdemInteractable está serializado; se for prefab, só no prefab; se só existir em cenas, atribuir nas instâncias da Scene_World_01 e Scene_World_02). Pode usar o unityMCP para isso; NÃO entrar em Play mode e NÃO recompilar com o editor em Play.

Rules:
- Comentários em português, no estilo do arquivo (MAIÚSCULAS nos comentários do PlayerManager).
- Preservar Netcode: só o dono escreve NetworkVariables; RPC segue o padrão do arquivo.
- Não renomear nada existente, não reformatar arquivos, não mexer em outros sistemas.
- Não commitar.

Done when:
- Unity compila sem erros (read_console via unityMCP, filtro Error) após refresh.
- `git diff --stat` mostra só os arquivos listados (+ o .meta do novo script + o prefab/cena da caldeira com só a referência do clip).
