Contexto: branch atual feat/renascimento-na-caldeira. Alterações preexistentes do usuário (materiais, settings, AI assets, .boss, __pycache__) e as do renascimento (PlayerManager, PlayerNetworkManager, CaldeiraDaOrdemInteractable, CaldeiraVisual, TelaDeRenascimento, prefab Caldeira da Ordem) NÃO devem ser tocadas nem revertidas.

Goal: (A) golpe bloqueado com escudo solta faíscas de metal, nunca sangue; (B) sangue do golpe normal e do crítico bem mais volumoso.

Files (só estes):
- Assets/Scripts/Effects/TakeBlockedDamageEffect.cs (PlayDamageVFX, linha ~121)
- Assets/Scripts/Character/CharacterEffectsManager.cs
- Assets/Scripts/World Managers/WorldCharacterEffectsManager.cs
- Assets/Prefabs/World Managers/World Character Effects Manager.prefab (atribuir o novo campo)
- Assets/Prefabs/Visual FX/HitBlood.prefab
- Assets/Prefabs/Visual FX/HitBlood Critical.prefab

A) Faíscas no bloqueio:
- WorldCharacterEffectsManager: `public GameObject blockSparksVFX;` logo abaixo de criticalBloodSplatterVFX.
- CharacterEffectsManager: `public void PlayBlockSparksVFX(Vector3 contactPoint)` que instancia WorldCharacterEffectsManager.instance.blockSparksVFX (se não for null) no contactPoint e chama `Destroy(instancia, 3f)` (o prefab do addon não se autodestrói).
- TakeBlockedDamageEffect.PlayDamageVFX: chamar PlayBlockSparksVFX em vez de PlayBloodSplatterVFX.
- Atribuir no prefab World Character Effects Manager: `Assets/Addons/JMO Assets/Cartoon FX Remaster/CFXR Prefabs/Impacts/CFXR Hit Sparks HDR.prefab`. NÃO editar o prefab do addon.
- Guard break (stamina <= 0) continua sem sangue; nada muda ali.

B) Sangue (editar pelo unityMCP, sem entrar em Play, sem recompilar em Play). Valores ORIGINAIS (anote no relatório se divergir):
  HitBlood: maxParticles 13, burst count 10–15, startSpeed 0.5–1, startSize 0.3–0.7, startLifetime 0.5–1, duration 0.4.
  HitBlood Critical: maxParticles 13, burst 25–37.5, startSpeed 1.25–2.5, demais iguais.
Novos valores:
  HitBlood (sistema raiz): maxParticles 120; burst 30–45; startSpeed 2–4.5; gravityModifier 1 (se hoje for 0/curva, usar constante 1). Manter tamanho, cor, material e o script de autodestruição.
  Adicionar filho "Spray" (cópia do sistema raiz, mesmo material): maxParticles 60; burst 20–30; startSize 0.05–0.14; startSpeed 4–7; startLifetime 0.3–0.6; gravityModifier 1.6; shape cone/hemisfério igual ao da raiz.
  HitBlood Critical: raiz maxParticles 220; burst 60–80; startSpeed 3–6; gravity 1. Filho "Spray": maxParticles 120; burst 45–60; size 0.06–0.16; speed 5–9; lifetime 0.35–0.7; gravity 1.6.
  Garantir que o objeto raiz ainda se destrói sozinho depois que todos os filhos terminam (o script raiz de guid e5da0001420392641a1eb6562707d2f1 cuida disso? confirme; se só olhar a raiz, a duração do filho deve caber no tempo dele).

Rules: comentários em português; não renomear nada; não reformatar; não commitar; não mexer em outros prefabs (Player/Enemy/Orc continuam com bloodSplatterVFX vazio e usam o do World manager).

Done when:
- Unity compila sem erro (read_console Error vazio) após refresh, com o editor fora de Play.
- `git diff --stat` desta tarefa só mostra os arquivos listados.
- Relatório final lista os valores antes/depois aplicados em cada sistema.
