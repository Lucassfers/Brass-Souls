using TMPro;
using UnityEngine;

namespace BrassSouls.UI
{
    [CreateAssetMenu(menuName = "Brass Souls/UI/HUD Theme")]
    public sealed class BrassHudTheme : ScriptableObject
    {
        [Header("Screens")]
        [Tooltip("Active palette for title, load and death screens. Change it, then run Apply palette to all screens.")]
        public BrassUIPalette palette;
        [Header("Sprite artwork")]
        public BrassHudSprites artwork;
        public Color slotFrameTint = new Color(.74f, .72f, .66f, 1);
        public Material categoryMaterial;
        [Header("Bar growth in canvas units")]
        [Min(1)] public float healthReferenceMax = 225;
        [Min(1)] public float staminaReferenceMax = 100;
        [Min(1)] public float manaReferenceMax = 100;
        [Min(0)] public float healthGrowthPerPoint = .65f;
        [Min(0)] public float staminaGrowthPerPoint = 1.2f;
        [Min(0)] public float manaGrowthPerPoint = 1;
        [Min(96)] public float minimumBarWidth = 160;
        [Min(160)] public float maximumBarWidth = 780;
        [Header("Metal and stone")]
        public Color brass = new Color(.65f, .49f, .28f);
        public Color wornBrass = new Color(.30f, .24f, .16f);
        public Color ivory = new Color(.87f, .80f, .65f);
        public Color coal = new Color(.025f, .032f, .032f, .94f);
        [Header("Resources")]
        public Color health = new Color(.76f, .22f, .24f);
        public Color stamina = new Color(.42f, .65f, .38f);
        public Color recentDamage = new Color(.68f, .37f, .26f, .9f);
        public Color spell = new Color(.48f, .63f, .70f);
        [Header("Compact status HUD")]
        public Color statFrameTint = new Color(.78f, .76f, .70f);
        public Color mana = new Color(.36f, .53f, .66f);
        [Min(14)] public float healthHeight = 18;
        [Min(12)] public float staminaHeight = 14;
        [Min(12)] public float manaHeight = 14;
        [Min(2)] public float statBarGap = 5;
        [Min(0)] public float statBarOffsetX = 30;
        [Range(16, 48)] public float statMedallionSize = 28;
        [Header("Typography")]
        public TMP_FontAsset displayFont;
        [Header("Layout at 1920 x 1080")]
        public Vector2 screenMargin = new Vector2(48, 48);
        public Vector2 equipmentOffset = new Vector2(48, 0);
        public Vector2 equipmentSlotSize = new Vector2(84, 112);
        [Min(160)] public float healthWidth = 460;
        [Min(120)] public float staminaWidth = 368;
        [Min(120)] public float manaWidth = 332;
        [Range(.7f, 1.3f)] public float equipmentScale = 1;
        [Header("Death presentation (seconds, unscaled time)")]
        [Min(0)] public float deathFadeIn = 1.6f;
        [Min(0)] public float deathHold = 3.4f;
        [Min(0)] public float deathFadeOut = 1.5f;
        [Tooltip("Peak opacity of the black band behind the lettering.")]
        [Range(0, 1)] public float deathDarkness = .56f;
        [Min(60)] public float deathBandHeight = 260;
        [Header("Death motion")]
        [Tooltip("The front lettering never moves; only its echo opens behind it.")]
        public float deathTitleSpacing = 7;
        public Vector2 deathEchoSpacing = new Vector2(7, 26);
        public Vector2 deathEchoScale = new Vector2(1, 1.12f);
        [Range(0, 1)] public float deathEchoOpacity = .3f;
        [Header("Boss defeated motion")]
        [Tooltip("Elden Ring style: the echo behind a long title barely opens. Timing and opacity come from death.")]
        public Vector2 victoryEchoSpacing = new Vector2(7, 10);
        public Vector2 victoryEchoScale = new Vector2(1, 1.04f);
    }
}
