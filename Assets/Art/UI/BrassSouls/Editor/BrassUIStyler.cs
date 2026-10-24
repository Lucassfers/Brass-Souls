using System;
using System.Linq;
using System.Text;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UI;

namespace BrassSouls.UI.Editor
{
    /// <summary>Repeatable, explicit editor styling; never runs on import or at runtime.</summary>
    public static class BrassUIStyler
    {
        // Aliases for the active palette tokens (design.md); resolved when a menu command runs.
        static BrassUIPalette palette;
        static TMP_FontAsset font;
        static Color Brass=>palette.metal;
        static Color Ivory=>palette.text;
        static Color Coal=>palette.ink;
        static readonly Vector2 Center=new Vector2(.5f,.5f);

        [MenuItem("Tools/Brass Souls/UI/Apply HUD skin")]
        public static void ApplyHud()
        {
            // Preserve the existing menu command as an alias for the sprite HUD builder.
            BrassHudSkinBuilder.Apply();
        }

        [MenuItem("Tools/Brass Souls/UI/Apply title and menu skin")]
        public static void ApplyMenu()
        {
            RequireEditMode();
            var manager=UnityEngine.Object.FindFirstObjectByType<TittleScreenManager>();
            if(!manager) throw new InvalidOperationException("Open Scene_Main_Menu_01 first.");
            palette=BrassPaletteBuilder.Active();
            font=BrassHudSkinBuilder.GetTheme().displayFont;
            var root=manager.transform;
            SaveAudit(root);
            Scaler(root.GetComponent<CanvasScaler>());
            var background=Find(root,"Title Screen Background");
            background.GetComponent<Image>().color=Coal;
            var atmosphere=Metal(background,"BS Furnace Atmosphere",BrassGraphic.Shape.Atmosphere,palette.furnace);
            atmosphere.edge=Coal; atmosphere.SetAllDirty();
            Stretch(atmosphere.rectTransform); atmosphere.transform.SetAsFirstSibling();
            var logo=Find(root,"Title Screen Banner");
            Place(logo,Center,new Vector2(0,160),new Vector2(1000,578),Center);
            // Layered, animated logo (clock, gear, soul smoke); brand colours are baked in, never tinted.
            BrassLogoBuilder.Apply(logo);
            var divider=Metal(background,"BS Title Divider",BrassGraphic.Shape.Rule,Brass);
            Place(divider.rectTransform,Center,new Vector2(0,-132),new Vector2(510,10),Center);
            var footer=Metal(background,"BS Lower Rule",BrassGraphic.Shape.Rule,palette.wornMetal);
            Place(footer.rectTransform,new Vector2(.5f,0),new Vector2(0,62),new Vector2(160,8),Center);
            var press=Find(root,"Press Start Button").GetComponent<Button>();
            Place(press.transform as RectTransform,Center,new Vector2(0,-246),new Vector2(590,62),Center);
            press.transition=Selectable.Transition.None;
            var pressImage=press.GetComponent<Image>();pressImage.sprite=null;pressImage.color=Color.clear;pressImage.raycastTarget=true;
            var promptText=press.GetComponentInChildren<TMP_Text>(true);
            Text(promptText,21,5,TextAlignmentOptions.Center); promptText.color=Ivory; Stretch(promptText.rectTransform);
            promptText.gameObject.name="Start Prompt Lettering";
            var promptRule=Metal(press.transform,"BS Prompt Rule",BrassGraphic.Shape.Rule,Brass);
            Place(promptRule.rectTransform,Center,new Vector2(0,-28),new Vector2(210,4),Center);
            var menu=Find(root,"Title Screen Main Menu");
            Stretch(menu);
            foreach(var layout in menu.GetComponentsInChildren<LayoutGroup>(true)) layout.enabled=false;
            var group=menu.Find("Layout Group") as RectTransform;
            Place(group,Center,new Vector2(0,-247),new Vector2(450,150),Center);
            int index=0;
            foreach(var button in group.GetComponentsInChildren<Button>(true))
            {
                Place(button.transform as RectTransform,Center,new Vector2(0,36-index*72),new Vector2(410,60),Center);
                StyleButton(button,26,5); index++;
            }
            var titlePresentation=Add<BrassTitlePresentation>(root.gameObject);
            titlePresentation.startButton=press;
            titlePresentation.logo=Add<CanvasGroup>(logo.gameObject);
            titlePresentation.prompt=Add<CanvasGroup>(press.gameObject);
            titlePresentation.mainMenu=Add<CanvasGroup>(menu.gameObject);
            titlePresentation.mainMenu.alpha=1;
            StylePopup(Find(root,"No Character Slots Pop Up"));
            var input=UnityEngine.Object.FindFirstObjectByType<UnityEngine.InputSystem.UI.InputSystemUIInputModule>();
            if(input) input.deselectOnBackgroundClick=false;
            EditorSceneManager.MarkSceneDirty(manager.gameObject.scene);
            EditorSceneManager.SaveScene(manager.gameObject.scene);
            // The load screen, its save slot prefab and the delete dialog have a dedicated builder.
            BrassLoadMenuBuilder.Apply();
        }

        // Same dialog anatomy as the delete confirmation in BrassLoadMenuBuilder (design.md, "Diálogo").
        static void StylePopup(RectTransform popup)
        {
            Stretch(popup);
            var panel=popup.GetComponent<Image>();panel.sprite=null;panel.color=palette.scrim;panel.raycastTarget=true;
            var surface=CreateImage(popup,"BS Dialog Surface",palette.surface);
            Place(surface.rectTransform,Center,Vector2.zero,new Vector2(820,340),Center);surface.transform.SetAsFirstSibling();
            var border=Metal(popup,"BS Dialog Frame",BrassGraphic.Shape.Panel,Brass);
            Place(border.rectTransform,Center,Vector2.zero,new Vector2(812,332),Center);border.transform.SetSiblingIndex(1);
            Place(Metal(popup,"BS Dialog Ornament",BrassGraphic.Shape.Ornament,Brass).rectTransform,Center,new Vector2(0,124),new Vector2(360,20),Center);
            var title=popup.GetComponentsInChildren<TMP_Text>(true).FirstOrDefault(t=>t.transform.parent==popup);
            if(title){Text(title,30,2,TextAlignmentOptions.Center);Place(title.rectTransform,Center,new Vector2(0,30),new Vector2(760,46),Center);}
            var buttons=popup.GetComponentsInChildren<Button>(true);
            foreach(var layout in popup.GetComponentsInChildren<LayoutGroup>(true))layout.enabled=false;
            foreach(var button in buttons)
            {
                if(button.transform.parent!=popup) Stretch(button.transform.parent as RectTransform);
                float x=buttons.Length==1?0:(Array.IndexOf(buttons,button)==0?-150:150);
                Place(button.transform as RectTransform,Center,new Vector2(x,-102),new Vector2(240,58),Center);
                StyleButton(button,24,4);
                var other=buttons.Length==1?button:buttons[1-Array.IndexOf(buttons,button)];
                button.navigation=new Navigation { mode=Navigation.Mode.Explicit,selectOnUp=other,selectOnDown=other,selectOnLeft=other,selectOnRight=other };
            }
        }
        static void StyleButton(Button button,float size,float spacing)
        {
            if(!button) return;
            button.transition=Selectable.Transition.None;
            var image=button.GetComponent<Image>(); if(image){image.sprite=null;image.color=Color.clear;image.raycastTarget=true;}
            var text=button.GetComponentInChildren<TMP_Text>(true);
            Text(text,size,spacing,TextAlignmentOptions.Center);
            if(!button.GetComponent<UI_Character_Save_Slot>()) Stretch(text.rectTransform,18,0);
            // The accent marks focus only: the rule under the selected label.
            var rule=Metal(button.transform,"BS Selection Rule",BrassGraphic.Shape.Rule,palette.accent);
            rule.rectTransform.anchorMin=new Vector2(0,0);rule.rectTransform.anchorMax=new Vector2(1,0);
            rule.rectTransform.sizeDelta=new Vector2(-50,4);rule.rectTransform.anchoredPosition=new Vector2(0,5);
            var group=Add<CanvasGroup>(rule.gameObject);group.alpha=0;group.blocksRaycasts=false;
            var visual=Add<BrassButtonVisual>(button.gameObject);visual.label=text;visual.lettering=text.rectTransform;visual.selection=group;visual.palette=palette;
        }

        public static void SaveAudit(Transform root)
        {
            var sb=new StringBuilder();
            foreach(var b in root.GetComponentsInChildren<Button>(true))
            {
                sb.AppendLine(b.name+" | "+b.onClick.GetPersistentEventCount()+" events");
                for(int i=0;i<b.onClick.GetPersistentEventCount();i++) sb.AppendLine("  "+b.onClick.GetPersistentTarget(i)+" :: "+b.onClick.GetPersistentMethodName(i));
            }
            System.IO.Directory.CreateDirectory("UIReview");
            string path="UIReview/menu-events-before.txt";
            if(!System.IO.File.Exists(path)) System.IO.File.WriteAllText(path,sb.ToString());
            System.IO.File.WriteAllText("UIReview/menu-events-current.txt",sb.ToString());
        }
        static void RequireEditMode(){if(EditorApplication.isPlayingOrWillChangePlaymode)throw new InvalidOperationException("Exit Play Mode before styling.");}
        static void Scaler(CanvasScaler c){c.uiScaleMode=CanvasScaler.ScaleMode.ScaleWithScreenSize;c.referenceResolution=new Vector2(1920,1080);c.screenMatchMode=CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;c.matchWidthOrHeight=1;}
        static T Add<T>(GameObject go) where T:Component {var c=go.GetComponent<T>();return c?c:go.AddComponent<T>();}
        static RectTransform Find(Transform root,string name){return root.GetComponentsInChildren<RectTransform>(true).First(t=>t.name==name);}
        static RectTransform Child(Transform parent,string name){var t=parent.Find(name) as RectTransform;if(t)return t;var go=new GameObject(name,typeof(RectTransform));go.layer=5;go.transform.SetParent(parent,false);return go.transform as RectTransform;}
        static BrassGraphic Metal(Transform parent,string name,BrassGraphic.Shape shape,Color color){var child=Child(parent,name);Add<CanvasRenderer>(child.gameObject);var g=Add<BrassGraphic>(child.gameObject);g.shape=shape;g.color=color;g.raycastTarget=false;g.SetAllDirty();return g;}
        static Image CreateImage(Transform parent,string name,Color color){var g=Add<Image>(Child(parent,name).gameObject);g.color=color;g.raycastTarget=false;return g;}
        static TMP_Text Label(Transform parent,string name,string text,float size,float spacing){var t=Add<TextMeshProUGUI>(Child(parent,name).gameObject);t.text=text;Text(t,size,spacing,TextAlignmentOptions.Center);return t;}
        static void Text(TMP_Text t,float size,float spacing,TextAlignmentOptions align){t.font=font;t.fontSharedMaterial=font.material;t.fontSize=size;t.enableAutoSizing=false;t.characterSpacing=spacing;t.alignment=align;t.color=Ivory;t.fontStyle=FontStyles.Normal;t.raycastTarget=false;t.enableVertexGradient=false;t.margin=Vector4.zero;t.textWrappingMode=TextWrappingModes.NoWrap;t.overflowMode=TextOverflowModes.Ellipsis;}
        static void Place(RectTransform t,Vector2 anchor,Vector2 position,Vector2 size,Vector2 pivot){t.anchorMin=t.anchorMax=anchor;t.pivot=pivot;t.sizeDelta=size;t.anchoredPosition=position;t.localScale=Vector3.one;t.localRotation=Quaternion.identity;}
        static void Stretch(RectTransform t,float x=0,float y=0){t.anchorMin=Vector2.zero;t.anchorMax=Vector2.one;t.pivot=Center;t.offsetMin=new Vector2(x,y);t.offsetMax=new Vector2(-x,-y);t.localScale=Vector3.one;}
    }
}
