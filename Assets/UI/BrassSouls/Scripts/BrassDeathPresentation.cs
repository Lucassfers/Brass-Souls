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
        public RectTransform composition;
        public RectTransform mist;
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
            float drift = Duration > 0 ? Mathf.Clamp01(seconds / Duration) : 1;
            if (composition) composition.localScale = Vector3.one * Mathf.Lerp(theme.deathScale.x, theme.deathScale.y, Smooth(drift));
            if (title) title.characterSpacing = Mathf.Lerp(theme.deathTextSpacing.x, theme.deathTextSpacing.y, Smooth(drift));
            if (echo)
            {
                echo.text = title ? title.text : echo.text;
                echo.characterSpacing = Mathf.Lerp(10, 23, Smooth(drift));
                echo.alpha = (1 - Smooth(textEnter)) * .22f;
            }
            if (mist)
            {
                mist.anchoredPosition = new Vector2(Mathf.Lerp(-24, 24, drift), 0);
                mist.localScale = new Vector3(Mathf.Lerp(.92f, 1.08f, drift), 1, 1);
            }
        }

        static float Smooth(float t) => t * t * (3 - 2 * t);
    }
}
