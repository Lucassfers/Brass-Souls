Goal: quando o jogador cruza o gatilho da luta, o boss acorda já com esse jogador como alvo (hoje ele acorda e fica em Idle porque o gatilho fica a ~24 m e o detectionRadius é 15 m).

Contexto: árvore de trabalho com alterações locais do usuário; você está autorizado a trabalhar sobre elas (não reverta nada).
NÃO use o Editor da Unity nem o unityMCP (o usuário está em Play Mode); só edite os arquivos.

Files (só estes):
- `Assets/EventTriggerBossFight.cs`
- `Assets/Scripts/Character/AI Character/AIBossCharacterManager.cs`

1. `EventTriggerBossFight.OnTriggerEnter`: pegue `PlayerManager player = other.GetComponentInParent<PlayerManager>();` e chame `boss.WakeBoss(player);`
   (continua acordando o boss com qualquer collider, como hoje; só passa o jogador, que pode ser null).
2. `AIBossCharacterManager.WakeBoss()` vira `WakeBoss(CharacterManager target = null)`. Dentro do `if (IsOwner)`, logo depois de `currentState = idle;`:
   ```csharp
   // O gatilho fica longe do boss (fora do detectionRadius); quem entrou na arena vira o alvo.
   if (target != null && !target.isDead.Value)
       characterCombatManager.SetTarget(target);
   ```
   Nada mais muda no método.
3. Confira que não há outros chamadores de `WakeBoss` que quebrem (grep em Assets/Scripts e Assets/*.cs).

Rules: só esses dois arquivos; sem commit; estilo e comentários em português como no arquivo.
Done when: `git diff` desses dois arquivos mostra só o descrito (poucas linhas) e o grep de `WakeBoss` não acha outros chamadores incompatíveis.
