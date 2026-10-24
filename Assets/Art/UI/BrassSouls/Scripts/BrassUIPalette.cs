using UnityEngine;

namespace BrassSouls.UI
{
    /// <summary>
    /// Shared colour tokens for the title, load and death screens. The active palette is the one assigned to
    /// BrassHudTheme.asset; builders bake it into scenes/prefabs and stateful components read it at runtime.
    /// Defaults are the "Bronze e Éter" preset. See design.md at the project root.
    /// Dark tokens sit exactly on the steps an 8-bit linear target can show (00, 0D, 16, 1C...) with equal
    /// channels; anything in between snaps per channel and turns a slight tint into a visible cast.
    /// </summary>
    [CreateAssetMenu(menuName = "Brass Souls/UI/Palette")]
    public sealed class BrassUIPalette : ScriptableObject
    {
        [Header("Surfaces")]
        [Tooltip("Full-screen background behind every menu.")]
        public Color ink = new Color32(0x00, 0x00, 0x00, 0xFF);
        [Tooltip("Panels, dialogs and idle list rows.")]
        public Color surface = new Color32(0x0D, 0x0D, 0x0D, 0xFF);
        [Tooltip("Selected list rows.")]
        public Color raised = new Color32(0x16, 0x16, 0x16, 0xFF);
        [Tooltip("Veil behind dialogs. Keeps its own alpha.")]
        public Color scrim = new Color32(0x00, 0x00, 0x00, 0xF0);

        [Header("Metal")]
        [Tooltip("Frames, ornaments, rules and highlighted captions.")]
        public Color metal = new Color32(0xA9, 0x84, 0x4E, 0xFF);
        [Tooltip("Secondary rules and scroll rails.")]
        public Color wornMetal = new Color32(0x55, 0x46, 0x31, 0xFF);

        [Header("Text")]
        [Tooltip("Headings, values and primary copy.")]
        public Color text = new Color32(0xD6, 0xCF, 0xB8, 0xFF);
        [Tooltip("Buttons and list names at rest.")]
        public Color textIdle = new Color32(0xA0, 0x9C, 0x8B, 0xFF);
        [Tooltip("Labels, hints and secondary details.")]
        public Color textMuted = new Color32(0x86, 0x85, 0x77, 0xFF);
        public Color textDisabled = new Color32(0x5C, 0x5B, 0x52, 0xFF);
        [Tooltip("Hovered or selected text.")]
        public Color highlight = new Color32(0xE2, 0xC4, 0x89, 0xFF);

        [Header("Accent")]
        [Tooltip("Focus only: selection rules, slot marker core and slot beam. Same blue as the sword's ether smoke.")]
        public Color accent = new Color32(0x4D, 0x94, 0xFF, 0xFF);
        [Tooltip("Death epitaph lettering.")]
        public Color death = new Color32(0xB9, 0x57, 0x3F, 0xFF);
        [Tooltip("Boss defeated epitaph lettering.")]
        public Color victory = new Color32(0xE2, 0xC4, 0x89, 0xFF);
        [Tooltip("Mist sprites on the load and death screens.")]
        public Color mist = new Color32(0x6A, 0x7A, 0x8C, 0xFF);
        [Tooltip("Halo behind the title logo. It spans the whole screen: keep it one dark step at most.")]
        public Color furnace = new Color32(0x0D, 0x0D, 0x0D, 0xFF);

        public static Color WithAlpha(Color color, float alpha) { color.a = alpha; return color; }
    }
}
