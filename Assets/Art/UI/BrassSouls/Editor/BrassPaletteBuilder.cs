using System;
using UnityEditor;

namespace BrassSouls.UI.Editor
{
    /// <summary>
    /// Single entry point for the colour choice. The active palette is BrassHudTheme.palette; presets live in
    /// Assets/Art/UI/BrassSouls/Palettes. Explicit and repeatable; never runs on import or at runtime.
    /// </summary>
    public static class BrassPaletteBuilder
    {
        public static BrassUIPalette Active()
        {
            var theme = BrassHudSkinBuilder.GetTheme();
            if (!theme.palette) throw new InvalidOperationException("Assign a palette to BrassHudTheme.asset (Screens > Palette) first.");
            return theme.palette;
        }

        [MenuItem("Tools/Brass Souls/UI/Apply palette to all screens")]
        public static void ApplyAll()
        {
            // Title, main menu, no-slot dialog and load menu (the styler chains the load builder).
            BrassUIStyler.ApplyMenu();
            // Death overlay inside the HUD prefab; stat bars and slots keep their own resource colours.
            BrassHudSkinBuilder.ApplyDeath();
        }
    }
}
