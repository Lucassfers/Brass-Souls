AUTORIZAÇÃO: há alterações locais do usuário; trabalhe sobre elas.

FERRAMENTAS: no `codex exec` só `execute_code` (e leituras do `unityMCP`) são aprovadas. Faça tudo por `execute_code`, em chamadas curtas.
PRONTIDÃO: o `StoryUI.cs` JÁ FOI recompilado com sucesso (console sem erros) — pule o passo 1. O `mcpforunity://editor/state` mostra `ready_for_tools: false` com `stale_status` quando a Unity não tem mudança para relatar; isso NÃO bloqueia. Considere o Editor pronto quando `compilation.is_compiling` e `is_domain_reload_pending` forem false (ou quando um `execute_code` simples, como `return EditorApplication.isCompiling;`, responder false). Use essa mesma regra ao entrar/sair do Play (`EditorApplication.isPlaying`).

Goal: Aplicar a nova cor do falante na cena e provar com capturas que a legenda não cobre mais os quick slots da HUD.

Files: `Assets/Scenes/Scene_World_02.unity` (só o campo `speakerColor` do componente `StoryUI` em `História da Demo`), capturas novas em `UIReview/Visual/`.

Passos:
1. `AssetDatabase.Refresh()` e aguarde compilar (o `StoryUI.cs` mudou). Console sem erros de `Assets/Scripts/Story/`.
2. Abra a Scene_World_02 (se outra cena estiver suja, pare). No `StoryUI`, via `SerializedObject`, `speakerColor` = (232,201,140,255)/255. Marque suja e salve. Nada mais muda na cena.
3. Repita o fluxo do brief `.boss/briefs/demo-03-teste.md`, passos 0, 1, 2 e 3 (pule o cartão por reflexão), depois só: teleporte até o `Batedor da Ordem`, posicione o jogador de lado para ele (o batedor visível), chame `Interact(player)` e capture `teste_04b_batedor.png`; depois a `Nota - Casa`, capture `teste_03b_nota_casa.png`.
4. Saia do Play e faça o passo 8 daquele brief (EditorSettings e saves: conferir, não apagar).

Rules: não mexa em nada além do campo citado. Nada de git além de `git status --short`.

Done when: as 2 capturas existem; na resposta: a legenda cobre os quick slots? o nome do falante está legível? erros do console (ou "nenhum"), EditorSettings e saves.
