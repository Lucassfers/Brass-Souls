Goal: Ligar a animação de ativação à Caldeira da Ordem: a ignição do CaldeiraVisual segue o contrato de tempo, e o CaldeiraDaOrdemInteractable compila, encaixa o jogador na frente da válvula e acende a caldeira em todos os clientes.

Contrato de tempo (t = 0 quando SetLit(true) não instantâneo é chamado = momento do Interact; a animação do jogador já foi feita seguindo isto):
- Válvula: 0 até 0,55; 0,55–1,00 smoothstep 0→120°; 1,00–1,15 parado; 1,15–1,60 smoothstep 120→240°; depois fica em 240°.
- Ponteiro: 0 até 0,55; sobe para ~30° acompanhando os puxões (pressão acumulando) até 1,60; 1,60–2,60 sobe 30→270° com o mesmo ease-out-back que já existe.
- Éter/luz (nivel): 0 até 1,60; de 1,60 a 2,40 sobe até 1 com o flicker de partida que já existe; depois entra no loop ligado.
- 2,00: `vaporChamine.Play(true)` + `Emit(24)` (hoje isso acontece no t = 0, mover para 2,00).
- 2,60: `vaporApito.Emit(10)`.
- A transição termina em 2,80 e entra no loop ligado atual (tremor, coices, pulso, apitos) sem salto visível.

Files (só estes):
- Assets/Scripts/Environment/CaldeiraVisual.cs
  - Reescrever só a parte "acender" da transição seguindo o contrato.
  - Estado instantâneo ligado: válvula em 240° (era 540°).
  - Apagar, loop ligado, OnValidate e ContextMenu continuam como estão. Sem GetComponent nem alocação no Update.
- Assets/CaldeiraDaOrdemInteractable.cs (script que o usuário está escrevendo; mudanças mínimas, mantenha o estilo e os nomes dele):
  - Corrigir a compilação: `RestaurarCaldeiraDaOrdem(player)` (falta o argumento) e `player.playerAnimatorManager.PlayTargetActionAnimation(...)` (hoje está `playerAnimator`).
  - `[SerializeField] CaldeiraVisual caldeiraVisual;` com fallback `GetComponentInChildren<CaldeiraVisual>()` no Awake (override de Awake chamando base).
  - `[SerializeField] Vector3 pontoDeAtivacaoLocal = new Vector3(0.213056f, 0f, 1.009177f);` e `[SerializeField] float yawDeAtivacaoLocal = 181f;`. Em RestaurarCaldeiraDaOrdem, antes de tocar a animação, posicione o jogador em `transform.TransformPoint(pontoDeAtivacaoLocal)` com rotação `transform.rotation * Euler(0, yaw, 0)`, desligando e religando o `player.characterController` ao redor do teleporte.
  - Visual:
    - OnIsActivatedChanged chama `caldeiraVisual.SetLit(newStatus)` (animado);
    - em OnNetworkSpawn, para não-donos, o estado inicial é aplicado instantâneo: `SetLit(isActivated.Value, true)`;
    - no Start do dono, depois de ler o save, também `SetLit(isActivated.Value, true)` (carregar o jogo não pode tocar a ignição animada).
  - `activatedParticles` continua, mas protegido contra null.
  - `DescansarAtCaldeiraDaOrdem` fica como está (vazio).
  - Adicione um gizmo (OnDrawGizmosSelected) mostrando o ponto de ativação e a direção para onde o jogador olha.
NÃO altere prefabs, cenas, o controller, nem outros scripts. Árvore git suja: não toque no resto, nenhum git que altere estado.

Unity MCP: use SÓ `execute_code` / `script_apply_edits`. Depois de editar: `AssetDatabase.Refresh()`, espere compilar (`EditorApplication.isCompiling`) e leia o console. Não entre em Play Mode.

Done when:
- O console não tem nenhum erro de compilação.
- Teste em execute_code (sem Play): instancie o prefab `Assets/Prefabs/Interactable Objects/Caldeira da Ordem.prefab` numa PreviewScene, chame `SetLit(true)` e avance o Update manualmente (por reflexão, dt = 1/30) até 3,5 s. Imprima, em t = 0,5 / 1,0 / 1,1 / 1,6 / 2,0 / 2,6 / 3,0:
  - ângulo da válvula;
  - ângulo do ponteiro;
  - nivel;
  - `vaporChamine.isPlaying`.
  Os valores precisam bater com o contrato (válvula 0/120/120/240/240/240/240; nivel ≈ 0 até 1,6 e ≈ 1 a partir de 2,4).
- Imprimir o diff resumido dos dois arquivos.
