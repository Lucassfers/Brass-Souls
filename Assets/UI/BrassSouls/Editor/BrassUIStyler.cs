using System;
using System.Linq;
using System.Text;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace BrassSouls.UI.Editor
{
    /// <summary>Repeatable, explicit editor styling; never runs on import or at runtime.</summary>
    public static class BrassUIStyler
    {
        const string HudPath="Assets/Prefabs/World Managers/Player UI Manager.prefab";
        const string SlotPath="Assets/Prefabs/Save Slot (0).prefab";
        static readonly Color Brass=new Color(.52f,.39f,.22f,1);
        static readonly Color Ivory=new Color(.76f,.72f,.62f,1);
        static readonly Color Coal=new Color(.016f,.019f,.020f,1);
        static readonly Vector2 Center=new Vector2(.5f,.5f);

        [MenuItem("Tools/Brass Souls/UI/Apply HUD skin")]
        public static void ApplyHud()
        {
            RequireEditMode();
            var root=PrefabUtility.LoadPrefabContents(HudPath);
            try { StyleHud(root); PrefabUtility.SaveAsPrefabAsset(root,HudPath); }
            finally { PrefabUtility.UnloadPrefabContents(root); }
            foreach(var hud in UnityEngine.Object.FindObjectsByType<PlayerUIManager>(FindObjectsInactive.Include,FindObjectsSortMode.None))
            {
                StyleHud(hud.gameObject);
                PrefabUtility.RecordPrefabInstancePropertyModifications(hud);
                EditorSceneManager.MarkSceneDirty(hud.gameObject.scene);
            }
            AssetDatabase.SaveAssets();
        }

        static void StyleHud(GameObject root)
        {
            Scaler(root.GetComponent<CanvasScaler>());
            var hud=Find(root.transform,"HUD Manager"); Stretch(hud);
            Add<CanvasGroup>(hud.gameObject);
            Add<BrassHudVisibility>(hud.gameObject);
            var bars=Find(root.transform,"Status Bars");
            var layout=bars.GetComponent<VerticalLayoutGroup>(); if(layout) layout.enabled=false;
            Place(bars,new Vector2(0,1),new Vector2(54,-52),new Vector2(450,86),new Vector2(0,1));
            StyleBar(Find(bars,"Health Bar"),true);
            StyleBar(Find(bars,"Stamina Bar"),false);
            foreach(var text in root.GetComponentsInChildren<TMP_Text>(true))
            {
                Text(text,52,9,TextAlignmentOptions.Center);
                text.color=text.name.Contains("Background")?new Color(.35f,.15f,.1f,.17f):new Color(.66f,.35f,.22f);
                Stretch(text.rectTransform);
            }
            var death=Find(root.transform,"You Died Pop Up");
            death.anchorMin=new Vector2(0,.5f); death.anchorMax=new Vector2(1,.5f);
            death.sizeDelta=new Vector2(0,180); death.anchoredPosition=Vector2.zero;
            var back=death.GetComponentInChildren<Image>(true);
            if(back){Stretch(back.rectTransform); back.sprite=null; back.color=new Color(.008f,.009f,.011f,.88f);back.raycastTarget=false;}
        }

        static void StyleBar(RectTransform bar,bool hp)
        {
            Place(bar,new Vector2(0,1),new Vector2(36,hp?-4:-40),new Vector2(hp?392:308,hp?23:19),new Vector2(0,1));
            var stat=new SerializedObject(bar.GetComponent<UI_StatBar>());
            stat.FindProperty("scaleBarLengthWithStats").boolValue=false;
            stat.ApplyModifiedPropertiesWithoutUndo();
            var slider=bar.GetComponent<Slider>();
            slider.interactable=false;
            slider.navigation=new Navigation { mode=Navigation.Mode.None };
            slider.transition=Selectable.Transition.None;
            var background=bar.Find("Background").GetComponent<Image>();
            Stretch(background.rectTransform,4,3); background.sprite=null; background.color=new Color(.025f,.024f,.022f,1); background.raycastTarget=false;
            var area=bar.Find("Fill Area") as RectTransform; Stretch(area,8,5);
            var fill=slider.fillRect.GetComponent<Image>();
            fill.sprite=null; fill.type=Image.Type.Simple; fill.color=hp?new Color(.49f,.14f,.18f):new Color(.30f,.41f,.23f);
            fill.raycastTarget=false;
            fill.rectTransform.offsetMin=Vector2.zero; fill.rectTransform.offsetMax=Vector2.zero;
            Add<BrassFillShading>(fill.gameObject);
            if(slider.handleRect) slider.handleRect.gameObject.SetActive(false);
            var handleArea=bar.Find("Handle Slide Area"); if(handleArea) handleArea.gameObject.SetActive(false);
            var frame=Metal(bar,"BS Forged Frame",hp?BrassGraphic.Shape.Reservoir:BrassGraphic.Shape.EnergyRail,Brass);
            Stretch(frame.rectTransform); frame.transform.SetAsLastSibling();
            var emblem=Metal(bar,"BS Vital Mechanism",hp?BrassGraphic.Shape.Vitality:BrassGraphic.Shape.Flywheel,Brass);
            Place(emblem.rectTransform,new Vector2(0,.5f),new Vector2(-22,0),new Vector2(hp?30:24,hp?30:24),Center);
            var presentation=Add<BrassStatPresentation>(bar.gameObject); presentation.health=hp; presentation.emblem=emblem;
            if(hp)
            {
                var trail=CreateImage(area,"BS Recent Damage",new Color(.56f,.36f,.19f,.7f));
                Stretch(trail.rectTransform); trail.transform.SetAsFirstSibling();
                presentation.damageTrail=trail.rectTransform;
            }
            var highlight=CreateImage(fill.transform,"BS Reservoir Glint",new Color(1,.8f,.55f,.17f));
            highlight.rectTransform.anchorMin=new Vector2(0,1); highlight.rectTransform.anchorMax=Vector2.one;
            highlight.rectTransform.pivot=new Vector2(.5f,1); highlight.rectTransform.sizeDelta=new Vector2(0,1);
            highlight.rectTransform.anchoredPosition=Vector2.zero;
            foreach(var graphic in bar.GetComponentsInChildren<Graphic>(true)) graphic.raycastTarget=false;
            EditorUtility.SetDirty(bar.gameObject);
        }

        [MenuItem("Tools/Brass Souls/UI/Apply title and menu skin")]
        public static void ApplyMenu()
        {
            RequireEditMode();
            var manager=UnityEngine.Object.FindFirstObjectByType<TittleScreenManager>();
            if(!manager) throw new InvalidOperationException("Open Scene_Main_Menu_01 first.");
            var root=manager.transform;
            SaveAudit(root);
            Scaler(root.GetComponent<CanvasScaler>());
            var background=Find(root,"Title Screen Background");
            background.GetComponent<Image>().color=Coal;
            var atmosphere=Metal(background,"BS Furnace Atmosphere",BrassGraphic.Shape.Atmosphere,Color.white);
            Stretch(atmosphere.rectTransform); atmosphere.transform.SetAsFirstSibling();
            var logo=Find(root,"Title Screen Banner");
            Place(logo,Center,new Vector2(0,145),new Vector2(780,520),Center);
            var logoImage=logo.GetComponent<Image>(); logoImage.preserveAspect=true; logoImage.color=new Color(.83f,.80f,.73f,1); logoImage.raycastTarget=false;
            var divider=Metal(background,"BS Title Divider",BrassGraphic.Shape.Rule,Brass);
            Place(divider.rectTransform,Center,new Vector2(0,-132),new Vector2(510,10),Center);
            var footer=Metal(background,"BS Lower Rule",BrassGraphic.Shape.Rule,new Color(.30f,.25f,.17f));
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
                StyleButton(button,27); index++;
            }
            var titlePresentation=Add<BrassTitlePresentation>(root.gameObject);
            titlePresentation.startButton=press;
            titlePresentation.logo=Add<CanvasGroup>(logo.gameObject);
            titlePresentation.prompt=Add<CanvasGroup>(press.gameObject);
            titlePresentation.mainMenu=Add<CanvasGroup>(menu.gameObject);
            titlePresentation.mainMenu.alpha=1;
            StyleLoadMenu(Find(root,"Title Screen Load Menu"));
            StylePopup(Find(root,"No Character Slots Pop Up"));
            StylePopup(Find(root,"Delete Character Slot Pop Up"));
            var input=UnityEngine.Object.FindFirstObjectByType<UnityEngine.InputSystem.UI.InputSystemUIInputModule>();
            if(input) input.deselectOnBackgroundClick=false;
            EditorSceneManager.MarkSceneDirty(manager.gameObject.scene);
            EditorSceneManager.SaveScene(manager.gameObject.scene);
            var slot=PrefabUtility.LoadPrefabContents(SlotPath);
            try { StyleSlot(slot.transform); PrefabUtility.SaveAsPrefabAsset(slot,SlotPath); }
            finally { PrefabUtility.UnloadPrefabContents(slot); }
            AssetDatabase.SaveAssets();
        }

        static void StyleLoadMenu(RectTransform load)
        {
            load.GetComponent<Image>().color=new Color(.012f,.015f,.016f,1);
            var heading=Label(load,"BS Archive Heading","CARREGAR JOGO",30,7);
            Place(heading.rectTransform,new Vector2(.5f,1),new Vector2(0,-105),new Vector2(700,70),Center);
            var rule=Metal(load,"BS Archive Rule",BrassGraphic.Shape.Rule,Brass);
            Place(rule.rectTransform,new Vector2(.5f,1),new Vector2(0,-157),new Vector2(760,8),Center);
            var scroll=load.GetComponentInChildren<ScrollRect>(true);
            Place(scroll.transform as RectTransform,Center,new Vector2(0,-22),new Vector2(820,660),Center);
            var viewport=Find(scroll.transform,"Mask"); Stretch(viewport);
            viewport.GetComponent<Image>().color=Color.clear; Add<RectMask2D>(viewport.gameObject);
            scroll.viewport=viewport;scroll.horizontal=false;
            scroll.verticalScrollbarVisibility=ScrollRect.ScrollbarVisibility.AutoHide;
            var content=scroll.content;
            content.anchorMin=new Vector2(0,1);content.anchorMax=new Vector2(1,1); content.pivot=new Vector2(.5f,1);
            content.anchoredPosition=Vector2.zero; content.sizeDelta=new Vector2(0,0);
            var layout=content.GetComponent<VerticalLayoutGroup>();layout.padding=new RectOffset(24,24,12,12);layout.spacing=12;
            layout.childAlignment=TextAnchor.UpperCenter;layout.childControlHeight=true;layout.childControlWidth=true;
            layout.childForceExpandHeight=false;layout.childForceExpandWidth=true;
            Add<ContentSizeFitter>(content.gameObject).verticalFit=ContentSizeFitter.FitMode.PreferredSize;
            foreach(var button in content.GetComponentsInChildren<Button>(true))
            {
                Add<LayoutElement>(button.gameObject).preferredHeight=76;
                if(button.GetComponent<UI_Character_Save_Slot>()) StyleSlot(button.transform);
                else StyleButton(button,23);
            }
            if(scroll.verticalScrollbar)
            {
                var rail=scroll.verticalScrollbar;
                Place(rail.transform as RectTransform,new Vector2(1,.5f),new Vector2(18,0),new Vector2(3,650),Center);
                rail.GetComponent<Image>().color=new Color(.12f,.11f,.09f);
                var handle=rail.handleRect.GetComponent<Image>();handle.sprite=null;handle.color=Brass;
                var colors=rail.colors;colors.normalColor=Color.white;colors.highlightedColor=new Color(1,.85f,.6f);colors.selectedColor=colors.highlightedColor;rail.colors=colors;
            }
        }
        static void StyleSlot(Transform slot)
        {
            StyleButton(slot.GetComponent<Button>(),24);
            var row=slot.GetComponent<Image>();if(row)row.color=new Color(.035f,.033f,.027f,.8f);
            var frame=Metal(slot,"BS Archive Plate",BrassGraphic.Shape.Panel,new Color(.28f,.23f,.15f));
            Stretch(frame.rectTransform,1,1);frame.transform.SetAsFirstSibling();
            var icon=slot.Find("Save Slot Icon"); if(icon) icon.gameObject.SetActive(false);
            var group=slot.Find("Layout Group") as RectTransform;
            if(group)
            {
                var layout=group.GetComponent<LayoutGroup>();if(layout)layout.enabled=false;
                Stretch(group,26,0);
            }
            foreach(var text in slot.GetComponentsInChildren<TMP_Text>(true))
            {
                Text(text,text.name.Contains("Time")?16:24,text.name.Contains("Time")?2:1,TextAlignmentOptions.Left);
                Place(text.rectTransform,new Vector2(0,.5f),new Vector2(8,text.name.Contains("Time")?-18:13),new Vector2(620,30),new Vector2(0,.5f));
            }
        }
        static void StylePopup(RectTransform popup)
        {
            Stretch(popup);
            var panel=popup.GetComponent<Image>();panel.sprite=null;panel.color=new Color(.005f,.006f,.007f,.86f);panel.raycastTarget=true;
            var surface=CreateImage(popup,"BS Dialog Surface",new Color(.018f,.02f,.021f,1));
            Place(surface.rectTransform,Center,Vector2.zero,new Vector2(800,290),Center);surface.transform.SetAsFirstSibling();
            var border=Metal(popup,"BS Dialog Frame",BrassGraphic.Shape.Panel,Brass);
            Place(border.rectTransform,Center,Vector2.zero,new Vector2(792,282),Center);
            var title=popup.GetComponentsInChildren<TMP_Text>(true).FirstOrDefault(t=>t.transform.parent==popup);
            if(title){Text(title,27,1,TextAlignmentOptions.Center);Place(title.rectTransform,Center,new Vector2(0,48),new Vector2(700,100),Center);}
            var buttons=popup.GetComponentsInChildren<Button>(true);
            foreach(var layout in popup.GetComponentsInChildren<LayoutGroup>(true))layout.enabled=false;
            foreach(var button in buttons)
            {
                if(button.transform.parent!=popup) Stretch(button.transform.parent as RectTransform);
                float x=buttons.Length==1?0:(Array.IndexOf(buttons,button)==0?-180:180);
                Place(button.transform as RectTransform,Center,new Vector2(x,-74),new Vector2(300,64),Center);
                StyleButton(button,24);
                var other=buttons.Length==1?button:buttons[1-Array.IndexOf(buttons,button)];
                button.navigation=new Navigation { mode=Navigation.Mode.Explicit,selectOnUp=other,selectOnDown=other,selectOnLeft=other,selectOnRight=other };
            }
        }
        static void StyleButton(Button button,float size)
        {
            if(!button) return;
            button.transition=Selectable.Transition.None;
            var image=button.GetComponent<Image>(); if(image){image.sprite=null;image.color=Color.clear;image.raycastTarget=true;}
            var text=button.GetComponentInChildren<TMP_Text>(true);
            Text(text,size,3,TextAlignmentOptions.Center);
            if(!button.GetComponent<UI_Character_Save_Slot>()) Stretch(text.rectTransform,18,0);
            var rule=Metal(button.transform,"BS Selection Rule",BrassGraphic.Shape.Rule,new Color(.77f,.55f,.27f));
            rule.rectTransform.anchorMin=new Vector2(0,0);rule.rectTransform.anchorMax=new Vector2(1,0);
            rule.rectTransform.sizeDelta=new Vector2(-50,4);rule.rectTransform.anchoredPosition=new Vector2(0,5);
            var group=Add<CanvasGroup>(rule.gameObject);group.alpha=0;group.blocksRaycasts=false;
            var visual=Add<BrassButtonVisual>(button.gameObject);visual.label=text;visual.lettering=text.rectTransform;visual.selection=group;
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
        static void Text(TMP_Text t,float size,float spacing,TextAlignmentOptions align){t.fontSize=size;t.enableAutoSizing=false;t.characterSpacing=spacing;t.alignment=align;t.color=Ivory;t.fontStyle=FontStyles.Normal;t.raycastTarget=false;t.enableVertexGradient=false;t.margin=Vector4.zero;}
        static void Place(RectTransform t,Vector2 anchor,Vector2 position,Vector2 size,Vector2 pivot){t.anchorMin=t.anchorMax=anchor;t.pivot=pivot;t.sizeDelta=size;t.anchoredPosition=position;t.localScale=Vector3.one;t.localRotation=Quaternion.identity;}
        static void Stretch(RectTransform t,float x=0,float y=0){t.anchorMin=Vector2.zero;t.anchorMax=Vector2.one;t.pivot=Center;t.offsetMin=new Vector2(x,y);t.offsetMax=new Vector2(-x,-y);t.localScale=Vector3.one;}
    }
}
