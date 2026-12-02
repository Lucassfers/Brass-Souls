Goal: mostrar, no início da demo (primeira vez, depois da abertura), uma sequência de cards de tutorial das mecânicas, no estilo visual do StoryUI (latão/Elden Ring).

Files (só estes):
- Assets/Scripts/Story/StoryUI.cs
- Assets/Scripts/Story/StoryDirector.cs
NÃO mexa em cena, prefab, .meta ou qualquer outro arquivo.

Interface:
1. Em StoryUI.cs, ao lado de `StoryLine`, adicione:
   [System.Serializable] public struct TutorialCard { public string title; public string keys; [TextArea(2, 4)] public string text; }
2. Em StoryUI: `public bool IsPlayingTutorial { get; private set; }` e
   `public Coroutine PlayTutorial(IList<TutorialCard> cards)`.
   - UI criada no Awake com os helpers existentes (CreateRect, CreateText, AddGroup, BrassGraphic, font, palette, metalColor, nameColor, textColor, bandColor). Nada de assets novos.
   - Card NÃO modal (multiplayer: não mexer em Time.timeScale, não bloquear input do player). Painel ~560x260, ancorado à esquerda no meio da tela (anchor (0,.5), anchoredPosition x≈+60), fundo BrassGraphic Band ou Panel com bandColor alpha .9, linha/ornamento de metal.
   - Conteúdo: título (cor nameColor, characterSpacing 6, maiúsculo), linha `keys` em destaque (texto com as teclas, ex.: "W A S D"), corpo `text`, rodapé pequeno à direita "N / total   ·   Enter — próximo   ·   Backspace — pular tutorial" com textMuted/alpha .45.
   - Entrada/saída: fade + leve slide (0.3 s, EaseOutCubic, Time.unscaledDeltaTime). Troca de card: fade do conteúdo.
   - Avança com Enter/NumpadEnter (teclado) ou botão sul do Gamepad; Backspace (ou botão leste do gamepad) encerra tudo. Ignorar entrada nos primeiros 0.4 s de cada card. NÃO use E nem Esc (E é interação, Esc é pausa).
   - Enquanto JogoPausado, PlayerUIManager.instance.menuWindowsIsOpen, IsPlayingCard ou IsPlayingSubtitles: esconder o painel (alpha 0) e não ler input; reaparece depois.
   - Sem auto-avanço por tempo. No fim: IsPlayingTutorial = false.
3. Em StoryDirector.cs: novo campo `[SerializeField] TutorialCard[] tutorialCards = { ... }` com os valores padrão abaixo (Unity usa o inicializador na cena existente). Em `Opening()`, depois de `ui.PlaySubtitles(afterOpening)`: esperar `ui.IsPlayingSubtitles` virar false (e !endingStarted), aí `yield return ui.PlayTutorial(tutorialCards)` se houver cards.

Cards padrão (pt-BR, com acentos corretos):
- "Movimento" | "W A S D  ·  Mouse  ·  Shift (segurar)" | "Ande com WASD e gire a câmera com o mouse. Segure Shift para correr — correr gasta stamina."
- "Ataque" | "Clique esquerdo  ·  Shift + Clique esquerdo" | "Clique esquerdo para golpes leves em sequência. Shift + clique esquerdo dá um golpe pesado; segure para carregá-lo."
- "Defesa" | "Botão direito (segurar)  ·  Botão direito (tocar)" | "Segure o botão direito para erguer a guarda. Toque no instante do golpe inimigo para aparar e abrir uma brecha."
- "Rolamento" | "Espaço + direção" | "Role na direção em que se move para atravessar ataques. Rolar também quebra barris e caixas no caminho."
- "Backstep" | "Espaço (parado)" | "Sem se mover, Espaço faz um passo rápido para trás — ótimo para sair do alcance sem perder o inimigo de vista."
- "Travar alvo" | "Botão do meio do mouse" | "Trave a câmera no inimigo mais próximo. Mova o mouse para trocar de alvo."
- "Interação" | "E" | "Aproxime-se de portões, itens e pessoas e aperte E para interagir."

Rules: C# no estilo do arquivo (comentários curtos em português, só o porquê). Não refatore o código existente. Unity 6 / TMP já usados no arquivo.

Done when: `git diff --stat` mostra só os 2 arquivos; o código compila logicamente (sem tipos inexistentes; usa apenas APIs já presentes no arquivo ou UnityEngine/InputSystem padrão).
