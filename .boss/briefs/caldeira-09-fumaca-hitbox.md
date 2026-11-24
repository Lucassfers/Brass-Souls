Goal: (1) fumaça da Caldeira da Ordem constante, sem o pulso de baforadas; (2) colisão do caldeirão num cubo único que o jogador não consegue subir.

AUTORIZAÇÃO: árvore de trabalho suja com trabalho do usuário; pode trabalhar sobre ela. Não faça commit/stash/checkout/restore.

Files (só estes):
- Assets/Scripts/Environment/CaldeiraVisual.cs
- Assets/Prefabs/Interactable Objects/Caldeira da Ordem.prefab (SÓ pela Unity, via execute_code)

## 1. CaldeiraVisual.cs — remover o ritmo de baforadas
- Remover os campos intervaloBaforada, chancePausa, vaporOcioso (e o Header "Baforadas"), e o estado proximaBaforada, tempoPulso, baforadasDePartida, os métodos AgendarBaforada, AtualizarBaforadas, Baforada e todas as chamadas/atribuições a eles (em SetLit, Update e no trecho de 2,0 s da ignição).
- No volume: _Burst = vaporBurst (só o da ignição) e _Fade = vaporFade. _Fill continua igual.
- MANTER todo o resto: subida da ignição aos 2,0 s (vaporFill/vaporBurst/AtualizarVapor), dissipação ao apagar, ponteiro, válvula, Éter, luz, vaporChamine, vaporApito.

## 2. Prefab — colisão
No GameObject raiz "Caldeira da Ordem":
- O BoxCollider existente (center (0, 0.12, 0), size (1.05, 0.24, 1.04)) passa a ser center (0, 0.73, 0), size (1.05, 1.46, 1.04) — cobre base e corpo inteiro (a malha vai de y=0 a 1,457).
- Remover o CapsuleCollider (fica redundante dentro do cubo).
- Não mexer no SphereCollider trigger do filho "Interactable Collider" nem em mais nada. Conferir que a referência interactableCollider do CaldeiraDaOrdemInteractable não apontava para o CapsuleCollider removido (se apontar, avise e NÃO remova).

Unity (unityMCP, SOMENTE via execute_code; ignore ready_for_tools/stale_status; use EditorApplication.isCompiling): Refresh; console sem erro C#; conferir no prefab o BoxCollider novo, ausência do CapsuleCollider e nenhuma referência Missing. Não abra nem salve cenas.

Done when: compila sem erro; prefab conferido; `grep -n "Baforada\|tempoPulso\|vaporOcioso" Assets/Scripts/Environment/CaldeiraVisual.cs` vazio; git status sem mudanças fora da lista.
