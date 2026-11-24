AUTORIZAÇÃO: há alterações locais do usuário na árvore; trabalhe sobre elas e só nos arquivos listados.

Goal: O cartão de abertura deve começar já em preto total (sem mostrar o mundo e escurecer), o de final continua com fade.

Files: Assets/Scripts/Story/StoryUI.cs, Assets/Scripts/Story/StoryDirector.cs

Interface:
- StoryUI: `public Coroutine PlayCard(IList<string> lines, string footer = null, bool startBlack = false)`. Com `startBlack`, `cardGroup.alpha = 1` antes de iniciar a sequência e o fade de entrada do fundo é pulado (o resto igual).
- StoryDirector.Opening: chamar `ui.PlayCard(openingLines, null, true)`. O final continua `PlayCard(endingLines, endingFooter)`.

Rules: mudança mínima, nada mais muda. Nada de git. Não use ferramentas da Unity.

Done when: `git diff -- Assets/Scripts/Story` mostra só essas linhas.
