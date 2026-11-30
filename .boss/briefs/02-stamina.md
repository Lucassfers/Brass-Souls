# Brief 02 - Stamina: custos, regeneração e rastro na barra

Projeto Unity (Netcode). Edite SÓ os arquivos listados. Não use o unityMCP nem o Editor (a Unity pode estar em Play; não force refresh). Não faça git add/commit. Grave arquivos em UTF-8 SEM BOM e preserve as quebras de linha (não use Set-Content/Out-File do PowerShell; use python em modo binário ou apply_patch).

## 1. Valores (só YAML serializado, uma linha cada)
- `Assets/Prefabs/Characters/Player.prefab`:
  - `staminaRegenerationAmount: 2` -> `4` (tick de 0,1 s => 40/s)
  - `staminaRegenerationDelay: 2` -> `1`
  - `dodgeStaminaCost: 25` -> `16`
  - Confira antes que essas linhas pertencem aos componentes PlayerStatsManager / PlayerLocomotionManager do Player (são únicas no arquivo).
- `baseStaminaCost: 20` -> `14` em: `Assets/Data/Items/Weapons/Melee Weapons/Broadsword.asset`, `Medium Shield.asset`, `Straight Sword.asset`, `Unarmed.asset`.
- NÃO mude os defaults no C# (CharacterStatsManager é compartilhado com a IA).

## 2. Rastro de stamina gasta: `Assets/Art/UI/BrassSouls/Scripts/BrassStatPresentation.cs`
Hoje: `health=true` usa `damageTrail` (segura `damageHold` e desce com `damageCatchUp`); a stamina (`health=false`) não tem rastro: o fill só interpola com `consumptionResponse`.
Quero na stamina o mesmo comportamento de rastro da vida (estilo Elden Ring):
- Ao GASTAR: o fill desce imediatamente até o valor novo; um rastro atrás dele fica parado no valor antigo por `staminaHold` (novo campo, padrão 0.8 s, unscaled) e depois desce até o fill a `staminaCatchUp` (novo campo, padrão 0.6 por segundo, em fração da barra). Gastos seguidos dentro do hold reiniciam o hold mas o rastro continua no topo mais alto (não sobe acima de onde estava).
- Ao RECUPERAR: o fill sobe suavemente como hoje (`recoveryResponse`); se o fill passar o rastro, o rastro acompanha o fill (nunca fica abaixo dele).
- Troca de máximo (SetMaxStat) inicializa tudo sem rastro, como já acontece.
- O rastro: se `damageTrail` for nulo e `health == false`, crie em runtime (no OnEnable, uma vez) um GameObject "Stamina Trail" com `Image`, filho do pai do `source.fillRect` (o "Fill Area"), inserido como irmão ANTES do Fill (fica atrás). Copie do Image do Fill: sprite, type, material, pixelsPerUnitMultiplier; anchors/offsets iguais aos do Fill (anchorMin.x = 0, anchorMax.x = valor do rastro). Cor: a do Fill escurecida e dessaturada (ex.: Color.Lerp(corDoFill, new Color(.12f,.1f,.07f), .55f), alfa 1) - deve ser visível sobre o fundo quase preto (0.055,0.052,0.049). `raycastTarget = false`.
- Não altere o comportamento da barra de vida (`health == true`). O script nunca escreve no Slider nem em valores de gameplay.
- Mantenha o estilo do arquivo (compacto). Comentários só do porquê, em português.

## 3. Aceite
- O C# compila (confira por leitura: namespaces, campos, nenhum uso de API inexistente).
- `git diff` mostra só: 1 linha x3 no Player.prefab, 1 linha x4 nos .asset, e o BrassStatPresentation.cs.
- Imprima um resumo e `git status --short`.
