using System;
using System.Linq;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;

namespace BrassSouls.UI.Editor
{
    /// <summary>Prefab integration checks, including rendering requirements that compilation cannot detect.</summary>
    public static class BrassHudValidation
    {
        [MenuItem("Tools/Brass Souls/UI/Validate refined HUD")]
        public static void Run() => Debug.Log(Validate());

        public static string Validate()
        {
            var root = PrefabUtility.LoadPrefabContents(BrassHudSkinBuilder.HudPath);
            try
            {
                foreach (var t in root.GetComponentsInChildren<Transform>(true))
                    Require(GameObjectUtility.GetMonoBehavioursWithMissingScriptCount(t.gameObject) == 0, "Missing script: " + t.name);
                Require(root.GetComponentsInChildren<BrassGraphic>(true).Length == 0, "Legacy menu metalwork is attached to the sprite HUD.");
                var graphics = root.GetComponentsInChildren<Image>(true).Where(i => i.sprite).ToArray();
                Require(graphics.Length >= 30, "HUD sprite hierarchy is incomplete.");
                foreach (var g in graphics)
                {
                    Require(g.GetComponent<CanvasRenderer>(), "No CanvasRenderer: " + g.name);
                    Require(!g.raycastTarget, "HUD ornament blocks gameplay input: " + g.name);
                }
                var hud = root.GetComponentInChildren<PlayerUIHudManager>(true);
                var serialized = new SerializedObject(hud);
                foreach (string field in new[] { "healthBar", "staminaBar", "manaBar", "rightWeaponQuickSlotIcon", "leftWeaponQuickSlotIcon", "rightWeaponSlot", "leftWeaponSlot", "itemSlot", "unarmedWeapon" })
                    Require(serialized.FindProperty(field).objectReferenceValue, "Unbound HUD field: " + field);
                var spells = serialized.FindProperty("spellSlots");
                Require(spells.arraySize > 0 && spells.GetArrayElementAtIndex(0).objectReferenceValue, "Spell slot is unbound.");
                foreach (var slot in root.GetComponentsInChildren<BrassQuickSlotView>(true))
                {
                    Require(slot.theme && slot.theme.artwork && slot.icon && slot.frame && slot.frameMirror && slot.selection && slot.contentArea, "Incomplete quick slot: " + slot.name);
                    var slotRect = (RectTransform)slot.transform;
                    Require(slotRect.rect.height > slotRect.rect.width, "Equipment slot is not a portrait rectangle: " + slot.name);
                    var left = (Image)slot.frame; var right = (Image)slot.frameMirror;
                    Require(left.sprite == right.sprite && right.rectTransform.localScale.x == -1, "Slot frame is not exactly mirrored: " + slot.name);
                    Require(left.rectTransform.rect.size == right.rectTransform.rect.size, "Unequal slot frame halves: " + slot.name);
                    slot.SetItem(slot.theme.artwork.sword, true);
                    Rect ink = slot.theme.artwork.GetVisiblePixels(slot.icon.sprite);
                    var iconRect = slot.icon.rectTransform;
                    Vector2 scale = iconRect.sizeDelta / slot.icon.sprite.rect.size;
                    Vector2 center = iconRect.anchoredPosition + Vector2.Scale(ink.center - slot.icon.sprite.rect.size * .5f, scale);
                    Require(center.sqrMagnitude < .001f, "Visible icon pixels are not centered: " + slot.name);
                    slot.SetSelected(true);
                    Require(slot.selection.alpha == 1, "Selected state is invisible: " + slot.name);
                    Color tint = slot.frame.color;
                    slot.SetSelected(false);
                    Require(slot.frame.color == tint && slot.frameMirror.color == tint, "Selection changes the metal brightness: " + slot.name);
                    foreach (string name in new[] { "Left", "Right" })
                    {
                        var overlay = slot.selection.transform.Find(name);
                        Require(!overlay || !overlay.gameObject.activeSelf, "Bright selection frame is still enabled: " + slot.name);
                    }
                    slot.SetItem(null, false);
                    Require(!slot.IsOccupied && !slot.icon.enabled && (!slot.emptySigil || !slot.emptySigil.gameObject.activeSelf), "Empty slot still displays artwork: " + slot.name);
                    Require(slot.frame.color == tint, "Empty state changes the metal brightness: " + slot.name);
                    slot.SetItem(slot.theme.artwork.sword, false);
                    Require(!slot.icon.enabled, "A stale icon is visible without an equipped item: " + slot.name);
                    // Missing artwork preserves item state without inventing an icon.
                    slot.SetItem(null, true);
                    Require(slot.IsOccupied && !slot.icon.enabled && (!slot.emptySigil || !slot.emptySigil.gameObject.activeSelf), "Missing artwork displays a placeholder: " + slot.name);
                }
                foreach (var layout in root.GetComponentsInChildren<BrassBarLayout>(true))
                {
                    var slider = layout.GetComponent<Slider>();
                    var bar = (RectTransform)layout.transform;
                    var left = bar.Find("BS Status Frame/Left").GetComponent<Image>();
                    var right = bar.Find("BS Status Frame/Right").GetComponent<Image>();
                    Require(left.sprite == right.sprite && right.rectTransform.localScale.x == -1, "Stat frame is not mirrored.");
                    Require(left.type == Image.Type.Sliced && right.type == Image.Type.Sliced, "Stat frame is not sliced.");
                    float baseline = layout.health ? layout.theme.healthReferenceMax : layout.mana ? layout.theme.manaReferenceMax : layout.theme.staminaReferenceMax;
                    slider.maxValue = baseline / 2; layout.Refresh(); float lowWidth = bar.rect.width;
                    slider.maxValue = baseline; layout.Refresh(); float width = bar.rect.width;
                    Require(width > lowWidth, "Bar does not grow below the reference stat.");
                    float capWidth = left.sprite.border.x / (left.pixelsPerUnit * left.pixelsPerUnitMultiplier);
                    slider.maxValue = baseline * 2; slider.value = baseline / 2; layout.Refresh();
                    Require(bar.rect.width > width, "Bar does not grow with maximum stat.");
                    Require(Mathf.Approximately(left.sprite.border.x / (left.pixelsPerUnit * left.pixelsPerUnitMultiplier), capWidth), "Bar growth deforms end ornament.");
                    Require(Mathf.Approximately(slider.value, baseline / 2), "Layout modified gameplay value.");
                    slider.maxValue = 100000; layout.Refresh();
                    Require(bar.rect.width <= layout.theme.maximumBarWidth, "Bar exceeds configured width limit.");
                    slider.value = 0; Require(slider.normalizedValue == 0, "Zero fill is not supported.");
                }
                var death = root.GetComponentInChildren<BrassDeathPresentation>(true);
                Require(death && death.root && death.title && death.echo && death.backdrop && death.lettering && death.theme, "Incomplete death presentation.");
                Require(death.title.text == "VOCÊ MORREU", "Existing death text was changed.");
                // A dynamic atlas can be empty after reload; check that the source font can supply the glyph.
                Require(death.title.font.HasCharacter('Ê', false, true), "Death font does not support the existing Portuguese text.");
                death.Sample(0);
                Require(death.lettering.alpha == 0 && death.backdrop.alpha == 0, "Death overlay flashes on its first frame.");
                death.Sample(death.theme.deathFadeIn + .1f);
                Require(Mathf.Approximately(death.lettering.alpha, 1) && Mathf.Approximately(death.root.alpha, 1), "Death hold is not fully visible.");
                float titleSpacing = death.title.characterSpacing, echoSpacing = death.echo.characterSpacing, echoScale = death.echo.rectTransform.localScale.x;
                death.Sample(death.theme.deathFadeIn + death.theme.deathHold);
                Require(Mathf.Approximately(death.title.characterSpacing, titleSpacing) && death.title.rectTransform.localScale == Vector3.one, "Front death lettering moves.");
                Require(death.echo.characterSpacing > echoSpacing && death.echo.rectTransform.localScale.x > echoScale, "Death echo does not open behind the lettering.");
                death.Sample(death.Duration);
                Require(Mathf.Approximately(death.root.alpha, 0), "Death overlay does not finish transparent.");
                var scaler = root.GetComponent<CanvasScaler>();
                Require(scaler && scaler.uiScaleMode == CanvasScaler.ScaleMode.ScaleWithScreenSize, "CanvasScaler is not responsive.");
                Require(root.GetComponentInChildren<BrassHudSafeArea>(true), "HUD safe-area support is missing.");
                Require(!root.GetComponentsInChildren<Graphic>(true).Any(g => g.raycastTarget), "Passive HUD is blocking raycasts.");
                return "PASS: HUD references, " + graphics.Length + " sprite Images, exact mirrored frames and icon centering, slot states, growing bars with fixed caps, death timeline and responsive canvas.";
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
        }

        static void Require(bool condition, string message) { if (!condition) throw new InvalidOperationException(message); }
    }
}
