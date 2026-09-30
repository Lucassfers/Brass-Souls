using UnityEngine;
using UnityEngine.UI;

namespace BrassSouls.UI
{
    /// <summary>Only resizes the bar container. Caps and seals keep their original dimensions.</summary>
    [ExecuteAlways, RequireComponent(typeof(Slider))]
    public sealed class BrassBarLayout : MonoBehaviour
    {
        public BrassHudTheme theme;
        public bool health;
        Slider source;
        RectTransform rect;

        void OnEnable() { source = GetComponent<Slider>(); rect = (RectTransform)transform; Refresh(); }
        void LateUpdate() => Refresh();

        public void Refresh()
        {
            if (!theme) return;
            if (!source) source = GetComponent<Slider>();
            if (!rect) rect = (RectTransform)transform;
            float baseline = health ? theme.healthReferenceMax : theme.staminaReferenceMax;
            float width = (health ? theme.healthWidth : theme.staminaWidth) +
                (source.maxValue - baseline) * (health ? theme.healthGrowthPerPoint : theme.staminaGrowthPerPoint);
            width = Mathf.Clamp(width, Mathf.Min(theme.minimumBarWidth, theme.maximumBarWidth), theme.maximumBarWidth);
            // Limit to the usable canvas width, including safe area and this bar's left offset.
            var canvas = GetComponentInParent<Canvas>();
            var safeArea = GetComponentInParent<BrassHudSafeArea>();
            var available = safeArea ? (RectTransform)safeArea.transform : canvas ? (RectTransform)canvas.transform : null;
            if (available && available.rect.width > 0)
                width = Mathf.Min(width, Mathf.Max(120, available.rect.width - theme.screenMargin.x * 2 - 52));
            if (!Mathf.Approximately(rect.rect.width, width))
                rect.SetSizeWithCurrentAnchors(RectTransform.Axis.Horizontal, width);
        }
    }
}
