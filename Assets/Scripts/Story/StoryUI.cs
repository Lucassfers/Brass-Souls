using System.Collections;
using System.Collections.Generic;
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

    public bool IsPlayingCard { get; private set; }
    public bool IsPlayingSubtitles { get; private set; }

    CanvasGroup cardGroup, cardLettering, subtitleGroup;
    TextMeshProUGUI cardText, speakerText, subtitleText;
    RectTransform canvasRect;
    Coroutine cardRoutine, subtitleRoutine;
    float cardStarted;
    bool skipCard;

    void Awake()
    {
        instance = this;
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

        RectTransform subtitles = CreateRect("Subtitles", canvasRect, new Vector2(.22f, .03f), new Vector2(.78f, .18f));
        subtitleGroup = AddGroup(subtitles);
        AddBackground(subtitles, new Color(0, 0, 0, .55f));
        speakerText = CreateText("Speaker", subtitles, 24, speakerColor, new Vector2(.03f, .74f), new Vector2(.97f, .97f));
        subtitleText = CreateText("Text", subtitles, 30, textColor, new Vector2(.03f, .06f), new Vector2(.97f, .74f));
        subtitleText.enableAutoSizing = true;
        subtitleText.fontSizeMin = 22;
        subtitleText.fontSizeMax = 30;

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
        if (!IsPlayingCard) return;
        cardText.rectTransform.sizeDelta = new Vector2(Mathf.Max(1, Mathf.Min(1200, canvasRect.rect.width - 120)), 650);
        if (Time.unscaledTime - cardStarted < 1) return;
        Keyboard keyboard = Keyboard.current;
        Gamepad gamepad = Gamepad.current;
        if ((keyboard != null && (keyboard.enterKey.wasPressedThisFrame || keyboard.escapeKey.wasPressedThisFrame)) ||
            (gamepad != null && gamepad.startButton.wasPressedThisFrame))
            skipCard = true;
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
        yield return CardFade(cardLettering, 1, .6f);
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
        IsPlayingSubtitles = lines != null && lines.Count > 0;
        subtitleRoutine = IsPlayingSubtitles ? StartCoroutine(SubtitleSequence(lines)) : null;
    }

    IEnumerator SubtitleSequence(IList<StoryLine> lines)
    {
        foreach (StoryLine line in lines)
        {
            while (IsPlayingCard) yield return null;
            speakerText.text = line.speaker ?? "";
            speakerText.gameObject.SetActive(!string.IsNullOrEmpty(line.speaker));
            subtitleText.text = line.text ?? "";
            yield return SubtitleStep(.25f, 0, 1);
            float hold = line.seconds > 0 ? line.seconds : Mathf.Clamp(2 + .055f * subtitleText.text.Length, 3, 9);
            yield return SubtitleStep(hold, 1, 1);
            yield return SubtitleStep(.25f, 1, 0);
        }
        subtitleGroup.alpha = 0;
        IsPlayingSubtitles = false;
        subtitleRoutine = null;
    }

    IEnumerator SubtitleStep(float duration, float from, float to)
    {
        float elapsed = 0;
        while (elapsed < duration)
        {
            // Cartões suspendem também o relógio da legenda.
            while (IsPlayingCard) yield return null;
            subtitleGroup.alpha = Mathf.Lerp(from, to, elapsed / duration);
            yield return null;
            if (!IsPlayingCard) elapsed += Time.unscaledDeltaTime;
        }
        subtitleGroup.alpha = to;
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
        return text;
    }

    void OnDestroy()
    {
        if (instance == this) instance = null;
    }
}
