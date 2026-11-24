AUTORIZAÇÃO: há alterações locais do usuário em outros arquivos; não toque neles. Trabalhe só no arquivo listado.

Goal: efeito "máquina de escrever" (letras aparecendo uma a uma) em TODO texto de história: legendas/falas (`PlaySubtitles`) e cartões de abertura/final (`PlayCard`). Tudo passa pelo `StoryUI`, então a mudança é só nele.

Files: Assets/Scripts/Story/StoryUI.cs

Mudanças:
- Novo campo `[SerializeField] float charactersPerSecond = 40f;` junto dos outros campos serializados.
- Novo helper `IEnumerator Typewrite(TextMeshProUGUI text, System.Func<bool> stop, bool pauseDuringCard)`:
  usa `text.maxVisibleCharacters`, conta caracteres com `text.ForceMeshUpdate()` + `text.textInfo.characterCount` (não use `text.text.Length`: tags rich text não contam),
  começa em 0 e avança por `Time.unscaledDeltaTime * charactersPerSecond` até mostrar tudo.
  Se `stop()` ficar true, sai do loop. Se `pauseDuringCard` e `IsPlayingCard`, não avança (mesma regra do `SubtitleStep`).
  Ao terminar (normal ou por stop), `maxVisibleCharacters = 99999` para o texto ficar inteiro.
- Legenda (`SubtitleSequence`): depois de setar `subtitleText.text`, zere `subtitleText.maxVisibleCharacters = 0` ANTES do fade de entrada (senão o texto pisca inteiro).
  Ordem: fade de entrada .25s (com o texto vazio, nome do falante já visível) -> `Typewrite(subtitleText, () => false, true)` -> hold (mesmo cálculo atual, agora contado depois do texto todo à mostra) -> fade de saída.
- Cartão (`CardLine`): depois de setar `cardText.text`, `cardText.maxVisibleCharacters = 0`, `cardLettering.alpha = 1` direto (sem o fade de .6s de entrada),
  depois `Typewrite(cardText, () => skipCard, false)`, depois o hold atual e o fade de saída atual.
  O footer também passa por `CardLine`, então ganha o efeito de graça.
  (Ao pular, o `Typewrite` sai com o texto inteiro, e o fade final do `CardSequence` precisa dele assim.)

Rules: nada além disso muda (layout, cores, tempos de fade, skip, API pública ficam iguais). Sem som por letra. Sem Feel/MMFeedbacks. Nada de git. Não use ferramentas da Unity.

Done when: o arquivo compila de cabeça (usings já existem: System.Collections, TMPro, UnityEngine); mostre no fim o diff de `Assets/Scripts/Story/StoryUI.cs`.
