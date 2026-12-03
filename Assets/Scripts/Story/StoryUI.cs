using System.Collections;
using System.Collections.Generic;
using BrassSouls.UI;
using TMPro;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.UI;

[System.Serializable]
public struct StoryLine
{
    public string speaker;
    [TextArea(2, 4)] public string text;
    public float seconds;
}

public class StoryUI : MonoBehaviour
{
    public static StoryUI instance;
    [SerializeField] TMP_FontAsset font;
    [SerializeField] Color textColor = new Color32(214, 207, 184, 255);
    [SerializeField] Color speakerColor = new Color32(232, 201, 140, 255);
    [SerializeField] int sortingOrder = 90;
    [SerializeField] float charactersPerSecond = 40f;
    // Falas de NPC/legendas revelam mais rápido que o cartão de tela cheia (que segue charactersPerSecond).
    [SerializeField] float caracteresPorSegundoLegenda = 65f;
    [SerializeField] BrassUIPalette palette;
    [SerializeField] AudioClip letterTick;
    [SerializeField, Range(0, 1)] float letterTickVolume = .5f;

    public bool IsPlayingCard { get; private set; }
    public bool IsPlayingSubtitles { get; private set; }

    CanvasGroup cardGroup, cardLettering, subtitleGroup, textGroup;
    TextMeshProUGUI cardText, speakerText, subtitleText;
    RectTransform canvasRect;
    RectTransform subtitles;
    BrassGraphic leftRule, rightRule, leftDiamond, rightDiamond, ornament;
    Color nameColor, metalColor, bandColor, letterGlow;
    AudioSource letterAudio;
    Coroutine cardRoutine, subtitleRoutine;
    float cardStarted;
    bool skipCard;
    // E/Enter durante uma legenda: completa a revelação ou avança para a próxima fala.
    const float AtrasoParaAvancar = .2f; // o mesmo E que abriu o diálogo não pula a primeira fala
    float tempoDaLinha; // só conta tempo com o jogo rodando (fora da pausa e do cartão)
    int ultimoFramePausado = -10;
    bool avancarLegenda;
    CanvasGroup dicaContinuar;

    void Awake()
    {
        instance = this;
        nameColor = palette ? palette.highlight : speakerColor;
        metalColor = palette ? palette.metal : BrassUIPalette.WithAlpha(speakerColor * .75f, 1);
        bandColor = palette ? palette.ink : Color.black;
        letterGlow = Color.Lerp(palette ? palette.highlight : speakerColor, Color.white, .35f);
        if (palette) textColor = palette.text;
        letterAudio = gameObject.AddComponent<AudioSource>();
        letterAudio.playOnAwake = false;
        letterAudio.spatialBlend = 0;
        GameObject canvasObject = new GameObject("Story Canvas", typeof(RectTransform), typeof(Canvas), typeof(CanvasScaler));
        canvasObject.transform.SetParent(transform, false);
        canvasRect = canvasObject.GetComponent<RectTransform>();
        Canvas canvas = canvasObject.GetComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        canvas.sortingOrder = sortingOrder;
        CanvasScaler scaler = canvasObject.GetComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1920, 1080);
        scaler.matchWidthOrHeight = 1;

        subtitles = CreateRect("Subtitles", canvasRect, new Vector2(.5f, 0), new Vector2(.5f, 0));
        subtitles.pivot = new Vector2(.5f, 0);
        subtitles.sizeDelta = new Vector2(1240, 230);
        subtitles.anchoredPosition = new Vector2(0, 24);
        subtitleGroup = AddGroup(subtitles);
        BrassGraphic band = CreateRect("Band", subtitles, Vector2.zero, Vector2.one).gameObject.AddComponent<BrassGraphic>();
        band.shape = BrassGraphic.Shape.Band;
        band.color = BrassUIPalette.WithAlpha(bandColor, .92f);
        band.raycastTarget = false;
        speakerText = CreateText("Speaker", subtitles, 20, nameColor, new Vector2(.5f, 0), new Vector2(.5f, 0));
        speakerText.rectTransform.sizeDelta = new Vector2(700, 32);
        speakerText.rectTransform.anchoredPosition = new Vector2(0, 172);
        speakerText.characterSpacing = 6;
        speakerText.textWrappingMode = TextWrappingModes.NoWrap;
        leftRule = CreateDecoration("Left Rule", BrassGraphic.Shape.Fade, new Vector2(220, 1), BrassUIPalette.WithAlpha(metalColor, .9f));
        rightRule = CreateDecoration("Right Rule", BrassGraphic.Shape.Fade, new Vector2(220, 1), BrassUIPalette.WithAlpha(metalColor, .9f));
        leftRule.rectTransform.pivot = rightRule.rectTransform.pivot = new Vector2(0, .5f);
        leftDiamond = CreateDecoration("Left Diamond", BrassGraphic.Shape.Diamond, new Vector2(7, 7), metalColor);
        rightDiamond = CreateDecoration("Right Diamond", BrassGraphic.Shape.Diamond, new Vector2(7, 7), metalColor);
        ornament = CreateDecoration("Ornament", BrassGraphic.Shape.Ornament, new Vector2(260, 20), metalColor);
        subtitleText = CreateText("Text", subtitles, 28, textColor, new Vector2(.5f, 0), new Vector2(.5f, 0));
        subtitleText.rectTransform.pivot = new Vector2(.5f, 0);
        subtitleText.rectTransform.sizeDelta = new Vector2(960, 124);
        subtitleText.rectTransform.anchoredPosition = new Vector2(0, 26);
        subtitleText.enableAutoSizing = true;
        subtitleText.fontSizeMin = 22;
        subtitleText.fontSizeMax = 28;
        textGroup = AddGroup(subtitleText.rectTransform);
        TextMeshProUGUI dica = CreateText("Continue Hint", subtitles, 17, new Color(textColor.r, textColor.g, textColor.b, .45f), new Vector2(1, 0), new Vector2(1, 0));
        dica.rectTransform.pivot = new Vector2(1, 0);
        dica.rectTransform.sizeDelta = new Vector2(260, 22);
        dica.rectTransform.anchoredPosition = new Vector2(-48, 4);
        dica.alignment = TextAlignmentOptions.BottomRight;
        dica.textWrappingMode = TextWrappingModes.NoWrap;
        dica.text = "E — continuar";
        dicaContinuar = AddGroup(dica.rectTransform);

        RectTransform card = CreateRect("Card", canvasRect, Vector2.zero, Vector2.one);
        cardGroup = AddGroup(card);
        AddBackground(card, Color.black);
        cardText = CreateText("Text", card, 40, textColor, new Vector2(.5f, .5f), new Vector2(.5f, .5f));
        cardText.rectTransform.sizeDelta = new Vector2(1200, 650);
        cardLettering = AddGroup(cardText.rectTransform);
        TextMeshProUGUI hint = CreateText("Skip", card, 22, new Color(textColor.r, textColor.g, textColor.b, .4f), new Vector2(.65f, .035f), new Vector2(.96f, .085f));
        hint.alignment = TextAlignmentOptions.BottomRight;
        hint.text = "Enter — pular";
        card.gameObject.SetActive(false);
    }

    void Update()
    {
        if (!IsPlayingCard)
        {
            LerAvancoDaLegenda();
            return;
        }
        cardText.rectTransform.sizeDelta = new Vector2(Mathf.Max(1, Mathf.Min(1200, canvasRect.rect.width - 120)), 650);
        if (Time.unscaledTime - cardStarted < 1) return;
        Keyboard keyboard = Keyboard.current;
        Gamepad gamepad = Gamepad.current;
        if ((keyboard != null && (keyboard.enterKey.wasPressedThisFrame || keyboard.escapeKey.wasPressedThisFrame)) ||
            (gamepad != null && gamepad.startButton.wasPressedThisFrame))
            skipCard = true;
    }

    // Pausa (Esc) ou Configurações abertas: as legendas congelam e retomam de onde pararam.
    static bool JogoPausado => MenuDoJogo.Aberto || Time.timeScale == 0;

    void LerAvancoDaLegenda()
    {
        if (!IsPlayingSubtitles) return;
        if (JogoPausado || (PlayerUIManager.instance && PlayerUIManager.instance.menuWindowsIsOpen))
        {
            ultimoFramePausado = Time.frameCount;
            return;
        }
        // a tecla que fechou o menu (Enter no "Continuar") não avança a fala no mesmo frame nem no seguinte
        if (Time.frameCount - ultimoFramePausado <= 1) return;
        tempoDaLinha += Time.unscaledDeltaTime;
        if (avancarLegenda || tempoDaLinha < AtrasoParaAvancar) return;
        Keyboard keyboard = Keyboard.current;
        if (keyboard != null && (keyboard.eKey.wasPressedThisFrame || keyboard.enterKey.wasPressedThisFrame || keyboard.numpadEnterKey.wasPressedThisFrame))
            avancarLegenda = true;
    }

    public Coroutine PlayCard(IList<string> lines, string footer = null, bool startBlack = false)
    {
        if (cardRoutine != null) StopCoroutine(cardRoutine);
        IsPlayingCard = true;
        skipCard = false;
        cardStarted = Time.unscaledTime;
        cardGroup.alpha = startBlack ? 1 : 0;
        cardLettering.alpha = 0;
        cardGroup.gameObject.SetActive(true);
        subtitleGroup.gameObject.SetActive(false);
        cardRoutine = StartCoroutine(CardSequence(lines, footer, startBlack));
        return cardRoutine;
    }

    IEnumerator CardSequence(IList<string> lines, string footer, bool startBlack)
    {
        if (!startBlack) yield return CardFade(cardGroup, 1, 1.2f);
        cardText.fontSize = 40;
        if (lines != null)
        {
            foreach (string line in lines)
            {
                if (skipCard) break;
                yield return CardLine(line);
            }
        }
        if (!skipCard && !string.IsNullOrEmpty(footer))
        {
            cardText.fontSize = 30;
            yield return CardLine(footer);
        }
        // O texto acompanha a saída para não desaparecer bruscamente ao pular.
        yield return CardFade(cardGroup, 0, 1.2f, false);
        cardLettering.alpha = 0;
        cardGroup.gameObject.SetActive(false);
        IsPlayingCard = false;
        subtitleGroup.gameObject.SetActive(true);
        cardRoutine = null;
    }

    IEnumerator CardLine(string line)
    {
        cardText.text = line ?? "";
        cardLettering.alpha = 1;
        yield return Reveal(cardText, () => skipCard, false);
        float remaining = Mathf.Max(3.2f, 1.5f + .045f * cardText.text.Length);
        while (remaining > 0 && !skipCard)
        {
            yield return null;
            remaining -= Time.unscaledDeltaTime;
        }
        if (!skipCard) yield return CardFade(cardLettering, 0, .6f);
    }

    IEnumerator CardFade(CanvasGroup group, float target, float duration, bool allowSkip = true)
    {
        float initial = group.alpha;
        float elapsed = 0;
        while (elapsed < duration)
        {
            if (allowSkip && skipCard) yield break;
            group.alpha = Mathf.Lerp(initial, target, elapsed / duration);
            yield return null;
            elapsed += Time.unscaledDeltaTime;
        }
        group.alpha = target;
    }

    public void PlaySubtitles(IList<StoryLine> lines)
    {
        if (subtitleRoutine != null) StopCoroutine(subtitleRoutine);
        subtitleGroup.alpha = 0;
        subtitles.anchoredPosition = new Vector2(0, 24);
        avancarLegenda = false;
        tempoDaLinha = 0;
        dicaContinuar.alpha = 1; // aparece e some junto com a faixa
        IsPlayingSubtitles = lines != null && lines.Count > 0;
        subtitleRoutine = IsPlayingSubtitles ? StartCoroutine(SubtitleSequence(lines)) : null;
    }

    IEnumerator SubtitleSequence(IList<StoryLine> lines)
    {
        bool first = true;
        string previousSpeaker = null;
        foreach (StoryLine line in lines)
        {
            while (IsPlayingCard) yield return null;
            if (!first)
                yield return SubtitleStep(.18f, t => textGroup.alpha = 1 - t);
            string speaker = (line.speaker ?? "").ToUpperInvariant();
            bool speakerChanged = first || speaker != previousSpeaker;
            if (speakerChanged) SetSpeaker(speaker);
            subtitleText.text = line.text ?? "";
            textGroup.alpha = 0;
            if (first)
                yield return SubtitleStep(.3f, t =>
                {
                    subtitleGroup.alpha = t;
                    subtitles.anchoredPosition = new Vector2(0, Mathf.Lerp(14, 24, t));
                });
            textGroup.alpha = 1;
            avancarLegenda = false;
            tempoDaLinha = 0;
            // Advance both iterators here so replacing this sequence also stops its header animation.
            IEnumerator reveal = Reveal(subtitleText, () => avancarLegenda, true, caracteresPorSegundoLegenda);
            IEnumerator header = speakerChanged ? AnimateSpeaker() : null;
            bool revealing = true, animating = header != null;
            while (revealing || animating)
            {
                if (revealing)
                {
                    revealing = reveal.MoveNext();
                    // O aperto que completou a fala não conta também como avanço.
                    if (!revealing) avancarLegenda = false;
                }
                if (animating) animating = header.MoveNext();
                if (revealing || animating) yield return null;
            }
            float hold = line.seconds > 0 ? line.seconds : Mathf.Clamp(1.2f + .035f * subtitleText.text.Length, 2.5f, 6);
            yield return SubtitleStep(hold, null, true, () => avancarLegenda);
            avancarLegenda = false;
            previousSpeaker = speaker;
            first = false;
        }
        yield return SubtitleStep(.35f, t =>
        {
            subtitleGroup.alpha = 1 - t;
            subtitles.anchoredPosition = new Vector2(0, Mathf.Lerp(24, 18, t));
        });
        subtitleGroup.alpha = 0;
        dicaContinuar.alpha = 0;
        subtitles.anchoredPosition = new Vector2(0, 24);
        IsPlayingSubtitles = false;
        subtitleRoutine = null;
    }

    void SetSpeaker(string speaker)
    {
        bool named = !string.IsNullOrEmpty(speaker);
        speakerText.text = speaker;
        speakerText.gameObject.SetActive(named);
        leftRule.gameObject.SetActive(named);
        rightRule.gameObject.SetActive(named);
        leftDiamond.gameObject.SetActive(named);
        rightDiamond.gameObject.SetActive(named);
        ornament.gameObject.SetActive(!named);
        speakerText.characterSpacing = 6;
        float halfWidth = speakerText.GetPreferredValues(speaker).x / 2;
        leftRule.rectTransform.anchoredPosition = new Vector2(-(halfWidth + 22), 172);
        rightRule.rectTransform.anchoredPosition = new Vector2(halfWidth + 22, 172);
        leftDiamond.rectTransform.anchoredPosition = new Vector2(-(halfWidth + 13), 172);
        rightDiamond.rectTransform.anchoredPosition = new Vector2(halfWidth + 13, 172);
        ApplySpeakerAnimation(0);
    }

    IEnumerator AnimateSpeaker()
    {
        return SubtitleStep(.58f, t => ApplySpeakerAnimation(t * .58f), false);
    }

    void ApplySpeakerAnimation(float elapsed)
    {
        float nameAlpha = EaseOutCubic(Mathf.Clamp01(elapsed / .45f));
        speakerText.color = BrassUIPalette.WithAlpha(nameColor, nameColor.a * nameAlpha);
        speakerText.characterSpacing = Mathf.Lerp(16, 6, nameAlpha);
        leftDiamond.color = rightDiamond.color = BrassUIPalette.WithAlpha(metalColor, metalColor.a * nameAlpha);
        float scale = EaseOutCubic(Mathf.Clamp01((elapsed - .08f) / .5f));
        leftRule.rectTransform.localScale = new Vector3(-scale, 1, 1);
        rightRule.rectTransform.localScale = new Vector3(scale, 1, 1);
        ornament.rectTransform.localScale = new Vector3(EaseOutCubic(Mathf.Clamp01(elapsed / .5f)), 1, 1);
    }

    IEnumerator Reveal(TextMeshProUGUI text, System.Func<bool> stop, bool pauseDuringCard, float speed = 0)
    {
        if (speed <= 0) speed = charactersPerSecond;
        text.ForceMeshUpdate(true);
        int characterCount = text.textInfo.characterCount;
        float[] starts = new float[characterCount];
        float scheduled = 0;
        for (int i = 0; i < characterCount; i++)
        {
            starts[i] = scheduled;
            scheduled += 1 / Mathf.Max(.01f, speed);
            if (i + 1 == characterCount || char.IsWhiteSpace(text.textInfo.characterInfo[i + 1].character))
            {
                switch (text.textInfo.characterInfo[i].character)
                {
                    case ',': case ';': case ':': scheduled += .12f; break;
                    case '.': case '!': case '?': case '…': scheduled += .32f; break;
                    case '—': scheduled += .18f; break;
                }
            }
        }
        float elapsed = 0;
        float duration = characterCount > 0 ? starts[characterCount - 1] + .45f : 0;
        int nextSound = 0, letterCount = 0;
        while (elapsed < duration && !stop())
        {
            text.ForceMeshUpdate(true);
            for (int i = 0; i < characterCount; i++)
            {
                TMP_CharacterInfo character = text.textInfo.characterInfo[i];
                if (!character.isVisible) continue;
                float progress = EaseOutCubic(Mathf.Clamp01((elapsed - starts[i]) / .22f));
                float cooling = Mathf.Clamp01((elapsed - starts[i]) / .45f);
                TMP_MeshInfo mesh = text.textInfo.meshInfo[character.materialReferenceIndex];
                for (int j = 0; j < 4; j++)
                {
                    int vertex = character.vertexIndex + j;
                    Color32 original = mesh.colors32[vertex];
                    Color32 tint = Color32.Lerp((Color32)letterGlow, original, cooling);
                    tint.a = (byte)(original.a * progress);
                    mesh.colors32[vertex] = tint;
                    mesh.vertices[vertex] += new Vector3(0, -7 * (1 - progress), 0);
                }
            }
            text.UpdateVertexData(TMP_VertexDataUpdateFlags.Colors32 | TMP_VertexDataUpdateFlags.Vertices);
            // Legendas (pauseDuringCard) congelam durante o cartão e a pausa; o cartão segue como antes.
            bool frozen = pauseDuringCard && (IsPlayingCard || JogoPausado);
            if (!frozen)
            {
                while (nextSound < characterCount && starts[nextSound] <= elapsed)
                {
                    TMP_CharacterInfo character = text.textInfo.characterInfo[nextSound++];
                    if (!character.isVisible || char.IsWhiteSpace(character.character)) continue;
                    letterCount++;
                    if (letterCount % 2 == 0 && letterTick)
                    {
                        letterAudio.pitch = Random.Range(.92f, 1.08f);
                        letterAudio.PlayOneShot(letterTick, letterTickVolume);
                    }
                }
            }
            yield return null;
            if (!(pauseDuringCard && (IsPlayingCard || JogoPausado))) elapsed += Time.unscaledDeltaTime;
        }
        text.ForceMeshUpdate(true);
    }

    static float EaseOutCubic(float t)
    {
        return 1 - (1 - t) * (1 - t) * (1 - t);
    }

    IEnumerator SubtitleStep(float duration, System.Action<float> apply, bool ease = true, System.Func<bool> skip = null)
    {
        float elapsed = 0;
        while (elapsed < duration)
        {
            // Cartões e a pausa suspendem também o relógio da legenda.
            while (IsPlayingCard || JogoPausado) yield return null;
            if (skip != null && skip()) break;
            float progress = elapsed / duration;
            apply?.Invoke(ease ? EaseOutCubic(progress) : progress);
            yield return null;
            if (!IsPlayingCard && !JogoPausado) elapsed += Time.unscaledDeltaTime;
        }
        while (IsPlayingCard || JogoPausado) yield return null;
        apply?.Invoke(1);
    }

    BrassGraphic CreateDecoration(string objectName, BrassGraphic.Shape shape, Vector2 size, Color color)
    {
        RectTransform rect = CreateRect(objectName, subtitles, new Vector2(.5f, 0), new Vector2(.5f, 0));
        rect.sizeDelta = size;
        rect.anchoredPosition = new Vector2(0, 172);
        BrassGraphic graphic = rect.gameObject.AddComponent<BrassGraphic>();
        graphic.shape = shape;
        graphic.color = color;
        graphic.raycastTarget = false;
        return graphic;
    }

    RectTransform CreateRect(string objectName, Transform parent, Vector2 min, Vector2 max)
    {
        RectTransform rect = new GameObject(objectName, typeof(RectTransform)).GetComponent<RectTransform>();
        rect.SetParent(parent, false);
        rect.anchorMin = min;
        rect.anchorMax = max;
        rect.offsetMin = rect.offsetMax = Vector2.zero;
        return rect;
    }

    CanvasGroup AddGroup(RectTransform rect)
    {
        CanvasGroup group = rect.gameObject.AddComponent<CanvasGroup>();
        group.alpha = 0;
        group.blocksRaycasts = false;
        group.interactable = false;
        return group;
    }

    void AddBackground(RectTransform rect, Color color)
    {
        Image image = rect.gameObject.AddComponent<Image>();
        image.color = color;
        image.raycastTarget = false;
    }

    TextMeshProUGUI CreateText(string objectName, Transform parent, float size, Color color, Vector2 min, Vector2 max)
    {
        TextMeshProUGUI text = CreateRect(objectName, parent, min, max).gameObject.AddComponent<TextMeshProUGUI>();
        if (font) text.font = font;
        text.fontSize = size;
        text.color = color;
        text.alignment = TextAlignmentOptions.Center;
        text.textWrappingMode = TextWrappingModes.Normal;
        text.raycastTarget = false;
        // O kerning da Cinzel tem pares com o espaço ("s " -16, "o " +16) que colam ou dobram palavras.
        text.fontFeatures = new List<UnityEngine.TextCore.OTL_FeatureTag>();
        return text;
    }

    void OnDestroy()
    {
        if (instance == this) instance = null;
    }
}
