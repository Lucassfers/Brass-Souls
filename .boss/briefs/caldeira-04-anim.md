Goal: Criar a animação humanoid do jogador "Activate_Caldeira_Da_Ordem_01" (3,3 s): ele segura a roda da válvula da Caldeira da Ordem, gira em dois puxões, a caldeira pega, ele recua meio passo e protege o rosto do vapor, e volta ao idle.

Contexto (leia antes):
- Pipeline já aprovado pelo usuário: `ArtSource/FogWall/tools/FogPassBuilder.cs` (leia inteiro). Ele fica FORA de Assets, é compilado em memória e executado pelo Unity MCP `execute_code` (CSharpCodeProvider por reflexão; referências com `netstandard`, SEM `mscorlib`), modos "render" / "save" / "verify". Copie essa estrutura: mesmas constantes de idle (`core_main_idle_01`), modelo Synty, Player.prefab, preview scene, gravação em espaço de músculos.
- Armadilhas conhecidas desse pipeline:
  - A mão do Synty é peça solta: punho dobrado mais que ~22° descola a mão do antebraço.
  - Mocap retargetado flutua ~3,8 cm e os pés derivam: aterre e trave os apoios por IK.
  - Depois de `CopySerialized`, reaplique `SetAnimationClipSettings` (senão `averageSpeed` zera).
  - Na preview, use `cullingMode = AlwaysAnimate`.
- Caldeira: prefab `Assets/Prefabs/Interactable Objects/Caldeira da Ordem.prefab`. Visual em `Assets/Scripts/Environment/CaldeiraVisual.cs`: a válvula gira `localRotation = rotacaoInicial * AngleAxis(angulo * sinalValvula, eixoValvula)`; use os valores serializados no prefab. Na preview, gire a válvula você mesmo seguindo o contrato abaixo (não dependa do Update do CaldeiraVisual).
- O projeto pode estar com erro de compilação em `Assets/CaldeiraDaOrdemInteractable.cs`. NÃO conserte (é outro brief). Seu builder é compilado em memória justamente para não depender disso.

Contrato de tempo (t em segundos; NÃO mude, outro script vai seguir isto):
- Ângulo da válvula: 0 até 0,55; 0,55–1,00 smoothstep 0→120°; 1,00–1,15 parado; 1,15–1,60 smoothstep 120→240°; depois 240°. Sentido positivo = o do CaldeiraVisual.
- 1,60: a caldeira pega (luz ciano no núcleo). 2,00: rajada de vapor sobe da chaminé. 2,60: apito.

Animação (30 fps, 3,3 s, começa e termina EXATAMENTE na pose de core_main_idle_01; sem loop):
- Ponto de ativação: meça no prefab a posição/normal da roda da válvula e escolha onde o jogador fica de pé (no espaço local da raiz do prefab) e o yaw local para ele encarar a roda. Requisitos:
  - os dois pés fora dos colisores da caldeira (BoxCollider da base + CapsuleCollider do corpo), com uma folga do raio do CharacterController do Player.prefab;
  - a roda ao alcance confortável das mãos, sem esticar o braço até travar.
  Esse ponto é a pose do frame 0.
- 0,00–0,55: ergue os braços e as duas mãos agarram o aro em posições tipo "10h e 2h" no plano da roda, com os dedos fechando no aro (músculos dos dedos). Leve antecipação: o tronco inclina para a frente.
- 0,55–1,00 (puxão 1) e 1,15–1,60 (puxão 2, mais forte): as mãos ficam presas a pontos do aro que giram com a roda (IK das duas mãos seguindo o aro). O corpo trabalha: torção do tronco no sentido do giro, peso passando de um pé para o outro, joelhos flexionando, cabeça acompanhando.
- 1,00–1,15: troca de pegada. As mãos deslizam de volta 120° pelo aro, rápido.
- 1,60: solta a roda, tranco do corpo para trás, meio passo atrás (~0,2–0,25 m) com root motion, pés replantados por IK, sem deslizar.
- 2,00–2,50: reflexo, antebraço direito sobe na frente do rosto e a cabeça vira um pouco para o lado (punho quase reto, ≤ 22°).
- 2,50–3,30: baixa o braço, olha a caldeira ligada e assenta na pose de idle.
- Pés sem atravessar o chão, sem deslizar quando plantados, sem flutuar. Pode usar mocap do `Assets/Addons/MCO_Demo_Pack` para o passo/pernas, ou fazer procedural com IK, o que ficar melhor.

Files (só estes):
- ArtSource/Caldeira/tools/CaldeiraActivateBuilder.cs (novo)
- Assets/Art/Animations/Humanoid/_Core/Interaction/Activate_Caldeira_Da_Ordem_01.anim (+ .meta)
- Assets/Data/Animator Controllers/Humanoid.controller: SÓ adicionar o estado "Activate_Caldeira_Da_Ordem_01" copiando a configuração do estado "Pass_Through_Fog_01" (mesma camada/state machine, transição de saída com exit time equivalente para voltar ao mesmo destino no fim do clipe, mesmas tags/behaviours se houver). Edite pela API do Editor (AnimatorController), não à mão no YAML.
- UIReview/Visual/caldeira_anim_*.png (prévias, pasta ignorada pelo git)
NÃO abra/salve nenhuma cena (.unity), NÃO altere prefabs, scripts em Assets, ProjectSettings, nem rode git que altere estado. Árvore git suja com outras tarefas: não toque nela.

Unity MCP: use SÓ `execute_code` (C# no Editor). Não entre em Play Mode.

Done when:
- O modo "save" grava o .anim (humanoid, 3,3 s, 30 fps, root motion presente) e o estado existe no Humanoid.controller apontando para ele (imprima as transições do estado novo e do Pass_Through_Fog_01 lado a lado).
- O modo "verify" imprime:
  - distância mão↔ponto do aro em cada frame entre 0,55 e 1,60 (máx ≤ 3 cm, fora a troca de pegada);
  - pés: altura mínima e deslize máximo quando plantados (≤ 1 cm);
  - ângulo máximo do punho (≤ 22°);
  - pose do primeiro e do último frame vs core_main_idle_01 (diferença máxima de músculo ≤ 0,02).
- O modo "render" gera, numa PreviewScene com Player.prefab + prefab da caldeira (válvula girando pelo contrato) e câmera em 3/4 lateral mostrando corpo inteiro e roda:
  - `UIReview/Visual/caldeira_anim_sheet.png`, folha com frames em t = 0; 0,3; 0,55; 0,8; 1,07; 1,4; 1,7; 2,2; 2,8; 3,3, cada um com o tempo escrito;
  - `UIReview/Visual/caldeira_anim_close.png`, close das mãos no aro em t = 0,8.
- Relatório final: ponto de ativação (posição local Vector3 + yaw local em graus), raio usado do CharacterController e os números do verify.
