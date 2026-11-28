Goal: Ligar as 5 reações de guarda (Block_*_01) no jogo: estados no Animator, efeito de dano bloqueado tocando a reação certa pela intensidade de poise, e poise chegando até o bloqueio.

Contexto:
- Clipes prontos: Assets/Art/Animations/Player/Shield/Block_Ping_01.anim, Block_Light_01.anim, Block_Medium_01.anim, Block_Heavy_01.anim, Block_Colossal_01.anim.
- `TakeBlockedDamageEffect.ProcessEffect` tem `PlayDirectionalBasedDamageAnimation(character)` comentado porque os estados não existiam (o CrossFade falhava e travava canMove/canRotate). A escolha por intensidade já existe (`WorldUtilityManager.GetDamageIntensityBasedOnPoiseDamage`: Light ≥10, Medium ≥30, Heavy ≥70, Colossal ≥120).
- Hoje o bloqueio sempre recebe poiseDamage = 0: `DamageCollider.CheckForBlock` não passa poise, e nenhum DamageCollider tem campo de poise.
- `CharacterAnimatorManager.PlayTargetActionAnimation` usa CrossFade fixo de 0,2 (normalizado). As reações começam exatamente na pose de guarda e o tranco do impacto está nos primeiros ~3 frames; 0,2 come o tranco.

Files (só estes):
- Assets/Data/Animator Controllers/Humanoid.controller (via API AnimatorController no Editor, não edite o YAML à mão)
- Assets/Scripts/Effects/TakeBlockedDamageEffect.cs
- Assets/Scripts/Character/CharacterAnimatorManager.cs
- Assets/Scripts/Character/Player/PlayerAnimatorManager.cs
- Assets/Scripts/Colliders/DamageCollider.cs
- Assets/Scripts/Character/AI Character/AIEnemyCombatManager.cs
- Assets/Scripts/Character/AI Character/AIOrcCombatManager.cs
- Assets/Scripts/Items/WeaponManager.cs

Tarefas:
1) Animator (execute_code, AnimatorController API, depois AssetDatabase.SaveAssets): na layer "Action Override" crie os estados Block_Ping_01, Block_Light_01, Block_Medium_01, Block_Heavy_01, Block_Colossal_01 (nome exato), motion = o .anim de mesmo nome, writeDefaultValues igual ao do estado Hit_Forward_Medium_01 dessa layer, sem behaviours. Cada um com UMA transição para o estado "Empty" DESSA layer (o que tem o ResetActionFlag): hasExitTime true, exitTime 0.85, hasFixedDuration true, duration 0.15, sem condições. Posicione os nós ao lado dos Hit_* para ficar legível. Não mexa em nenhum outro estado/transição/layer.
2) CharacterAnimatorManager.PlayTargetActionAnimation: novo parâmetro opcional no fim `float transitionDuration = 0.2f`, usado no CrossFade local. PlayerAnimatorManager.PlayTargetActionAnimation (override) recebe e repassa o mesmo parâmetro. Nenhum chamador existente muda de comportamento. Não mexa no RPC (clientes remotos seguem com 0,2; ok).
3) TakeBlockedDamageEffect: reativar `PlayDirectionalBasedDamageAnimation(character)` (remova o comentário TO DO que explica a desativação) e chamar `PlayTargetActionAnimation(damageAnimation, true, transitionDuration: 0.1f)` (root motion ligado, como já é o padrão). Corrija a indentação do fim desse método.
4) Poise até o bloqueio:
   - DamageCollider: `public float poiseDamage = 0;` junto dos campos de dano; em CheckForBlock, `damageEffect.poiseDamage = poiseDamage;`.
   - AIEnemyCombatManager: `[SerializeField] float attack01PoiseDamage = 15f;` e `attack02PoiseDamage = 35f;` (Light / Medium); SetAttack01Damage/SetAttack02Damage também setam `enemySwordDamageCollider.poiseDamage`.
   - AIOrcCombatManager: `attack01PoiseDamage = 75f`, `attack02PoiseDamage = 95f`, `attack03PoiseDamage = 130f` (Heavy / Heavy / Colossal); os SetAttack0XDamage setam `orcAxDamageCollider.poiseDamage`.
   - WeaponManager: onde seta `meleeDamageCollider.physicalDamage = weapon.physicalDamage;`, setar também `meleeDamageCollider.poiseDamage = weapon.poiseDamage;`.
   Comentários curtos em português explicando o porquê (padrão do projeto: "NOVO - ... (2026-11-26): antes ...").

Como trabalhar no Editor: unityMCP SOMENTE via `execute_code` e `script_apply_edits`; outras ferramentas do MCP são rejeitadas. `ready_for_tools: false`/`stale_status` NÃO bloqueia — verifique `EditorApplication.isCompiling`/`isPlaying` via execute_code. NÃO entre em Play Mode; se isPlaying for true, pare e relate (recompilar em Play trava a porta do Netcode). Faça a parte do Animator ANTES de editar os .cs. Depois dos .cs, chame `AssetDatabase.Refresh()` e espere `isCompiling` voltar a false.

Done when:
- execute_code imprime, para a layer Action Override, os 5 estados com o nome do motion e a transição (destino, exitTime, duration).
- Compilação sem erros (relate se houver).
- `git diff --stat` mostra só os Files listados.

Rules: árvore git tem alterações de outras tarefas — não toque em nada fora dos Files; não rode git que altere estado; não modifique cenas nem prefabs.
