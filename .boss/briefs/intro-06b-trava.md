Goal: Corrigir transição duplicada em Assets/Scripts/Cinematics/IntroCinematicPlayer.cs.

Files: só Assets/Scripts/Cinematics/IntroCinematicPlayer.cs. Nenhum comando git que altere estado. Não use a Unity.

Problema: Finish() reativa o EventSystem e põe IsPlaying = false antes da cena do mundo carregar; nesse intervalo o menu (atrás do fundo preto) pode receber Enter/gamepad e iniciar "Novo Jogo" de novo.

Mudança exata:
1. Em Finish(): REMOVA as linhas `RestoreEventSystem();` e `IsPlaying = false;` (o resto fica igual).
2. Em OnDestroy(): troque
       if (!finished)
           IsPlaying = false;
   por
       IsPlaying = false;
   (RestoreEventSystem() já é chamado ali.)
3. Atualize o comentário "O fundo preto permanece até a cena do menu ser descarregada." para: "O fundo preto, o menu bloqueado e IsPlaying permanecem até a cena do menu ser descarregada (ou até o fallback de 8 s)."

Done when: git diff -- Assets/Scripts/Cinematics/IntroCinematicPlayer.cs (arquivo não rastreado: mostre `Select-String -Path Assets/Scripts/Cinematics/IntroCinematicPlayer.cs -Pattern "IsPlaying|RestoreEventSystem"`) mostra IsPlaying = false só no OnDestroy e RestoreEventSystem() só no OnDestroy.
