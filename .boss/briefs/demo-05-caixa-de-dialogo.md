AUTORIZAÇÃO: há alterações locais do usuário em outros arquivos; não toque neles. Trabalhe só nos 2 arquivos listados.

Goal: refazer a caixa de legenda/diálogo da história (hoje um retângulo preto chapado) e caprichar no "feel" do texto aparecendo.
Identidade do `design.md`: bronze sobre preto, fonte Cinzel, movimentos lentos e discretos ("nada pisca, nada salta"). Referência: legendas do Elden Ring.

Files:
- Assets/Scripts/Story/StoryUI.cs
- Assets/Art/UI/BrassSouls/Scripts/BrassGraphic.cs (só acrescentar uma forma)

## 1. BrassGraphic: nova forma `Band`
- Enum: acrescente `Band = 11` (não mude os ids existentes).
- Desenho: faixa de fundo com miolo sólido na cor do gráfico e bordas esfumadas até transparente nos 4 lados.
  Grade 3×3 de quads: xs = {xMin, xMin+.22w, xMax-.22w, xMax}, ys = {yMin, yMin+.3h, yMax-.3h, yMax};
  vértice com cor cheia só se estiver nas linhas internas (índice 1 ou 2) nos dois eixos, senão a mesma cor com alfa 0.
  Use os helpers `Corners`/`Quad` que já existem. Comentário de uma linha como os outros.

## 2. StoryUI: campos novos
- `[SerializeField] BrassSouls.UI.BrassUIPalette palette;` — se atribuído, cores vêm dele: texto = `palette.text`, nome do falante = `palette.highlight`,
  filetes/losangos = `palette.metal`, faixa = `palette.ink`, brilho da letra nascendo = `palette.highlight`.
  Sem paleta: texto = `textColor`, nome = `speakerColor`, metal = `speakerColor * .75` (alfa 1), faixa = preto, brilho = `speakerColor`.
  Resolva as cores uma vez no Awake.
- `[SerializeField] AudioClip letterTick;` e `[SerializeField, Range(0, 1)] float letterTickVolume = .5f;`
  Um `AudioSource` 2D criado no Awake neste GameObject (`playOnAwake = false`, `spatialBlend = 0`).
- Mantenha `charactersPerSecond` (40) e os campos existentes (estão serializados na cena).

## 3. Layout da legenda (substitui o bloco "Subtitles" do Awake; o cartão não muda de layout)
Tudo filho de `Subtitles` (âncora e pivô em (.5, 0), 1240 × 230, anchoredPosition (0, 24)); o `subtitleGroup` continua sendo o CanvasGroup dele.
- `Band`: BrassGraphic `Band` esticado no rect inteiro, cor = faixa com alfa .82, `raycastTarget = false`. Sem o `AddBackground` antigo.
- Cabeçalho (centro em y = 172 a partir da base):
  - `Speaker`: TMP 20, `characterSpacing = 6`, texto em MAIÚSCULAS (`ToUpperInvariant`), cor do nome, centrado, `textWrappingMode = NoWrap`, rect 700 × 32.
  - Dois filetes BrassGraphic `Fade` (cor metal, alfa .9), 220 × 1, pivô (0, .5). O da direita começa em x = +(meia largura do nome + 22) com escala (s, 1, 1);
    o da esquerda começa em x = −(meia largura do nome + 22) com escala (−s, 1, 1), para o lado forte ficar junto do nome. A meia largura sai de `speakerText.GetPreferredValues(texto).x / 2`.
  - Dois BrassGraphic `Diamond` 7 × 7 (metal) em x = ±(meia largura do nome + 13).
  - Sem falante (string vazia): esconda nome, filetes e losangos e mostre um BrassGraphic `Ornament` 260 × 20 (metal) no mesmo centro.
- `Text`: TMP centrado, rect 960 × 124 com a base em y = 26, tamanho 28 com auto-size 22–28 (como hoje), cor do texto. Ponha um CanvasGroup próprio nele (`textGroup`).

## 4. Animação da legenda (`SubtitleSequence`)
Todos os relógios usam `Time.unscaledDeltaTime` e CONGELAM enquanto `IsPlayingCard` (regra que já existe no `SubtitleStep`; reaproveite/generalize).
Easing: `EaseOutCubic(t) = 1 - (1-t)^3`.
- Entrada da caixa (só na primeira fala da sequência): `subtitleGroup.alpha` 0→1 e `Subtitles` y de 14 → 24, em .3 s.
- Entrada do falante (primeira fala e toda vez que o falante MUDA; se for igual ao da fala anterior, não anima de novo):
  nome com alfa 0→1 e `characterSpacing` 16→6 em .45 s; filetes com s de 0→1 em .5 s começando .08 s depois; losangos acompanham o alfa do nome.
  Sem falante: o `Ornament` faz escala X 0→1 em .5 s. Rode em paralelo com a revelação do texto (não bloqueie o texto).
- Troca de fala com a caixa aberta: só o `textGroup` faz 1→0 em .18 s, troca o texto, volta `textGroup.alpha = 1` e revela.
- Depois da revelação: espera o hold atual (`line.seconds > 0 ? line.seconds : Clamp(2 + .055 * len, 3, 9)`).
- Fim da sequência: `subtitleGroup.alpha` 1→0 e `Subtitles` y de 24 → 18 em .35 s. Depois restaure y = 24.
- `PlaySubtitles` continua igual por fora (para a rotina anterior, zera alfa, começa de novo com a entrada da caixa).

## 5. Revelação das letras (substitui o `Typewrite` atual; usado na legenda E no cartão)
Assinatura: `IEnumerator Reveal(TextMeshProUGUI text, System.Func<bool> stop, bool pauseDuringCard)`. Pare de usar `maxVisibleCharacters` (deixe sempre no padrão).
- Agenda: `text.ForceMeshUpdate(true)`; para cada caractere i de `textInfo.characterInfo` (até `characterCount`), `start[i]` = tempo acumulado.
  Cada caractere soma `1 / charactersPerSecond`. Pausa extra DEPOIS do caractere, só se o próximo for espaço/quebra ou se for o último: `, ; :` +.12 s; `. ! ? …` +.32 s; `—` +.18 s.
- Cada caractere visível anima por conta própria a partir de `start[i]`, com p = (relógio − start) / .22 e q = (relógio − start) / .45, ambos limitados a [0, 1]:
  alfa = cor original do vértice × `EaseOutCubic(p)`; posição = vértice original + (0, −7 × (1 − EaseOutCubic(p))) (a letra sobe 7 px até o lugar);
  cor RGB = `Color32.Lerp(brilho, cor original do vértice, q)` (a letra nasce dourada e "esfria" para a cor do texto; respeita cores de rich text).
- A cada quadro: `text.ForceMeshUpdate(true)`, aplica o estado acima nos 4 vértices de cada caractere visível (`meshInfo[materialReferenceIndex].vertices/colors32`, a partir de `vertexIndex`),
  e `text.UpdateVertexData(TMP_VertexDataUpdateFlags.Colors32 | TMP_VertexDataUpdateFlags.Vertices)`.
  Faça a PRIMEIRA aplicação antes do primeiro `yield` (senão o texto inteiro aparece por um quadro).
- Som: quando um caractere visível (não espaço) começa, e o contador de letras for par, `PlayOneShot(letterTick, letterTickVolume)` com `pitch` aleatório entre .92 e 1.08. Nada se `letterTick` for nulo.
- Termina quando o relógio passar do último `start` + .45 s, ou na hora se `stop()` for true (sem som). No fim, `text.ForceMeshUpdate(true)` para deixar a malha limpa e inteira.
- Relógio congela com `pauseDuringCard && IsPlayingCard`.

## 6. Cartão (`CardLine`)
Troque a chamada de `Typewrite` por `Reveal(cardText, () => skipCard, false)`. O resto (hold, fade de saída, skip) fica igual.

Rules: não mude a API pública (`PlaySubtitles`, `PlayCard`, `IsPlayingCard`, `IsPlayingSubtitles`, `StoryLine`), nem o layout do cartão, nem outros scripts. Nada de Feel/MMFeedbacks, nada de pacote novo.
Nada de cor literal nova além dos fallbacks descritos. Nada de git. Não use ferramentas da Unity.

Done when: os dois arquivos compilam de cabeça (confira usings: `BrassSouls.UI`, `TMPro`, `System`); mostre o diff dos dois arquivos no fim.
