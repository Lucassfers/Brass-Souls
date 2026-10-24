using System;
using System.Collections.Generic;
using UnityEngine;

namespace BrassSouls.UI
{
    /// <summary>Art and import-time optical bounds. No textures are read or generated in gameplay.</summary>
    [CreateAssetMenu(menuName = "Brass Souls/UI/HUD Sprites")]
    public sealed class BrassHudSprites : ScriptableObject
    {
        public Sprite slotFrameHalf, slotWell, barCap, barRail, barFill;
        public Sprite barFrameHalf;
        [Header("Compact status artwork")]
        public Sprite statFrameHalf, statMedallionHalf, statFill;
        // Fraction of artwork height: end-fitting width and rail clearance, measured on import.
        public Vector2 statFillInsets;
        public Sprite healthSeal, staminaSeal, sword, spell, item;
        public Sprite deathCrest, deathMist, vignette, rule, deathBand;

        [Serializable]
        public struct IconBounds
        {
            public Sprite sprite;
            public Rect visiblePixels;
        }
        public List<IconBounds> iconBounds = new List<IconBounds>();

        public Rect GetVisiblePixels(Sprite sprite)
        {
            foreach (var entry in iconBounds)
                if (entry.sprite == sprite) return entry.visiblePixels;
            return new Rect(Vector2.zero, sprite.rect.size);
        }

        /// <summary>Fit the visible artwork, not its transparent canvas, into a centered box.</summary>
        public void FitIcon(UnityEngine.UI.Image image, Vector2 box)
        {
            if (!image || !image.sprite) return;
            var bounds = GetVisiblePixels(image.sprite);
            float scale = Mathf.Min(box.x / Mathf.Max(1, bounds.width), box.y / Mathf.Max(1, bounds.height));
            var rect = image.rectTransform;
            rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(.5f, .5f);
            rect.sizeDelta = image.sprite.rect.size * scale;
            rect.anchoredPosition = (image.sprite.rect.size * .5f - bounds.center) * scale;
            rect.localRotation = Quaternion.identity;
            rect.localScale = Vector3.one;
        }
    }
}
