AUTORIZAÇÃO: há alterações locais do usuário; trabalhe sobre elas, sem descartar nada.

FERRAMENTAS: no `codex exec` só `execute_code` (e leituras do `unityMCP`) são aprovadas para a Unity. Editar os 2 scripts abaixo com edição de arquivo normal.
PRONTIDÃO: Editor pronto quando `compilation.is_compiling` e `is_domain_reload_pending` forem false (ou `return EditorApplication.isCompiling;` responder false). Mesma regra para Play.

Goal: a faixa da legenda quase some sobre o chão claro; dar contraste e deixar o brilho da letra nascendo mais visível.

Files:
- Assets/Art/UI/BrassSouls/Scripts/BrassGraphic.cs — na forma `Band`, o esfumado vertical passa de `.3f` para `.18f` (só isso; o horizontal `.22f` fica).
- Assets/Scripts/Story/StoryUI.cs — no Awake:
  - alfa da faixa: `.82f` → `.92f`;
  - `letterGlow` = `Color.Lerp(<valor atual>, Color.white, .35f)` (token "pressionado" do design.md), para paleta e fallback.
Nada mais muda.

Depois:
1. `AssetDatabase.Refresh()`, aguarde compilar; console sem erros de `Assets/Scripts/Story/` nem de `BrassGraphic`.
2. Repita `.boss/briefs/demo-05b-cena-e-teste.md` passos 3, 4 (só a captura `dialogo_03b_objetivo_completo.png` aos ~3 s depois de pular o cartão) e 5 (só `dialogo_06b_batedor_completo.png` aos ~4 s), depois 7 e 8. Não refaça o passo 2 (a cena já está ligada).

Rules: não altere cena, prefab nem settings. Nada de git além de `git status --short` no fim.

Done when: as 2 capturas existem; resposta lista erros do console (ou "nenhum"), EditorSettings e saves.
