using System;
using System.Linq;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.TextCore.LowLevel;
using UnityEngine.UI;

namespace BrassSouls.UI.Editor
{
    /// <summary>Explicit, repeatable prefab migration. It never runs on import or during gameplay.</summary>
    public static class BrassHudSkinBuilder
    {
        public const string HudPath = "Assets/Prefabs/World Managers/Player UI Manager.prefab";
        public const string ThemePath = "Assets/Art/UI/BrassSouls/HUD/BrassHudTheme.asset";
        const string SlotPath = "Assets/Prefabs/UI/Quick Slot UI.prefab";
        static readonly Vector2 Center = new Vector2(.5f, .5f);
        const float HandSlotGap = 16;

        [MenuItem("Tools/Brass Souls/UI/Apply refined stat bars")]
        public static void ApplyRefinedStatBars()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Exit Play Mode before styling the HUD.");
            var theme = AssetDatabase.LoadAssetAtPath<BrassHudTheme>(ThemePath);
            if (!theme || !theme.artwork) throw new InvalidOperationException("The existing HUD theme and artwork must be assigned.");
            BrassHudSpriteAssets.ImportStatusArtwork(theme.artwork);
            var root = PrefabUtility.LoadPrefabContents(HudPath);
            try { StyleStatBars(root, theme); PrefabUtility.SaveAsPrefabAsset(root, HudPath); }
            finally { PrefabUtility.UnloadPrefabContents(root); }
            // Only reconcile status-position overrides on open scene instances; never restyle slots or death here.
            foreach (var hud in UnityEngine.Object.FindObjectsByType<PlayerUIHudManager>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (EditorUtility.IsPersistent(hud) || EditorSceneManager.IsPreviewScene(hud.gameObject.scene)) continue;
                var bars = Find(hud.transform, "Status Bars");
                Undo.RecordObject(bars, "Align status HUD");
                bars.anchoredPosition = new Vector2(theme.screenMargin.x, -theme.screenMargin.y);
                PrefabUtility.RecordPrefabInstancePropertyModifications(bars);
                foreach (var sizing in bars.GetComponentsInChildren<BrassBarLayout>(true))
                {
                    var rect = (RectTransform)sizing.transform;
                    float y = sizing.health ? -4 : -4 - theme.healthHeight - theme.statBarGap;
                    if (sizing.mana) y -= theme.staminaHeight + theme.statBarGap;
                    Undo.RecordObject(rect, "Align status bar");
                    rect.anchoredPosition = new Vector2(theme.statBarOffsetX, y);
                    sizing.Refresh();
                    PrefabUtility.RecordPrefabInstancePropertyModifications(rect);
                }
                EditorSceneManager.MarkSceneDirty(hud.gameObject.scene);
            }
        }

        public static void StyleStatBars(GameObject root, BrassHudTheme theme)
        {
            var bars = Find(root.transform, "Status Bars");
            var layout = bars.GetComponent<LayoutGroup>();
            if (layout) layout.enabled = false;
            Place(bars, new Vector2(0, 1), new Vector2(theme.screenMargin.x, -theme.screenMargin.y),
                new Vector2(theme.maximumBarWidth + theme.statBarOffsetX, 92), new Vector2(0, 1));
            StyleBar(Find(bars, "Health Bar"), theme, true);
            StyleBar(Find(bars, "Stamina Bar"), theme, false);

            var mana = bars.Find("Mana Bar") as RectTransform;
            bool created = !mana;
            if (created)
            {
                mana = Child(bars, "Mana Bar");
                var slider = Add<Slider>(mana.gameObject);
                Add<UI_StatBar>(mana.gameObject);
                Picture(mana, "Background", Color.white);
                var area = Child(mana, "Fill Area");
                slider.fillRect = Picture(area, "Fill", Color.white).rectTransform;
                slider.minValue = 0; slider.maxValue = theme.manaReferenceMax; slider.value = 0;
            }
            StyleBar(mana, theme, false, true);
            if (created) mana.gameObject.SetActive(false); // Future resource remains absent until explicitly bound/enabled.

            var manager = root.GetComponentInChildren<PlayerUIHudManager>(true);
            var serialized = new SerializedObject(manager);
            serialized.FindProperty("manaBar").objectReferenceValue = mana.GetComponent<Slider>();
            serialized.ApplyModifiedPropertiesWithoutUndo();

            // Small identity mark aligned with health. Mirror one sprite half for exact symmetry.
            var emblem = Child(bars, "BS Status Medallion");
            float size = theme.statMedallionSize;
            float width = size * theme.artwork.statMedallionHalf.rect.width * 2 / theme.artwork.statMedallionHalf.rect.height;
            Place(emblem, new Vector2(0, 1), new Vector2(0, -4 + (size - theme.healthHeight) * .5f),
                new Vector2(width, size), new Vector2(0, 1));
            MirroredFrame(emblem, theme.artwork.statMedallionHalf, theme.statFrameTint);
            emblem.SetAsLastSibling();
        }

        [MenuItem("Tools/Brass Souls/UI/Apply death screen")]
        public static void ApplyDeath()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Exit Play Mode before styling the HUD.");
            var theme = GetTheme();
            var root = PrefabUtility.LoadPrefabContents(HudPath);
            try { StyleDeath(root.transform, theme); PrefabUtility.SaveAsPrefabAsset(root, HudPath); }
            finally { PrefabUtility.UnloadPrefabContents(root); }
        }

        [MenuItem("Tools/Brass Souls/UI/Apply refined HUD")]
        public static void Apply()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Exit Play Mode before styling the HUD.");
            BrassHudTheme theme = GetTheme();
            theme.artwork = BrassHudSpriteAssets.Build();
            EditorUtility.SetDirty(theme);
            var slot = PrefabUtility.LoadPrefabContents(SlotPath);
            try
            {
                ((RectTransform)slot.transform).sizeDelta = theme.equipmentSlotSize;
                StyleSlot((RectTransform)slot.transform, theme, string.Empty, false);
                PrefabUtility.SaveAsPrefabAsset(slot, SlotPath);
            }
            finally { PrefabUtility.UnloadPrefabContents(slot); }
            var root = PrefabUtility.LoadPrefabContents(HudPath);
            try { Style(root, theme); PrefabUtility.SaveAsPrefabAsset(root, HudPath); }
            finally { PrefabUtility.UnloadPrefabContents(root); }
            // Existing scene instances contain layout overrides; migrate their UI without reverting unrelated overrides.
            foreach (var ui in UnityEngine.Object.FindObjectsByType<PlayerUIManager>(FindObjectsInactive.Include, FindObjectsSortMode.None))
            {
                if (EditorUtility.IsPersistent(ui)) continue;
                Undo.RegisterFullObjectHierarchyUndo(ui.gameObject, "Refine Brass Souls HUD");
                Style(ui.gameObject, theme);
                foreach (var component in ui.GetComponentsInChildren<Component>(true))
                    if (component && PrefabUtility.IsPartOfPrefabInstance(component)) PrefabUtility.RecordPrefabInstancePropertyModifications(component);
                EditorSceneManager.MarkSceneDirty(ui.gameObject.scene);
            }
            AssetDatabase.SaveAssets();
        }

        public static BrassHudTheme GetTheme()
        {
            if (!AssetDatabase.IsValidFolder("Assets/Art/UI/BrassSouls/HUD")) AssetDatabase.CreateFolder("Assets/Art/UI/BrassSouls", "HUD");
            var theme = AssetDatabase.LoadAssetAtPath<BrassHudTheme>(ThemePath);
            if (!theme)
            {
                theme = ScriptableObject.CreateInstance<BrassHudTheme>();
                AssetDatabase.CreateAsset(theme, ThemePath);
            }
            if (!theme.displayFont)
            {
                const string fontPath = "Assets/Art/UI/BrassSouls/Fonts/Cinzel HUD SDF.asset";
                theme.displayFont = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(fontPath);
                if (!theme.displayFont)
                {
                    var font = AssetDatabase.LoadAssetAtPath<Font>("Assets/Art/UI/BrassSouls/Fonts/Cinzel-Regular.ttf");
                    if (!font) throw new InvalidOperationException("Cinzel-Regular.ttf must be imported before applying the HUD.");
                    var sdf = TMP_FontAsset.CreateFontAsset(font, 64, 6, GlyphRenderMode.SDFAA, 1024, 1024, AtlasPopulationMode.Dynamic, true);
                    sdf.name = "Cinzel HUD SDF";
                    AssetDatabase.CreateAsset(sdf, fontPath);
                    sdf.TryAddCharacters(string.Concat(Enumerable.Range(32, 224).Select(c => (char)c)));
                    AssetDatabase.AddObjectToAsset(sdf.material, sdf);
                    foreach (var texture in sdf.atlasTextures)
                    {
                        texture.name = "Cinzel HUD Atlas";
                        AssetDatabase.AddObjectToAsset(texture, sdf);
                    }
                    EditorUtility.SetDirty(sdf);
                    theme.displayFont = sdf;
                }
                EditorUtility.SetDirty(theme);
            }
            // A dynamic TMP atlas may have been cleared on reload; populate the preserved death text explicitly.
            if (!theme.displayFont.HasCharacter('Ê'))
            {
                if (!theme.displayFont.TryAddCharacters("VOCÊ MORREU"))
                    throw new InvalidOperationException("HUD display font cannot render the existing death text.");
                EditorUtility.SetDirty(theme.displayFont);
            }
            if (!theme.categoryMaterial)
            {
                const string labelPath = "Assets/Art/UI/BrassSouls/Fonts/Cinzel HUD Labels.mat";
                theme.categoryMaterial = AssetDatabase.LoadAssetAtPath<Material>(labelPath);
                if (!theme.categoryMaterial)
                {
                    var material = new Material(theme.displayFont.material) { name = "Cinzel HUD Labels" };
                    material.SetColor("_OutlineColor", new Color(.01f, .014f, .018f, .95f));
                    material.SetFloat("_OutlineWidth", .28f);
                    material.SetFloat("_FaceDilate", .10f);
                    material.EnableKeyword("OUTLINE_ON");
                    AssetDatabase.CreateAsset(material, labelPath);
                    theme.categoryMaterial = material;
                }
                EditorUtility.SetDirty(theme);
            }
            return theme;
        }

        public static void Style(GameObject root, BrassHudTheme theme)
        {
            var scaler = root.GetComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920, 1080);
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = .5f;
            RectTransform hud = Find(root.transform, "HUD Manager");
            Stretch(hud);
            Add<BrassHudSafeArea>(hud.gameObject);
            RectTransform bars = Find(hud, "Status Bars");
            var layout = bars.GetComponent<LayoutGroup>();
            if (layout) layout.enabled = false;
            Place(bars, new Vector2(0, 1), new Vector2(theme.screenMargin.x, -theme.screenMargin.y), new Vector2(850, 108), new Vector2(0, 1));
            StyleStatBars(root, theme);

            RectTransform slots = Find(hud, "Quick Slots");
            Vector2 slotSize = theme.equipmentSlotSize;
            float centerX = slotSize.x * 1.5f + 18;
            float bottomY = slotSize.y * .5f + 12;
            float rowStep = slotSize.y + 4;
            Place(slots, Vector2.zero, theme.screenMargin + theme.equipmentOffset,
                new Vector2(centerX * 2, bottomY + rowStep * 2 + slotSize.y * .5f), Vector2.zero);
            slots.localScale = Vector3.one * theme.equipmentScale;
            foreach (var group in slots.GetComponentsInChildren<LayoutGroup>(true)) group.enabled = false;
            Stretch(Find(slots, "Item Slot")); Stretch(Find(slots, "Weapon Slots"));
            var spell = Find(slots, "Speel Item Quick Slot UI");
            var item = Find(slots, "Item Quick Slot UI");
            var left = Find(slots, "Left Weapon Quick Slot UI");
            var right = Find(slots, "Right Quick Slot UI");
            Place(left, Vector2.zero, new Vector2(slotSize.x * .5f, bottomY + rowStep), slotSize, Center);
            // Só as duas mãos aparecem: lado a lado, com um vão pequeno.
            Place(right, Vector2.zero, new Vector2(slotSize.x * 1.5f + HandSlotGap, bottomY + rowStep), slotSize, Center);
            Place(spell, Vector2.zero, new Vector2(centerX, bottomY + rowStep * 2), slotSize, Center);
            Place(item, Vector2.zero, new Vector2(centerX, bottomY), slotSize, Center);
            var leftView = StyleSlot(left, theme, "ESQUERDA", false);
            var rightView = StyleSlot(right, theme, "DIREITA", true);
            var spellView = StyleSlot(spell, theme, "MAGIA", false);
            var itemView = StyleSlot(item, theme, "ITEM", false);
            // A demo não tem magia nem item; os slots continuam ligados ao manager, só escondidos.
            spell.gameObject.SetActive(false); item.gameObject.SetActive(false);
            foreach (var hand in new[] { left, right })
                foreach (string name in new[] { "BS Category", "BS Cycle", "BS Selected/Selection Marker" }) hand.Find(name).gameObject.SetActive(false);

            var manager = hud.GetComponent<PlayerUIHudManager>();
            var serialized = new SerializedObject(manager);
            serialized.FindProperty("rightWeaponQuickSlotIcon").objectReferenceValue = rightView.icon;
            serialized.FindProperty("leftWeaponQuickSlotIcon").objectReferenceValue = leftView.icon;
            serialized.FindProperty("rightWeaponSlot").objectReferenceValue = rightView;
            serialized.FindProperty("leftWeaponSlot").objectReferenceValue = leftView;
            serialized.FindProperty("itemSlot").objectReferenceValue = itemView;
            serialized.FindProperty("unarmedWeapon").objectReferenceValue = AssetDatabase.LoadAssetAtPath<WeaponItem>("Assets/Data/Items/Weapons/Melee Weapons/Unarmed.asset");
            var spellArray = serialized.FindProperty("spellSlots");
            spellArray.arraySize = 1;
            spellArray.GetArrayElementAtIndex(0).objectReferenceValue = spellView;
            serialized.ApplyModifiedPropertiesWithoutUndo();

            var death = StyleDeath(root.transform, theme);
            var binding = Add<BrassHudPlayerBinding>(hud.gameObject);
            binding.hud = manager;
            binding.death = death;
            foreach (var graphic in root.GetComponentsInChildren<Graphic>(true)) graphic.raycastTarget = false;
        }

        // Sprite migration replaces only presentation components. Gameplay Slider/Image references remain valid.
        static void StyleBar(RectTransform bar, BrassHudTheme theme, bool health, bool mana = false)
        {
            var art = theme.artwork;
            float height = health ? theme.healthHeight : mana ? theme.manaHeight : theme.staminaHeight;
            float y = health ? -4 : -4 - theme.healthHeight - theme.statBarGap;
            if (mana) y -= theme.staminaHeight + theme.statBarGap;
            float width = health ? theme.healthWidth : mana ? theme.manaWidth : theme.staminaWidth;
            Place(bar, new Vector2(0, 1), new Vector2(theme.statBarOffsetX, y), new Vector2(width, height), new Vector2(0, 1));
            var stat = new SerializedObject(bar.GetComponent<UI_StatBar>());
            // Dedicated layout observes maxValue; legacy resizing toggled the whole HUD and reset animations.
            stat.FindProperty("scaleBarLengthWithStats").boolValue = false;
            stat.ApplyModifiedPropertiesWithoutUndo();
            foreach (string name in new[] { "FrameBar", "Handle Slide Area" })
            { var old = bar.Find(name); if (old) old.gameObject.SetActive(false); }
            var slider = bar.GetComponent<Slider>();
            slider.interactable = false;
            slider.navigation = new Navigation { mode = Navigation.Mode.None };
            slider.transition = Selectable.Transition.None;
            // Flat, thin sliced artwork replaces the former spearhead terminals.
            var frame = bar.Find("BS Status Frame") as RectTransform;
            if (!frame) frame = bar.Find("BS Simple Frame") as RectTransform;
            if (!frame) frame = bar.Find("BS Relic Frame") as RectTransform;
            if (!frame) frame = Child(bar, "BS Status Frame");
            frame.name = "BS Status Frame"; Stretch(frame);
            foreach (string name in new[] { "Left Cap", "Right Cap", "Rails" })
            { var old = frame.Find(name); if (old) UnityEngine.Object.DestroyImmediate(old.gameObject); }
            foreach (var half in MirroredFrame(frame, art.statFrameHalf, theme.statFrameTint))
            {
                half.type = Image.Type.Sliced;
                half.fillCenter = false;
                // Match the original artwork's proportions vertically, even after texture downscaling.
                half.pixelsPerUnitMultiplier = art.statFrameHalf.rect.height / (height * half.pixelsPerUnit);
            }
            var background = bar.Find("Background").GetComponent<Image>();
            float insetX = height * art.statFillInsets.x;
            float insetY = height * art.statFillInsets.y;
            Stretch(background.rectTransform, insetX, insetY);
            background.sprite = art.statFill; background.type = Image.Type.Simple;
            background.color = new Color(.055f, .052f, .049f, 1);
            var area = (RectTransform)bar.Find("Fill Area"); Stretch(area, insetX, insetY);
            var fill = slider.fillRect.GetComponent<Image>();
            fill.sprite = art.statFill; fill.type = Image.Type.Simple; fill.preserveAspect = false;
            fill.color = health ? theme.health : mana ? theme.mana : theme.stamina;
            fill.rectTransform.anchorMin = Vector2.zero;
            fill.rectTransform.anchorMax = new Vector2(slider.normalizedValue, 1);
            fill.rectTransform.offsetMin = fill.rectTransform.offsetMax = Vector2.zero;
            var present = Add<BrassStatPresentation>(bar.gameObject);
            present.health = health;
            var sigil = bar.Find("BS Living Sigil");
            if (sigil) UnityEngine.Object.DestroyImmediate(sigil.gameObject);
            if (health)
            {
                var trail = SpritePicture(area, "BS Recent Damage", art.statFill, theme.recentDamage);
                Stretch(trail.rectTransform); trail.transform.SetAsFirstSibling(); present.damageTrail = trail.rectTransform;
            }
            else present.damageTrail = null;
            frame.SetAsLastSibling();
            var sizing = Add<BrassBarLayout>(bar.gameObject); sizing.theme = theme; sizing.health = health; sizing.mana = mana; sizing.Refresh();
            slider.SetValueWithoutNotify(slider.value);
        }

        static BrassQuickSlotView StyleSlot(RectTransform slot, BrassHudTheme theme, string caption, bool selected)
        {
            var art = theme.artwork;
            var old = slot.GetComponent<Image>(); if (old) { old.color = Color.clear; old.raycastTarget = false; }
            var well = SpritePicture(slot, "BS Obsidian Well", art.slotWell, Color.white);
            Stretch(well.rectTransform, 4, 5); well.transform.SetAsFirstSibling();
            var frame = Child(slot, "BS Engraved Frame"); Stretch(frame);
            var halves = MirroredFrame(frame, art.slotFrameHalf, Color.white);
            var content = Child(slot, "BS Content"); Stretch(content, 12, 12);
            var oldSigil = slot.Find("BS Empty Sigil"); if (oldSigil) oldSigil.SetParent(content, false);
            // Retain the old objects for prefab context, but never use them as empty-item placeholders.
            var sigilTransform = content.Find("BS Empty Sigil");
            var sigil = sigilTransform ? sigilTransform.GetComponent<Graphic>() : null;
            if (sigil) sigil.gameObject.SetActive(false);
            var icon = Find(slot, "Item Icon").GetComponent<Image>();
            icon.transform.SetParent(content, false);
            icon.gameObject.SetActive(true); icon.preserveAspect = true; icon.raycastTarget = false; icon.color = Color.white;
            icon.enabled = icon.sprite != null;
            // An outline offset made narrow weapon silhouettes appear tilted. The sprite now stands on its own.
            var outline = icon.GetComponent<Outline>(); if (outline) outline.enabled = false;
            var active = Child(slot, "BS Selected"); Stretch(active);
            // Selection previously doubled the entire metal frame. Keep only a quiet navigation marker.
            foreach (string name in new[] { "Left", "Right" })
            { var overlay = active.Find(name); if (overlay) overlay.gameObject.SetActive(false); }
            var marker = SpritePicture(active, "Selection Marker", art.rule, new Color(.65f, .59f, .46f, .65f));
            Place(marker.rectTransform, new Vector2(.5f, 0), new Vector2(0, -24), new Vector2(26, 2), Center);
            var selection = Add<CanvasGroup>(active.gameObject); selection.alpha = selected ? 1 : 0; selection.blocksRaycasts = false;
            var label = Label(slot, "BS Category", caption, theme, 16, 1.3f, theme.ivory);
            label.fontStyle = FontStyles.Bold;
            Place(label.rectTransform, new Vector2(.5f, 0), new Vector2(0, -12), new Vector2(108, 18), Center);
            var cycle = Label(slot, "BS Cycle", string.Empty, theme, 12, 1.5f, theme.ivory);
            Place(cycle.rectTransform, new Vector2(.5f, 1), new Vector2(0, 9), new Vector2(72, 16), Center);
            var view = Add<BrassQuickSlotView>(slot.gameObject);
            view.theme = theme; view.icon = icon; view.frame = halves[0]; view.frameMirror = halves[1]; view.emptySigil = sigil;
            view.contentArea = content; view.selection = selection; view.cycleLabel = cycle;
            view.SetItem(icon.sprite, icon.sprite != null); view.SetSelected(selected);
            foreach (var graphic in slot.GetComponentsInChildren<Graphic>(true)) graphic.raycastTarget = false;
            return view;
        }

        static BrassDeathPresentation StyleDeath(Transform root, BrassHudTheme theme)
        {
            var view = StyleEpitaph(root, theme, "You Died", BrassPaletteBuilder.Active().death, "deathPresentation");
            StyleBossDefeated(root, theme);
            return view;
        }

        // Same band, lettering and timeline as the death screen; only the token and the text differ.
        static void StyleBossDefeated(Transform root, BrassHudTheme theme)
        {
            if (!root.GetComponentsInChildren<RectTransform>(true).Any(t => t.name == "Boss Defeated Pop Up")) return;
            var view = StyleEpitaph(root, theme, "Boss Defeated", BrassPaletteBuilder.Active().victory, "bossDefeatedPresentation");
            view.title.text = view.echo.text = "GRANDE INIMIGO DERROTADO";
            view.victory = true;
        }

        static BrassDeathPresentation StyleEpitaph(Transform root, BrassHudTheme theme, string prefix, Color lettering, string managerField)
        {
            var art = theme.artwork;
            var palette = BrassPaletteBuilder.Active();
            Stretch(Find(root, "Pop Up Manager"));
            RectTransform popup = Find(root, prefix + " Pop Up"); Stretch(popup);
            var group = Add<CanvasGroup>(popup.gameObject); group.alpha = 0; group.blocksRaycasts = false; group.interactable = false;
            var legacyBackground = popup.Find("Background"); if (legacyBackground) legacyBackground.gameObject.SetActive(false);
            var backdrop = Child(popup, "BS Veil"); Stretch(backdrop); backdrop.SetAsFirstSibling();
            // Elden Ring style: the world stays visible; only a soft black band crosses the screen behind the text.
            Retire(backdrop, "Dimmer"); Retire(backdrop, "Vignette"); Retire(backdrop, "Ash Haze");
            if (!art.deathBand) BrassHudSpriteAssets.ImportDeathBand(art);
            var band = SpritePicture(backdrop, "Band", art.deathBand, BrassUIPalette.WithAlpha(palette.ink, theme.deathDarkness));
            Place(band.rectTransform, Center, Vector2.zero, new Vector2(0, theme.deathBandHeight), Center);
            band.rectTransform.anchorMin = new Vector2(0, .5f); band.rectTransform.anchorMax = new Vector2(1, .5f);
            var composition = Child(popup, "BS Epitaph");
            Place(composition, Center, Vector2.zero, new Vector2(1000, theme.deathBandHeight), Center);
            Retire(composition, "Severed Ember"); Retire(composition, "Epitaph Rule");
            var title = Find(popup, prefix + " Pop Up Text").GetComponent<TextMeshProUGUI>();
            var echo = Find(popup, prefix + " Background Text").GetComponent<TextMeshProUGUI>();
            echo.transform.SetParent(composition, false); title.transform.SetParent(composition, false);
            StyleText(title, theme, 80, theme.deathTitleSpacing, lettering); StyleText(echo, theme, 80, theme.deathEchoSpacing.x, lettering);
            title.enableAutoSizing = true; title.fontSizeMin = 38; title.fontSizeMax = 80;
            // The echo grows past the title on purpose: fixed size, free to overflow its rect.
            echo.overflowMode = TextOverflowModes.Overflow;
            Place(title.rectTransform, Center, Vector2.zero, new Vector2(960, 120), Center);
            Place(echo.rectTransform, Center, Vector2.zero, new Vector2(1800, 120), Center);
            echo.alpha = 0;
            var manager = Find(root, "Pop Up Manager").GetComponent<PlayerUIPopUpManager>();
            // One presentation per pop-up on the always-active manager: the pop-up itself starts inactive.
            var view = manager.GetComponents<BrassDeathPresentation>().FirstOrDefault(v => v.root == group);
            if (!view) view = manager.gameObject.AddComponent<BrassDeathPresentation>();
            view.theme = theme; view.root = group; view.title = title; view.echo = echo;
            view.backdrop = Add<CanvasGroup>(backdrop.gameObject); view.lettering = Add<CanvasGroup>(composition.gameObject);
            var serialized = new SerializedObject(manager);
            serialized.FindProperty(managerField).objectReferenceValue = view;
            serialized.ApplyModifiedPropertiesWithoutUndo();
            popup.gameObject.SetActive(false);
            return view;
        }

        static Image SpritePicture(Transform parent, string name, Sprite sprite, Color color)
        {
            var image = Picture(parent, name, color); image.sprite = sprite; image.type = Image.Type.Simple;
            return image;
        }

        static Image[] MirroredFrame(RectTransform parent, Sprite half, Color color)
        {
            var result = new Image[2];
            for (int i = 0; i < 2; i++)
            {
                var image = SpritePicture(parent, i == 0 ? "Left" : "Right", half, color);
                var rect = image.rectTransform;
                Stretch(rect);
                rect.anchorMin = new Vector2(i * .5f, 0); rect.anchorMax = new Vector2((i + 1) * .5f, 1);
                rect.localScale = new Vector3(i == 0 ? 1 : -1, 1, 1);
                result[i] = image;
            }
            return result;
        }

        static T Add<T>(GameObject go) where T : Component { var c = go.GetComponent<T>(); return c ? c : go.AddComponent<T>(); }
        // Removes builder-made decoration; children owned by a prefab instance are only hidden.
        static void Retire(Transform parent, string name)
        {
            var child = parent.Find(name); if (!child) return;
            if (PrefabUtility.IsPartOfPrefabInstance(child)) child.gameObject.SetActive(false);
            else UnityEngine.Object.DestroyImmediate(child.gameObject);
        }
        static RectTransform Find(Transform root, string name) => root.GetComponentsInChildren<RectTransform>(true).First(t => t.name == name);
        static RectTransform Child(Transform parent, string name)
        {
            var existing = parent.Find(name) as RectTransform; if (existing) return existing;
            var go = new GameObject(name, typeof(RectTransform)); go.layer = 5; go.transform.SetParent(parent, false); return (RectTransform)go.transform;
        }
        static Image Picture(Transform parent, string name, Color color)
        { var g = Add<Image>(Child(parent, name).gameObject); g.color = color; g.raycastTarget = false; return g; }
        static TMP_Text Label(Transform parent, string name, string text, BrassHudTheme theme, float size, float spacing, Color color)
        { var t = Add<TextMeshProUGUI>(Child(parent, name).gameObject); t.text = text; StyleText(t, theme, size, spacing, color); if (theme.categoryMaterial) t.fontSharedMaterial = theme.categoryMaterial; return t; }
        static void StyleText(TMP_Text text, BrassHudTheme theme, float size, float spacing, Color color)
        {
            text.font = theme.displayFont; text.fontSize = size; text.enableAutoSizing = false; text.characterSpacing = spacing;
            text.color = color; text.fontStyle = FontStyles.Normal; text.alignment = TextAlignmentOptions.Center;
            text.raycastTarget = false; text.enableVertexGradient = false; text.margin = Vector4.zero;
            text.textWrappingMode = TextWrappingModes.NoWrap;
        }
        static void Place(RectTransform t, Vector2 anchor, Vector2 position, Vector2 size, Vector2 pivot)
        { t.anchorMin = t.anchorMax = anchor; t.pivot = pivot; t.sizeDelta = size; t.anchoredPosition = position; t.localScale = Vector3.one; t.localRotation = Quaternion.identity; }
        static void Stretch(RectTransform t, float x = 0, float y = 0)
        { t.anchorMin = Vector2.zero; t.anchorMax = Vector2.one; t.pivot = Center; t.offsetMin = new Vector2(x, y); t.offsetMax = new Vector2(-x, -y); t.localScale = Vector3.one; t.localRotation = Quaternion.identity; }
    }
}
