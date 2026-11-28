Goal: Gerar `Guard_Break_01.anim` (guarda quebrada do player com escudo, estilo Elden Ring: o golpe arremessa o escudo para fora/para cima, o peito fica exposto, o corpo cambaleia para trás e se recupera já sem guarda) e ligar o estado no Animator.

Contexto (leia antes):
- Modelo de código: `ArtSource/Block/tools/BlockReactionBuilder.cs` (preview scene, HumanPoseHandler, Load/Sample/Overlay, BodyPenetration, HeadDistance, EvaluateClip com root motion, SaveClip, renders) e os briefs `.boss/briefs/bloq-01*.md` (armadilhas: mão Synty com escala 0,01; CodeDom por reflexão, netstandard, SEM mscorlib, sem HashSet; Animator com cullingMode AlwaysAnimate; regravar com CopySerialized zera averageSpeed até reaplicar SetAnimationClipSettings). Copie o que precisar; NÃO edite o BlockReactionBuilder.
- Fonte: `Assets/Addons/Nephilite Studios/Straight Sword Animation Set/Animations/off/straight_sword_off_guard_break_01.fbx` (30 fps, 57 frames, 1,867 s, ~0,6 m para trás). Começa na guarda agachada do off_guard_idle_01 e termina de pé com o braço esquerdo abaixado.
- No jogo: o guard break toca na layer "Action Override" (corpo inteiro) e depois `isBlocking` vira false → layer "Shield Arm" vai para "Shield Carry" (`Assets/Art/Animations/Player/Shield/Shield_Carry_L.anim`). Na guarda o braço é `Shield_Guard_L.anim`.

Files (só estes):
- ArtSource/Block/tools/GuardBreakBuilder.cs (novo; compilado em memória via execute_code como o modelo). `public static string Run(string mode, string outDir)`, modos "render" (preview + números) e "save" (grava o .anim, depois mede/renderiza a partir do asset gravado).
- Assets/Art/Animations/Player/Shield/Guard_Break_01.anim (+ .meta). Nome do clipe = nome do arquivo.
- Assets/Data/Animator Controllers/Humanoid.controller (só pela API AnimatorController, passo 5).
- .boss/renders/guardbreak.png, .boss/renders/guardbreak-src.png, .boss/bloq/guardbreak-relatorio.txt
NÃO modifique cenas, prefabs, scripts em Assets, os assets de origem, Block_*.anim, Shield_*.anim nem o BlockReactionBuilder.

Método:
1) Copie TODAS as curvas da fonte + AnimationClipSettings (loopTime false etc.). Corpo, pernas, braço direito e RootT/RootQ intocados — SEM amortecer torção (o tronco abrir é o ponto da animação).
2) Braço esquerdo (mesmo critério do IsLeftArmMuscle do modelo: "Left Shoulder*", "Left Arm*", "Left Forearm*", "Left Hand*") + dedos esquerdos (LeftHand.*). Remova LeftHandT.*/LeftHandQ.*.
   G = músculos do braço no Shield_Guard_L; C = no Shield_Carry_L; N(t) = da fonte; N0 = frame 0; Nf = último frame.
   P = frame de maior desvio do braço da fonte (soma de |N(t)-N0| nos músculos do braço), limitado a ≤ 30.
   s(t) = 0 até P; de P ao último frame, smoothstep 0→1.
   braço(t) = (1-s)·(G + k·(N(t)-N0)) + s·(C + k·(N(t)-Nf)), ganho k inicial 1,0.
   Cada músculo limitado ao intervalo [mín, máx] que a própria fonte atinge naquele músculo no clipe, alargado em 0,2 (não passar do que o animador usou).
   Exceção — punho travado: "Left Hand Down-Up" e "Left Hand In-Out" = lerp(G, C, s), sem delta da fonte (o escudo é rígido com o antebraço; punho dobrado faz o antebraço atravessar a placa).
   Dedos = lerp(dedos de G, dedos de C, s) (punho fechado).
   Uma chave por frame, tangentes ClampedAuto.
3) Verificação por frame (todos os frames + meios de frame pelo Animator com root motion): penetração do escudo no corpo ≤ -0,01 m (BodyPenetration); distância à cabeça ≥ 0,06 m; vértice mais baixo do escudo ≥ 0,05 m acima do chão (altura do root). Se falhar, reduza k em 0,1 até 0,6; se ainda falhar, NÃO grave e relate frames e números.

Relatório (.boss/bloq/guardbreak-relatorio.txt):
- P, k final, frames onde o limite de intervalo do passo 2 cortou algum músculo (e quais).
- Por frame resumido (0..56 de 2 em 2): ângulo entre a normal horizontal da face do escudo e o forward do root; deslocamento do centro do escudo vs frame 0 no espaço do root. Máximos e frames. Esperado (não bloqueia; eu julgo pelo render): entre os frames ~3 e ~10 o escudo abre para fora/para cima (normal ≥ 45° do forward) e o peito fica visível na vista frontal.
- Penetração máxima, cabeça mínima, chão mínimo (com frames).
- Continuidade: braço frame 0 vs G e último vs C (≤ 0,02 nos dois — critério); corpo frame 0 vs off_guard_idle_01 frame 0 e último frame vs o idle da Base Layer quando isBlocking = false (diga qual clipe é) — 3 piores músculos, só relatar.
- averageSpeed do asset gravado = fonte (±2%).

Renders (preview scene, nada salvo em cena; escudo montado como no jogo: prefab Weapon_Medium_Shield_01 filho do slot LeftHandWeaponSlot com local zero/escala 1; Weapon_Straight_Sword_01 no slot da mão direita; chão com grade de 0,5 m; câmera acompanhando o root; personagem ~75% da altura do quadro):
- `.boss/renders/guardbreak.png`: 8 colunas = frames 0, 2, 4, 6, 10, 20, 35, 56; 3 linhas = 3/4 frontal-esquerdo, lateral esquerda, FRONTAL pura (câmera no forward do root olhando o player — vista do inimigo).
- `.boss/renders/guardbreak-src.png`: mesmo layout com a fonte crua (sem trocar o braço), para comparação.

4) Só depois de todos os critérios passarem: `Run("save", ".boss/renders")` grava o asset.
5) Animator (execute_code, API AnimatorController, depois AssetDatabase.SaveAssets): na layer "Action Override" crie o estado "Guard_Break_01" (se já existir, atualize em vez de duplicar), motion = o .anim, writeDefaultValues = true (igual ao Hit_Forward_Medium_01), sem behaviours, posição (20, -520). UMA transição para o estado "Empty" dessa layer: hasExitTime true, exitTime 0.9, hasFixedDuration true, duration 0.25, sem condições. Não mexa em nenhum outro estado/transição/layer. Imprima o estado, o motion e a transição.

Como trabalhar no Editor: unityMCP SOMENTE via `execute_code`. NÃO entre em Play Mode; se `isPlaying` for true, pare e relate. O projeto tem 4 erros de compilação em scripts do usuário (TakeBlockedDamageEffect, PlayerNetworkManager, Parry, DamageCollider) — são trabalho em andamento dele: NÃO corrija, não toque em scripts; o execute_code funciona com os assemblies carregados.

Done when: `Run("save", ".boss/renders")` roda sem exceção; Guard_Break_01.anim existe; relatório com todos os números; 2 PNGs; estado impresso no passo 5.

Rules: árvore git suja de outras tarefas — não toque fora dos Files; não rode git que altere estado. Comentários em português.
