using TMPro;
using UnityEngine;

namespace BrassSouls.UI
{
    [CreateAssetMenu(menuName = "Brass Souls/UI/HUD Theme")]
    public sealed class BrassHudTheme : ScriptableObject
    {
        [Header("Sprite artwork")]
        public BrassHudSprites artwork;
        public Color slotFrameTint = new Color(.74f, .72f, .66f, 1);
        public Material categoryMaterial;
        [Header("Bar growth in canvas units")]
        [Min(1)] public float healthReferenceMax = 225;
        [Min(1)] public float staminaReferenceMax = 100;
        [Min(0)] public float healthGrowthPerPoint = .65f;
        [Min(0)] public float staminaGrowthPerPoint = 1.2f;
        [Min(96)] public float minimumBarWidth = 160;
        [Min(160)] public float maximumBarWidth = 780;
        [Header("Metal and stone")]
        public Color brass = new Color(.65f, .49f, .28f);
        public Color wornBrass = new Color(.30f, .24f, .16f);
        public Color ivory = new Color(.87f, .80f, .65f);
        public Color coal = new Color(.025f, .032f, .032f, .94f);
        [Header("Resources")]
        public Color health = new Color(.66f, .16f, .22f);
        public Color stamina = new Color(.28f, .56f, .39f);
        public Color recentDamage = new Color(.79f, .51f, .25f, .8f);
        public Color spell = new Color(.48f, .63f, .70f);
        [Header("Typography")]
        public TMP_FontAsset displayFont;
        [Header("Layout at 1920 x 1080")]
        public Vector2 screenMargin = new Vector2(48, 48);
        public Vector2 equipmentOffset = new Vector2(48, 0);
        public Vector2 equipmentSlotSize = new Vector2(84, 112);
        [Min(160)] public float healthWidth = 416;
        [Min(120)] public float staminaWidth = 332;
        [Range(.7f, 1.3f)] public float equipmentScale = 1;
        [Header("Death presentation (seconds, unscaled time)")]
        [Min(0)] public float deathFadeIn = 1.6f;
        [Min(0)] public float deathHold = 3.4f;
        [Min(0)] public float deathFadeOut = 1.5f;
        [Range(0, 1)] public float deathDarkness = .56f;
        public Color deathLettering = new Color(.78f, .42f, .31f);
        [Header("Death motion")]
        public Vector2 deathTextSpacing = new Vector2(7, 12);
        public Vector2 deathScale = new Vector2(.975f, 1.018f);
        [Range(0, 1)] public float deathMistOpacity = .28f;
    }
}
