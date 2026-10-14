using UnityEngine;
using UnityEngine.UI;

namespace BrassSouls.UI
{
    /// <summary>Only resizes the bar container. Sliced sprite borders keep their original dimensions.</summary>
    [ExecuteAlways, RequireComponent(typeof(Slider))]
    public sealed class BrassBarLayout : MonoBehaviour
    {
        public BrassHudTheme theme;
        public bool health;
        public bool mana;
        Slider source;
        RectTransform rect;

        void OnEnable() { source = GetComponent<Slider>(); rect = (RectTransform)transform; Refresh(); }
        void LateUpdate() => Refresh();

        public void Refresh()
        {
            if (!theme) return;
            if (!source) source = GetComponent<Slider>();
            if (!rect) rect = (RectTransform)transform;
            float baseline = health ? theme.healthReferenceMax : mana ? theme.manaReferenceMax : theme.staminaReferenceMax;
            float referenceWidth = health ? theme.healthWidth : mana ? theme.manaWidth : theme.staminaWidth;
            float growth = health ? theme.healthGrowthPerPoint : mana ? theme.manaGrowthPerPoint : theme.staminaGrowthPerPoint;
            float width = referenceWidth + (source.maxValue - baseline) * growth;
            width = Mathf.Clamp(width, Mathf.Min(theme.minimumBarWidth, theme.maximumBarWidth), theme.maximumBarWidth);
            // Limit to the usable canvas width, including safe area and this bar's left offset.
            var canvas = GetComponentInParent<Canvas>();
            var safeArea = GetComponentInParent<BrassHudSafeArea>();
            var available = safeArea ? (RectTransform)safeArea.transform : canvas ? (RectTransform)canvas.transform : null;
            if (available && available.rect.width > 0)
                width = Mathf.Min(width, Mathf.Max(120, available.rect.width - theme.screenMargin.x * 2 - Mathf.Max(0, rect.anchoredPosition.x)));
            if (!Mathf.Approximately(rect.rect.width, width))
                rect.SetSizeWithCurrentAnchors(RectTransform.Axis.Horizontal, width);
        }
    }
}
