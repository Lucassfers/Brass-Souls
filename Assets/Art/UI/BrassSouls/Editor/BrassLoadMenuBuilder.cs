using System;
using System.Linq;
using TMPro;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UI;
using Object = UnityEngine.Object;

namespace BrassSouls.UI.Editor
{
    /// <summary>
    /// Builds the "Carregar Jogo" screen: list, slot prefab, details panel, footer and delete dialog.
    /// Repeatable and explicit; never runs on import or at runtime. Existing button events keep their targets,
    /// except "VOLTAR", which now fades out through UI_Load_Game_Menu.Close before returning to the main menu.
    /// </summary>
    public static class BrassLoadMenuBuilder
    {
        const string SlotPath = "Assets/Prefabs/Save Slot (0).prefab";
        const string FontPath = "Assets/Art/UI/BrassSouls/Fonts/Cinzel HUD SDF.asset";
        // Neutral (greyscale) copy of "Assets/Art/Feixe Mágico de Energia Azul.png", tinted by the palette accent.
        const string GlowPath = "Assets/Art/UI/BrassSouls/Sprites/Load/slot-beam.png";
        const string ArtworkPath = "Assets/Art/UI/BrassSouls/HUD/BrassHudSprites.asset";
        const float LayoutWidth = 1640;

        // Aliases for the active palette tokens (design.md); resolved when Apply runs.
        static BrassUIPalette palette;
        static Color Ink => palette.ink;
        static Color Parchment => palette.text;
        static Color Brass => palette.metal;
        static Color Ether => palette.accent;
        static Color Muted => palette.textMuted;
        static readonly Vector2 Center = new Vector2(.5f, .5f);
        static TMP_FontAsset font;

        [MenuItem("Tools/Brass Souls/UI/Apply load menu")]
        public static void Apply()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode) throw new InvalidOperationException("Exit Play Mode before styling.");
            var manager = Object.FindFirstObjectByType<TittleScreenManager>();
            if (!manager) throw new InvalidOperationException("Open Scene_Main_Menu_01 first.");
            palette = BrassPaletteBuilder.Active();
            font = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(FontPath);
            var artwork = AssetDatabase.LoadAssetAtPath<BrassHudSprites>(ArtworkPath);
            if (!font || !artwork) throw new InvalidOperationException("Missing Cinzel font asset or Brass HUD sprite catalog.");
            if (!AssetDatabase.LoadAssetAtPath<Sprite>(GlowPath)) throw new InvalidOperationException("Missing slot beam sprite at " + GlowPath + ".");

            BuildSlotPrefab();
            var menu = BuildLoadMenu(Find(manager.transform, "Title Screen Load Menu"), manager, artwork);
            var managerObject = new SerializedObject(manager);
            managerObject.FindProperty("loadGameMenu").objectReferenceValue = menu;
            managerObject.ApplyModifiedPropertiesWithoutUndo();

            EditorSceneManager.MarkSceneDirty(manager.gameObject.scene);
            EditorSceneManager.SaveScene(manager.gameObject.scene);
            AssetDatabase.SaveAssets();
        }

        // SAVE SLOT PREFAB

        static void BuildSlotPrefab()
        {
            var root = PrefabUtility.LoadPrefabContents(SlotPath);
            try
            {
                var slot = root.transform;
                // The slot shows the selection, not the hover: replace the generic menu button skin.
                var genericVisual = root.GetComponent<BrassButtonVisual>(); if (genericVisual) Object.DestroyImmediate(genericVisual);
                DestroyChild(slot, "BS Selection Rule"); DestroyChild(slot, "Save Slot Icon");

                var button = root.GetComponent<Button>();
                button.transition = Selectable.Transition.None;
                button.navigation = new Navigation { mode = Navigation.Mode.Explicit }; // set at runtime by the menu
                var background = root.GetComponent<Image>(); background.sprite = null; background.raycastTarget = true;
                background.color = WithAlpha(palette.surface, .55f);
                var element = Add<LayoutElement>(root); element.minHeight = element.preferredHeight = 96;
                Add<UI_Select_On_Hover>(root);

                var frame = Metal(Child(slot, "BS Archive Plate"), BrassGraphic.Shape.Panel, WithAlpha(Brass, .14f));
                Stretch(frame.rectTransform); frame.transform.SetSiblingIndex(0);

                var selection = Child(slot, "BS Slot Selection"); Stretch(selection); selection.SetSiblingIndex(1);
                var selectionGroup = Add<CanvasGroup>(selection.gameObject); selectionGroup.alpha = 0; selectionGroup.interactable = false;
                // The glow is artwork (Assets/Art), not generated geometry; drop the old procedural component if present.
                var glowRect = Child(selection, "BS Slot Glow");
                var oldGlow = glowRect.GetComponent<BrassGraphic>(); if (oldGlow) Object.DestroyImmediate(oldGlow);
                var glow = Picture(glowRect, WithAlpha(Ether, .75f), AssetDatabase.LoadAssetAtPath<Sprite>(GlowPath));
                glow.rectTransform.anchorMin = Vector2.zero; glow.rectTransform.anchorMax = new Vector2(0, 1); glow.rectTransform.pivot = new Vector2(0, .5f);
                glow.rectTransform.sizeDelta = new Vector2(460, -8); glow.rectTransform.anchoredPosition = new Vector2(2, 0);
                var marker = Metal(Child(selection, "BS Slot Marker"), BrassGraphic.Shape.Diamond, Brass);
                Place(marker.rectTransform, new Vector2(0, .5f), new Vector2(31, 0), new Vector2(18, 18), Center);
                var markerGap = Metal(Child(marker.transform, "BS Slot Marker Gap"), BrassGraphic.Shape.Diamond, Ink);
                Place(markerGap.rectTransform, Center, Vector2.zero, new Vector2(12, 12), Center);
                var markerCore = Metal(Child(marker.transform, "BS Slot Marker Core"), BrassGraphic.Shape.Diamond, Ether);
                Place(markerCore.rectTransform, Center, Vector2.zero, new Vector2(6, 6), Center);

                // "EXCLUIR" is not a Selectable: clicking it keeps the slot selected and never loads the game.
                var delete = Child(selection, "Delete Slot");
                delete.anchorMin = new Vector2(1, 0); delete.anchorMax = Vector2.one; delete.pivot = new Vector2(1, .5f);
                delete.sizeDelta = new Vector2(130, 0); delete.anchoredPosition = Vector2.zero;
                var hitArea = Picture(delete, Color.clear); hitArea.raycastTarget = true;
                delete.GetComponent<CanvasRenderer>().cullTransparentMesh = false;
                var divider = Picture(Child(delete, "BS Delete Divider"), WithAlpha(Brass, .35f));
                Place(divider.rectTransform, new Vector2(0, .5f), Vector2.zero, new Vector2(1, 56), Center);
                var deleteLabel = Label(Child(delete, "Delete Label"), "EXCLUIR", 15, 4, Brass, TextAlignmentOptions.Center);
                Place(deleteLabel.rectTransform, Center, new Vector2(0, 12), new Vector2(120, 24), Center);
                Place(KeyChip(delete, "BS Delete Key", "Del", 13), Center, new Vector2(0, -16), new Vector2(44, 22), Center);
                var deleteButton = Add<UI_Save_Slot_Delete_Button>(delete.gameObject);

                var info = (slot.Find("Info") ?? slot.Find("Layout Group")) as RectTransform;
                info.name = "Info";
                var oldLayout = info.GetComponent<LayoutGroup>(); if (oldLayout) Object.DestroyImmediate(oldLayout);
                Stretch(info, 64, 0, 150, 0); info.SetSiblingIndex(2);
                var characterName = Find(info, "Character Name").GetComponent<TextMeshProUGUI>();
                Style(characterName, 28, 1, Parchment, TextAlignmentOptions.Left);
                Place(characterName.rectTransform, new Vector2(0, 1), new Vector2(0, -14), new Vector2(520, 38), new Vector2(0, 1));
                var location = Label(Child(info, "Location"), "Local", 19, 2, Muted, TextAlignmentOptions.Right);
                Place(location.rectTransform, Vector2.one, new Vector2(0, -18), new Vector2(300, 32), Vector2.one);
                var underline = Metal(Child(info, "BS Slot Underline"), BrassGraphic.Shape.Fade, WithAlpha(Brass, .28f));
                underline.rectTransform.anchorMin = new Vector2(0, .5f); underline.rectTransform.anchorMax = new Vector2(1, .5f);
                underline.rectTransform.pivot = Center; underline.rectTransform.sizeDelta = new Vector2(0, 1); underline.rectTransform.anchoredPosition = new Vector2(0, -2);
                var attributes = Label(Child(info, "Attributes"), "Vitalidade 0   ·   Resistência 0", 17, 2, Muted, TextAlignmentOptions.Left);
                Place(attributes.rectTransform, Vector2.zero, new Vector2(0, 14), new Vector2(560, 28), Vector2.zero);
                var timePlayed = Find(info, "Time Played").GetComponent<TextMeshProUGUI>();
                Style(timePlayed, 20, 2, Muted, TextAlignmentOptions.Right);
                Place(timePlayed.rectTransform, new Vector2(1, 0), new Vector2(0, 14), new Vector2(220, 28), new Vector2(1, 0));

                var saveSlot = root.GetComponent<UI_Character_Save_Slot>();
                var slotObject = new SerializedObject(saveSlot);
                slotObject.FindProperty("characterName").objectReferenceValue = characterName;
                slotObject.FindProperty("timedPlayed").objectReferenceValue = timePlayed;
                slotObject.FindProperty("location").objectReferenceValue = location;
                slotObject.FindProperty("attributes").objectReferenceValue = attributes;
                slotObject.FindProperty("background").objectReferenceValue = background;
                slotObject.FindProperty("frame").objectReferenceValue = frame;
                slotObject.FindProperty("selectionGroup").objectReferenceValue = selectionGroup;
                slotObject.FindProperty("palette").objectReferenceValue = palette;
                slotObject.ApplyModifiedPropertiesWithoutUndo();
                var deleteObject = new SerializedObject(deleteButton);
                deleteObject.FindProperty("saveSlot").objectReferenceValue = saveSlot;
                deleteObject.FindProperty("label").objectReferenceValue = deleteLabel;
                deleteObject.FindProperty("palette").objectReferenceValue = palette;
                deleteObject.ApplyModifiedPropertiesWithoutUndo();

                PrefabUtility.SaveAsPrefabAsset(root, SlotPath);
            }
            finally { PrefabUtility.UnloadPrefabContents(root); }
        }

        // LOAD MENU

        static UI_Load_Game_Menu BuildLoadMenu(RectTransform load, TittleScreenManager manager, BrassHudSprites artwork)
        {
            Stretch(load);
            var backdropImage = load.GetComponent<Image>(); backdropImage.sprite = null; backdropImage.raycastTarget = true;
            backdropImage.color = Ink; // opaque: with linear colour space even 3% let the title art show through
            var screenGroup = Add<CanvasGroup>(load.gameObject);
            var menu = Add<UI_Load_Game_Menu>(load.gameObject);

            var backdrop = Child(load, "BS Load Backdrop"); Stretch(backdrop); backdrop.SetSiblingIndex(0);
            var mist = Picture(Child(backdrop, "BS Load Mist"), WithAlpha(palette.mist, .07f), artwork.deathMist);
            Place(mist.rectTransform, Center, new Vector2(0, -170), new Vector2(2600, 860), Center);
            var vignette = Picture(Child(backdrop, "BS Load Vignette"), Color.white, artwork.vignette); Stretch(vignette.rectTransform);

            var layout = Child(load, "BS Load Layout"); layout.SetSiblingIndex(1);
            Place(layout, Center, Vector2.zero, new Vector2(LayoutWidth, 1080), Center);
            Place(Metal(Child(layout, "BS Load Frame Top"), BrassGraphic.Shape.Rule, WithAlpha(Brass, .45f)).rectTransform, Center, new Vector2(0, 492), new Vector2(1560, 8), Center);
            Place(Metal(Child(layout, "BS Load Frame Bottom"), BrassGraphic.Shape.Rule, WithAlpha(Brass, .45f)).rectTransform, Center, new Vector2(0, -492), new Vector2(1560, 8), Center);
            var heading = Label(Adopt(layout, load, "BS Archive Heading"), "CARREGAR JOGO", 46, 14, Parchment, TextAlignmentOptions.Center);
            Place(heading.rectTransform, Center, new Vector2(0, 428), new Vector2(1100, 70), Center);
            var ornament = Metal(Adopt(layout, load, "BS Archive Rule"), BrassGraphic.Shape.Ornament, Brass);
            Place(ornament.rectTransform, Center, new Vector2(0, 378), new Vector2(820, 24), Center);

            // List
            var scroll = load.GetComponentInChildren<ScrollRect>(true);
            var list = (RectTransform)scroll.transform; if (list.parent != layout) list.SetParent(layout, false);
            Place(list, Center, new Vector2(-300, 18), new Vector2(980, 624), Center);
            var viewport = Find(list, "Mask"); Stretch(viewport);
            var viewportImage = viewport.GetComponent<Image>();
            if (viewportImage) { viewportImage.color = Color.clear; viewportImage.raycastTarget = true; viewport.GetComponent<CanvasRenderer>().cullTransparentMesh = false; }
            Add<RectMask2D>(viewport.gameObject);
            scroll.viewport = viewport; scroll.horizontal = false; scroll.vertical = true;
            scroll.movementType = ScrollRect.MovementType.Clamped; scroll.inertia = true; scroll.scrollSensitivity = 32;
            scroll.verticalScrollbarVisibility = ScrollRect.ScrollbarVisibility.AutoHide;
            var content = scroll.content;
            content.anchorMin = new Vector2(0, 1); content.anchorMax = Vector2.one; content.pivot = new Vector2(.5f, 1);
            content.anchoredPosition = Vector2.zero; content.sizeDelta = Vector2.zero;
            var column = Add<VerticalLayoutGroup>(content.gameObject);
            column.padding = new RectOffset(0, 0, 0, 0); column.spacing = 8; column.childAlignment = TextAnchor.UpperCenter;
            column.childControlWidth = column.childControlHeight = true; column.childForceExpandWidth = true; column.childForceExpandHeight = false;
            Add<ContentSizeFitter>(content.gameObject).verticalFit = ContentSizeFitter.FitMode.PreferredSize;
            if (scroll.verticalScrollbar)
            {
                var rail = scroll.verticalScrollbar;
                Place((RectTransform)rail.transform, new Vector2(1, .5f), new Vector2(22, 0), new Vector2(3, 600), Center);
                rail.GetComponent<Image>().color = palette.wornMetal;
                var handle = rail.handleRect.GetComponent<Image>(); handle.sprite = null; handle.color = WithAlpha(Brass, .7f);
                rail.navigation = new Navigation { mode = Navigation.Mode.None };
            }
            var slots = content.GetComponentsInChildren<UI_Character_Save_Slot>(true).OrderBy(s => s.transform.GetSiblingIndex()).ToArray();
            foreach (var slot in slots) KeepOnlySlotOverrides(slot);

            var empty = Child(layout, "BS No Saves Message");
            Place(empty, Center, new Vector2(0, 18), new Vector2(980, 120), Center); // centred: no details panel without saves
            Place(Label(Child(empty, "Message"), "Nenhum save encontrado", 28, 6, Muted, TextAlignmentOptions.Center).rectTransform, Center, new Vector2(0, 12), new Vector2(900, 44), Center);
            Place(Metal(Child(empty, "BS No Saves Ornament"), BrassGraphic.Shape.Ornament, WithAlpha(Brass, .6f)).rectTransform, Center, new Vector2(0, -30), new Vector2(420, 20), Center);
            empty.gameObject.SetActive(false);

            // Details
            var details = Child(layout, "BS Details Panel");
            Place(details, Center, new Vector2(530, 18), new Vector2(520, 624), Center);
            var detailsGroup = Add<CanvasGroup>(details.gameObject); detailsGroup.alpha = 0; detailsGroup.interactable = false; detailsGroup.blocksRaycasts = false;
            Stretch(Picture(Child(details, "BS Details Surface"), WithAlpha(palette.surface, .80f)).rectTransform);
            Stretch(Metal(Child(details, "BS Details Frame"), BrassGraphic.Shape.Panel, WithAlpha(Brass, .6f)).rectTransform);
            var top = new Vector2(.5f, 1);
            var slotNumber = Label(Child(details, "Details Slot Number"), "SLOT 01", 16, 8, Brass, TextAlignmentOptions.Center);
            Place(slotNumber.rectTransform, top, new Vector2(0, -44), new Vector2(440, 26), Center);
            var detailsName = Label(Child(details, "Details Character Name"), "Personagem", 34, 3, Parchment, TextAlignmentOptions.Center);
            Place(detailsName.rectTransform, top, new Vector2(0, -92), new Vector2(460, 48), Center);
            Place(Metal(Child(details, "BS Details Ornament"), BrassGraphic.Shape.Ornament, Brass).rectTransform, top, new Vector2(0, -136), new Vector2(380, 20), Center);
            var detailsLocation = DetailRow(details, "Details Location", "Local", 0);
            var detailsTime = DetailRow(details, "Details Time Played", "Tempo de jogo", 1);
            var detailsHealth = DetailRow(details, "Details Health", "Vida", 2);
            var detailsStamina = DetailRow(details, "Details Stamina", "Estamina", 3);
            var detailsVitality = DetailRow(details, "Details Vitality", "Vitalidade", 4);
            var detailsEndurance = DetailRow(details, "Details Endurance", "Resistência", 5);
            Place(Metal(Child(details, "BS Details Footer Rule"), BrassGraphic.Shape.Ornament, WithAlpha(Brass, .45f)).rectTransform, new Vector2(.5f, 0), new Vector2(0, 44), new Vector2(300, 20), Center);

            // Footer
            var footer = Child(layout, "BS Load Footer");
            Place(footer, Center, new Vector2(0, -420), new Vector2(1560, 140), Center);
            Place(Metal(Child(footer, "BS Footer Rule"), BrassGraphic.Shape.Rule, WithAlpha(Brass, .8f)).rectTransform, Center, new Vector2(0, 66), new Vector2(1560, 8), Center);
            var managerObject = new SerializedObject(manager);
            var returnButton = (Button)managerObject.FindProperty("loadMenuReturnButton").objectReferenceValue;
            if (returnButton.transform.parent != footer) returnButton.transform.SetParent(footer, false);
            var oldElement = returnButton.GetComponent<LayoutElement>(); if (oldElement) Object.DestroyImmediate(oldElement);
            Place((RectTransform)returnButton.transform, Center, new Vector2(-690, -12), new Vector2(200, 56), Center);
            var returnLabel = returnButton.GetComponentInChildren<TextMeshProUGUI>(true);
            returnLabel.gameObject.name = "Return Label"; returnLabel.text = "VOLTAR";
            Style(returnLabel, 22, 5, Parchment, TextAlignmentOptions.Center); Stretch(returnLabel.rectTransform, 18, 0, 18, 0);
            Add<UI_Select_On_Hover>(returnButton.gameObject);
            Visual(returnButton, returnLabel);
            RouteReturnThroughMenu(returnButton, menu);
            var prompt = Label(Child(footer, "BS Footer Prompt"), "Selecione um personagem para carregar.", 19, 2, Muted, TextAlignmentOptions.Center);
            Place(prompt.rectTransform, Center, new Vector2(0, 32), new Vector2(900, 30), Center);
            var hints = Child(footer, "BS Footer Hints");
            Place(hints, Center, new Vector2(0, -12), new Vector2(700, 34), Center);
            var hintRow = Add<HorizontalLayoutGroup>(hints.gameObject); hintRow.spacing = 44; hintRow.childAlignment = TextAnchor.MiddleCenter;
            hintRow.childControlWidth = hintRow.childControlHeight = true; hintRow.childForceExpandWidth = hintRow.childForceExpandHeight = false;
            var hintLoad = Hint(hints, "BS Hint Load", "Enter", 68, "Carregar");
            var hintDelete = Hint(hints, "BS Hint Delete", "Del", 48, "Excluir");
            // "Voltar" stays only as the VOLTAR button (mouse, focus without saves, last slot down); Esc still works.
            var oldBackHint = hints.Find("BS Hint Back"); if (oldBackHint) oldBackHint.gameObject.SetActive(false);

            // Delete dialog: last sibling so it covers heading, list and footer.
            var popup = Find(load, "Delete Character Slot Pop Up");
            if (popup.parent != load) popup.SetParent(load, false);
            Stretch(popup); popup.SetAsLastSibling();
            var overlay = popup.GetComponent<Image>(); overlay.sprite = null; overlay.color = palette.scrim; overlay.raycastTarget = true;
            var popupGroup = Add<CanvasGroup>(popup.gameObject);
            var surface = Picture(Child(popup, "BS Dialog Surface"), palette.surface);
            Place(surface.rectTransform, Center, Vector2.zero, new Vector2(820, 340), Center); surface.transform.SetSiblingIndex(0);
            var dialogFrame = Metal(Child(popup, "BS Dialog Frame"), BrassGraphic.Shape.Panel, Brass);
            Place(dialogFrame.rectTransform, Center, Vector2.zero, new Vector2(812, 332), Center); dialogFrame.transform.SetSiblingIndex(1);
            Place(Metal(Child(popup, "BS Dialog Ornament"), BrassGraphic.Shape.Ornament, Brass).rectTransform, Center, new Vector2(0, 124), new Vector2(360, 20), Center);
            var titleRect = popup.Find("Delete Pop Up Title") as RectTransform;
            if (!titleRect) { titleRect = popup.Find("Text (TMP)") as RectTransform; titleRect.name = "Delete Pop Up Title"; }
            var title = Label(titleRect, "Excluir este personagem?", 30, 2, Parchment, TextAlignmentOptions.Center);
            Place(title.rectTransform, Center, new Vector2(0, 78), new Vector2(760, 46), Center);
            var deleteName = Label(Child(popup, "Delete Pop Up Character Name"), "Personagem", 24, 3, Brass, TextAlignmentOptions.Center);
            Place(deleteName.rectTransform, Center, new Vector2(0, 30), new Vector2(760, 36), Center);
            var warning = Label(Child(popup, "Delete Pop Up Warning"), "Esta ação não pode ser desfeita.", 19, 2, Muted, TextAlignmentOptions.Center);
            Place(warning.rectTransform, Center, new Vector2(0, -12), new Vector2(760, 30), Center);
            Stretch(Find(popup, "Group"));
            var buttons = popup.GetComponentsInChildren<Button>(true);
            var confirm = buttons.First(b => Calls(b, "DeleteCharacterSlot"));
            var cancel = buttons.First(b => Calls(b, "CloseDeleteCharacterPopUp"));
            cancel.gameObject.name = "Delete Character Cancel Button";
            DialogButton(confirm, "Sim", -150); DialogButton(cancel, "Não", 150);
            confirm.navigation = new Navigation { mode = Navigation.Mode.Explicit, selectOnLeft = cancel, selectOnRight = cancel, selectOnUp = cancel, selectOnDown = cancel };
            cancel.navigation = new Navigation { mode = Navigation.Mode.Explicit, selectOnLeft = confirm, selectOnRight = confirm, selectOnUp = confirm, selectOnDown = confirm };

            var menuObject = new SerializedObject(menu);
            void Ref(string property, Object value) => menuObject.FindProperty(property).objectReferenceValue = value;
            void Refs(string property, Object[] values)
            {
                var array = menuObject.FindProperty(property); array.arraySize = values.Length;
                for (int i = 0; i < values.Length; i++) array.GetArrayElementAtIndex(i).objectReferenceValue = values[i];
            }
            Ref("screenGroup", screenGroup); Ref("layoutRoot", layout);
            menuObject.FindProperty("layoutWidth").floatValue = LayoutWidth;
            Refs("characterSlots", slots.Cast<Object>().ToArray());
            Ref("scrollRect", scroll); Ref("returnButton", returnButton); Ref("noCharacterSlotsMessage", empty.gameObject);
            Refs("characterSlotHints", new Object[] { prompt.gameObject, hintLoad, hintDelete });
            Ref("detailsGroup", detailsGroup); Ref("detailsSlotNumber", slotNumber); Ref("detailsCharacterName", detailsName);
            Ref("detailsLocation", detailsLocation); Ref("detailsTimePlayed", detailsTime); Ref("detailsHealth", detailsHealth);
            Ref("detailsStamina", detailsStamina); Ref("detailsVitality", detailsVitality); Ref("detailsEndurance", detailsEndurance);
            Ref("deletePopUp", popup.gameObject); Ref("deletePopUpGroup", popupGroup);
            Ref("deletePopUpCharacterName", deleteName); Ref("deletePopUpCancelButton", cancel);
            Ref("mist", mist.rectTransform);
            menuObject.ApplyModifiedPropertiesWithoutUndo();
            return menu;
        }

        static TextMeshProUGUI DetailRow(RectTransform details, string name, string label, int index)
        {
            var row = Child(details, name);
            Place(row, new Vector2(.5f, 1), new Vector2(0, -196 - index * 64), new Vector2(440, 44), Center);
            Stretch(Label(Child(row, "Label"), label, 17, 3, Muted, TextAlignmentOptions.Left).rectTransform);
            var value = Label(Child(row, "Value"), "-", 22, 1, Parchment, TextAlignmentOptions.Right);
            Stretch(value.rectTransform, 170, 0, 0, 0);
            var line = Picture(Child(row, "BS Row Line"), WithAlpha(Brass, .16f));
            line.rectTransform.anchorMin = Vector2.zero; line.rectTransform.anchorMax = new Vector2(1, 0); line.rectTransform.pivot = new Vector2(.5f, 0);
            line.rectTransform.sizeDelta = new Vector2(0, 1); line.rectTransform.anchoredPosition = Vector2.zero;
            return value;
        }

        static GameObject Hint(RectTransform parent, string name, string key, float keyWidth, string action)
        {
            var hint = Child(parent, name);
            var row = Add<HorizontalLayoutGroup>(hint.gameObject); row.spacing = 10; row.childAlignment = TextAnchor.MiddleLeft;
            row.childControlWidth = row.childControlHeight = true; row.childForceExpandWidth = row.childForceExpandHeight = false;
            var chip = KeyChip(hint, "Key", key, 13);
            var size = Add<LayoutElement>(chip.gameObject); size.preferredWidth = keyWidth; size.preferredHeight = 26;
            Label(Child(hint, "Label"), action, 19, 2, Parchment, TextAlignmentOptions.Left);
            return hint.gameObject;
        }

        static RectTransform KeyChip(RectTransform parent, string name, string key, float size)
        {
            var chip = Child(parent, name);
            Metal(chip, BrassGraphic.Shape.Panel, WithAlpha(Brass, .85f));
            Stretch(Label(Child(chip, "Key Label"), key, size, 1, Parchment, TextAlignmentOptions.Center).rectTransform);
            return chip;
        }

        static void DialogButton(Button button, string text, float x)
        {
            Place((RectTransform)button.transform, Center, new Vector2(x, -102), new Vector2(240, 58), Center);
            var label = button.GetComponentInChildren<TextMeshProUGUI>(true);
            label.text = text; Style(label, 24, 4, Parchment, TextAlignmentOptions.Center); Stretch(label.rectTransform, 18, 0, 18, 0);
            Add<UI_Select_On_Hover>(button.gameObject);
            Visual(button, label);
        }

        // Shared menu-button states (idle, highlight, pressed, disabled) come from the palette at runtime.
        static void Visual(Button button, TMP_Text label)
        {
            var visual = Add<BrassButtonVisual>(button.gameObject);
            if (!visual.label) { visual.label = label; visual.lettering = label.rectTransform; }
            visual.palette = palette;
            EditorUtility.SetDirty(visual);
            // Focus rule from the earlier menu skin, if present: the accent marks focus on every screen.
            var rule = button.transform.Find("BS Selection Rule");
            var ruleGraphic = rule ? rule.GetComponent<BrassGraphic>() : null;
            if (ruleGraphic) { ruleGraphic.color = Ether; ruleGraphic.SetAllDirty(); EditorUtility.SetDirty(ruleGraphic); }
        }

        static void RouteReturnThroughMenu(Button button, UI_Load_Game_Menu menu)
        {
            var onClick = button.onClick;
            for (int i = onClick.GetPersistentEventCount() - 1; i >= 0; i--)
            {
                string method = onClick.GetPersistentMethodName(i);
                if (method == "CloseLoadGameMenu" || (method == "Close" && onClick.GetPersistentTarget(i) == menu))
                    UnityEventTools.RemovePersistentListener(onClick, i);
            }
            UnityEventTools.AddVoidPersistentListener(onClick, menu.Close);
            EditorUtility.SetDirty(button);
        }

        static void KeepOnlySlotOverrides(UI_Character_Save_Slot slot)
        {
            // The prefab owns the slot look; instances keep their slot index, name and the layout-driven transform.
            // The earlier skin also added objects and components straight onto each instance; revert those too.
            if (!PrefabUtility.IsPartOfPrefabInstance(slot)) return;
            foreach (var added in PrefabUtility.GetAddedComponents(slot.gameObject)) added.Revert(InteractionMode.AutomatedAction);
            foreach (var added in PrefabUtility.GetAddedGameObjects(slot.gameObject)) added.Revert(InteractionMode.AutomatedAction);
            foreach (var removed in PrefabUtility.GetRemovedComponents(slot.gameObject)) removed.Revert(InteractionMode.AutomatedAction);
            var rootTransform = PrefabUtility.GetCorrespondingObjectFromSource(slot.transform);
            var rootObject = PrefabUtility.GetCorrespondingObjectFromSource(slot.gameObject);
            var script = PrefabUtility.GetCorrespondingObjectFromSource(slot);
            var kept = PrefabUtility.GetPropertyModifications(slot.gameObject).Where(m => m.target == rootTransform
                || (m.target == rootObject && m.propertyPath == "m_Name") || (m.target == script && m.propertyPath == "characterSlot")).ToArray();
            PrefabUtility.SetPropertyModifications(slot.gameObject, kept);
        }

        static bool Calls(Button button, string method)
        {
            for (int i = 0; i < button.onClick.GetPersistentEventCount(); i++)
                if (button.onClick.GetPersistentMethodName(i) == method) return true;
            return false;
        }

        // HELPERS

        static Color WithAlpha(Color color, float alpha) { color.a = alpha; return color; }
        static T Add<T>(GameObject go) where T : Component { var c = go.GetComponent<T>(); return c ? c : go.AddComponent<T>(); }
        static RectTransform Find(Transform root, string name) => root.GetComponentsInChildren<RectTransform>(true).FirstOrDefault(t => t.name == name);
        static void DestroyChild(Transform parent, string name) { var child = parent.Find(name); if (child) Object.DestroyImmediate(child.gameObject); }
        static RectTransform Child(Transform parent, string name)
        {
            var t = parent.Find(name) as RectTransform; if (t) return t;
            var go = new GameObject(name, typeof(RectTransform)); go.layer = 5; go.transform.SetParent(parent, false);
            return (RectTransform)go.transform;
        }
        static RectTransform Adopt(RectTransform parent, Transform searchRoot, string name)
        {
            var existing = Find(searchRoot, name); if (!existing) return Child(parent, name);
            if (existing.parent != parent) existing.SetParent(parent, false);
            return existing;
        }
        static BrassGraphic Metal(RectTransform target, BrassGraphic.Shape shape, Color color)
        {
            Add<CanvasRenderer>(target.gameObject); var g = Add<BrassGraphic>(target.gameObject);
            g.shape = shape; g.color = color; g.raycastTarget = false; g.SetAllDirty(); return g;
        }
        static Image Picture(RectTransform target, Color color, Sprite sprite = null)
        {
            var image = Add<Image>(target.gameObject); image.sprite = sprite; image.type = Image.Type.Simple;
            image.color = color; image.raycastTarget = false; return image;
        }
        static TextMeshProUGUI Label(RectTransform target, string text, float size, float spacing, Color color, TextAlignmentOptions alignment)
        {
            var label = Add<TextMeshProUGUI>(target.gameObject); label.text = text;
            Style(label, size, spacing, color, alignment); return label;
        }
        static void Style(TMP_Text t, float size, float spacing, Color color, TextAlignmentOptions alignment)
        {
            t.font = font; t.fontSharedMaterial = font.material; t.fontSize = size; t.enableAutoSizing = false;
            t.characterSpacing = spacing; t.alignment = alignment; t.color = color; t.fontStyle = FontStyles.Normal;
            t.raycastTarget = false; t.enableVertexGradient = false; t.margin = Vector4.zero;
            t.textWrappingMode = TextWrappingModes.NoWrap; t.overflowMode = TextOverflowModes.Ellipsis;
        }
        static void Place(RectTransform t, Vector2 anchor, Vector2 position, Vector2 size, Vector2 pivot)
        {
            t.anchorMin = t.anchorMax = anchor; t.pivot = pivot; t.sizeDelta = size; t.anchoredPosition = position;
            t.localScale = Vector3.one; t.localRotation = Quaternion.identity;
        }
        static void Stretch(RectTransform t, float left = 0, float bottom = 0, float right = 0, float top = 0)
        {
            t.anchorMin = Vector2.zero; t.anchorMax = Vector2.one; t.pivot = Center;
            t.offsetMin = new Vector2(left, bottom); t.offsetMax = new Vector2(-right, -top);
            t.localScale = Vector3.one; t.localRotation = Quaternion.identity;
        }
    }
}
