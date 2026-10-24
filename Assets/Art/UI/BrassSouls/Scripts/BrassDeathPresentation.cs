using System.Collections;
using TMPro;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace BrassSouls.UI
{
    /// <summary>Owns only the death overlay. Does not pause time, move the camera or write network state.</summary>
    public sealed class BrassDeathPresentation : MonoBehaviour
    {
        public BrassHudTheme theme;
        public CanvasGroup root;
        public CanvasGroup backdrop;
        public CanvasGroup lettering;
        public TMP_Text title;
        public TMP_Text echo;
        [Tooltip("Uses the boss defeated echo motion instead of the death one.")]
        public bool victory;
        Coroutine sequence;
        public bool IsVisible => root && root.gameObject.activeSelf && root.alpha > 0;
        public float Duration => theme ? theme.deathFadeIn + theme.deathHold + theme.deathFadeOut : 0;

        void Awake() => Hide();
        void OnEnable() => SceneManager.activeSceneChanged += SceneChanged;
        void OnDisable() { SceneManager.activeSceneChanged -= SceneChanged; Hide(); }
        void SceneChanged(Scene previous, Scene next) => Hide();

        public void Show()
        {
            if (!root || !theme) return;
            if (sequence != null) StopCoroutine(sequence);
            root.gameObject.SetActive(true);
            root.blocksRaycasts = false;
            root.interactable = false;
            // Auto-size shrinks a long title; the echo must open from the size the title actually renders at.
            if (title && echo) { title.ForceMeshUpdate(); echo.fontSize = title.fontSize; }
            Sample(0);
            sequence = StartCoroutine(Play());
        }

        public void Hide()
        {
            if (sequence != null) StopCoroutine(sequence);
            sequence = null;
            if (root) { root.alpha = 0; root.gameObject.SetActive(false); }
        }

        IEnumerator Play()
        {
            float elapsed = 0;
            while (elapsed < Duration)
            {
                Sample(elapsed);
                yield return null;
                elapsed += Time.unscaledDeltaTime;
            }
            sequence = null;
            Hide();
        }

        /// <summary>Deterministic sampling also lets the editor preview the exact runtime animation.</summary>
        public void Sample(float seconds)
        {
            if (!root || !theme) return;
            float enter = theme.deathFadeIn <= 0 ? 1 : Mathf.Clamp01(seconds / theme.deathFadeIn);
            float exitStart = theme.deathFadeIn + theme.deathHold;
            float leave = seconds < exitStart ? 0 : theme.deathFadeOut <= 0 ? 1 : Mathf.Clamp01((seconds - exitStart) / theme.deathFadeOut);
            root.alpha = 1 - Smooth(leave);
            if (backdrop) backdrop.alpha = Smooth(enter);
            float textEnter = Mathf.Clamp01((enter - .17f) / .83f);
            if (lettering) lettering.alpha = Smooth(textEnter);
            // Front lettering stays still; the faint echo behind it keeps opening for the whole sequence.
            if (title) title.characterSpacing = theme.deathTitleSpacing;
            if (echo)
            {
                float drift = Duration > 0 ? Mathf.Clamp01(seconds / Duration) : 1;
                float open = 1 - (1 - drift) * (1 - drift);
                echo.text = title ? title.text : echo.text;
                Vector2 spacing = victory ? theme.victoryEchoSpacing : theme.deathEchoSpacing;
                Vector2 scale = victory ? theme.victoryEchoScale : theme.deathEchoScale;
                echo.characterSpacing = Mathf.Lerp(spacing.x, spacing.y, open);
                echo.rectTransform.localScale = Vector3.one * Mathf.Lerp(scale.x, scale.y, open);
                echo.alpha = theme.deathEchoOpacity * Mathf.Lerp(1, .35f, open);
            }
        }

        static float Smooth(float t) => t * t * (3 - 2 * t);
    }
}
