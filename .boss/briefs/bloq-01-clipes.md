Goal: Gerar 5 reações de guarda com escudo do player (Block_Ping_01, Block_Light_01, Block_Medium_01, Block_Heavy_01, Block_Colossal_01), estilo Elden Ring, como .anim humanoid, com renders e números de verificação.

Contexto (leia antes):
- Ferramentas-modelo: `ArtSource/Shield/tools/ShieldPoseBuilder.cs` (escudo no antebraço, IK2, SetHandRot, Overlay, BodyPenetration, SetupRender/RenderSet, SaveClip, loader por reflexão) e `ArtSource/FogWall/tools/FogPassBuilder.cs`. Reaproveite o código delas (copie o que precisar; NÃO edite esses arquivos).
- Ao bloquear com escudo o player mostra: Base Layer "Blocking Idle (1h Weapon)" = `Assets/Addons/Nephilite Studios/Straight Sword Animation Set/Animations/off/straight_sword_off_guard_idle_01.fbx` (corpo inteiro) + layer "Shield Arm" (máscara `Assets/Art/Animations/_Masks/Shield Arm Left.mask` = braço esquerdo + dedos esquerdos) tocando `Assets/Art/Animations/Player/Shield/Shield_Guard_L.anim`.
- As reações vão tocar na layer "Action Override" (sem máscara, corpo inteiro, por cima de tudo). Então o clipe precisa conter o braço do escudo — senão o braço pula para a pose de espada do Nephilite e o escudo gira.
- Fontes (pasta .../Animations/off/, 30 fps, humanoid, já com root motion profissional):
  Ping ← straight_sword_off_guard_block_ping_01 (0,43 s, sem deslocamento)
  Light ← ..._block_light_01 (0,73 s, ~0,14 m para trás)
  Medium ← ..._block_medium_01 (0,90 s, ~0,41 m)
  Heavy ← ..._block_heavy_01 (1,30 s, ~1,29 m)
  Colossal ← ..._block_stun_01 (1,87 s, ~2,09 m)
- Armadilhas conhecidas: osso da mão Synty tem escala 0,01 (use só posição+rotação, nunca TransformPoint na mão); punho dobrado > ~22° descola a mão do antebraço; compilar CodeDom por reflexão, refs com netstandard e SEM mscorlib, sem HashSet; Animator em preview scene com cullingMode = AlwaysAnimate; regravar com CopySerialized zera averageSpeed até reaplicar SetAnimationClipSettings no asset.

Files (só estes):
- ArtSource/Block/tools/BlockReactionBuilder.cs (novo; fora de Assets, compilado em memória via execute_code como os modelos). `public static string Run(string mode, string outDir)`, modos "render" (só preview + números) e "save" (grava os .anim e depois renderiza a partir dos assets gravados).
- Assets/Art/Animations/Player/Shield/Block_Ping_01.anim, Block_Light_01.anim, Block_Medium_01.anim, Block_Heavy_01.anim, Block_Colossal_01.anim (+ .meta). Nome do clipe = nome do arquivo.
- .boss/renders/bloq-*.png e .boss/bloq/relatorio.txt
NÃO modifique cenas, prefabs, o Humanoid.controller, scripts em Assets, nem os assets de origem.

Método (por clipe):
1) Copie TODAS as curvas do clipe de origem (AnimationUtility.GetCurveBindings + GetEditorCurve no sub-clip do FBX) para um AnimationClip novo: tronco, cabeça, pernas, braço direito e RootT/RootQ ficam exatamente como o Nephilite fez (é aí que está a qualidade). Copie também o AnimationClipSettings da origem (loopTime false etc.).
2) Substitua só as curvas do braço esquerdo (músculos "Left Shoulder*", "Left Arm*", "Left Forearm*", "Left Hand*") e dos dedos esquerdos (LeftHand.*). Remova as curvas LeftHandT.*/LeftHandQ.* (alvo de IK do braço antigo).
   Para cada frame da origem (30 fps, todos os frames):
   a. Aplique a pose de origem no player da preview scene (HumanPoseHandler.SetHumanPose) e meça a mão esquerda do Nephilite relativa ao osso UpperChest (posição e rotação no espaço desse osso). Delta em relação ao frame 0: dPos(t), dRot(t).
   b. Aplique a pose de origem com o braço do Shield_Guard_L por cima (Overlay). Meça a mão nossa relativa ao UpperChest no frame 0 (G). Alvo(t) = G deslocado por dPos(t)*ganho e girado por dRot(t) (ganho de rotação idem). Resolva com IK2 mantendo o cotovelo na direção que ele tem na guarda (dica de cotovelo no espaço do peito) e SetHandRot; leia os músculos com GetHumanPose e guarde só os do braço esquerdo.
   c. Dedos: punho fechado do Shield_Guard_L constante.
   Grave as curvas com uma chave por frame e tangentes ClampedAuto (sem overshoot).
3) Ganho: comece em 1,0 por clipe. Se em algum frame o escudo entrar no corpo (BodyPenetration > 0,01 m) ou chegar a menos de 6 cm da cabeça (bone Head), reduza o ganho daquele clipe em passos de 0,1 até passar. Nunca abaixo de 0,5; se não passar, pare e relate.

Verificação numérica (no relatório, por clipe):
- Continuidade: diferença máxima de músculo entre o frame 0 do clipe gerado e a pose "guarda com escudo" (off_guard_idle frame 0 + Shield_Guard_L no braço). Idem no último frame. Alvo ≤ 0,05 nos dois; relate os 3 piores músculos se passar disso.
- averageSpeed do .anim gravado = da origem (±2%).
- Trajetória do centro do escudo no espaço do peito: deslocamento máximo e direção no frame de pico (esperado: para trás, em direção ao peito, pouco para cima). Ganho final usado. Penetração máxima e distância mínima à cabeça.
- Mão esquerda (nossa) nunca abaixo da altura dos quadris em nenhum frame (guarda mantida). No Colossal, relate também a altura mínima da mão do Nephilite original — preciso saber se o "stun" abaixa a guarda.

Renders (preview scene, nada salvo em cena; player do Player.prefab com Weapon_Medium_Shield_01 no braço esquerdo como no ShieldPoseBuilder e a malha do Weapon_Straight_Sword_01 na mão direita; chão com grade de 0,5 m para ver o deslize; root motion aplicado na posição):
- `.boss/renders/bloq-<intensidade>.png`: 6 colunas (frame 0, impacto, recuo máximo, meio da recuperação, quase fim, último) × 2 linhas (lateral pela esquerda do player; 3/4 frontal-esquerdo). Escreva o número do frame no relatório.
- `.boss/renders/bloq-src-colossal.png`: mesmo layout com o block_stun_01 cru (sem o braço do escudo).

Como trabalhar no Editor: unityMCP SOMENTE via `execute_code` (C# no Editor) e `script_apply_edits`; outras ferramentas do MCP são rejeitadas. `ready_for_tools: false`/`stale_status` em mcpforunity://editor/state NÃO bloqueia — verifique `EditorApplication.isCompiling`/`isPlaying` via execute_code. NÃO entre em Play Mode; se `isPlaying` for true, pare e relate (não rode o builder em Play: o Player.prefab tem scripts de rede).

Done when: os 5 .anim existem com os nomes certos; `Run("save", ...)` roda sem exceção; .boss/bloq/relatorio.txt com todos os números acima; os 6 PNGs gravados.

Rules: árvore git tem alterações de outras tarefas — trabalhe sobre ela, mas não toque em nada fora dos Files e não rode git que altere estado. Comentários em português.
