using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.UI;

namespace BrassSouls.UI
{
    [RequireComponent(typeof(Button))]
    public sealed class BrassButtonVisual : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler,
        IPointerDownHandler, IPointerUpHandler, IPointerClickHandler, ISelectHandler, IDeselectHandler, ISubmitHandler
    {
        public TMP_Text label;
        public CanvasGroup selection;
        public RectTransform lettering;
        public BrassUIPalette palette;
        Button button;
        bool hovered, selected, pressed;
        float emphasis, submitUntil;
        Vector2 origin;
        static bool navigationInput;
        static int inputFrame = -1;
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        static void ResetInputMode() { navigationInput=false; inputFrame=-1; }

        internal static void UseNavigationInput(bool value) { navigationInput=value; }

        static void UpdateInputMode()
        {
            // Read the existing UI actions once for all buttons, without changing selection or bindings.
            if(inputFrame==Time.frameCount) return;
            inputFrame=Time.frameCount;
            var module=EventSystem.current ? EventSystem.current.currentInputModule as InputSystemUIInputModule : null;
            if(!module) return;
            if(Performed(module.move) || Performed(module.submit) || Performed(module.cancel))
                navigationInput=true;
            if(Performed(module.point) || Performed(module.leftClick) || Performed(module.rightClick)
                || Performed(module.middleClick) || Performed(module.scrollWheel))
                navigationInput=false;
        }

        static bool Performed(InputActionReference action) => action && action.action!=null && action.action.WasPerformedThisFrame();
        void Awake() { button=GetComponent<Button>(); if(lettering) origin=lettering.anchoredPosition; }
        void OnEnable() { selected=EventSystem.current && EventSystem.current.currentSelectedGameObject==gameObject; }
        void OnDisable() { hovered=pressed=selected=false; emphasis=0; if(selection) selection.alpha=0; if(lettering) lettering.anchoredPosition=origin; }
        void Update()
        {
            UpdateInputMode();
            bool usable=button.IsInteractable();
            float next=usable && (navigationInput ? selected : hovered) ? 1 : 0;
            emphasis=Mathf.MoveTowards(emphasis,next,Time.unscaledDeltaTime/ .16f);
            bool down=usable && (pressed || Time.unscaledTime<submitUntil);
            if(label && palette)
            {
                Color c=usable ? Color.Lerp(palette.textIdle,palette.highlight,emphasis) : palette.textDisabled;
                if(down) c=Color.Lerp(palette.highlight,Color.white,.35f);
                if(label.color!=c) label.color=c;
            }
            if(selection) selection.alpha=emphasis*(down?.55f:1);
            if(lettering) lettering.anchoredPosition=origin+Vector2.right*(emphasis*4+(down?2:0));
        }
        public void OnPointerEnter(PointerEventData e) { hovered=true; if(button.IsInteractable()) AudioDoJogo.TocarUI(AudioDoJogo.SomDeUI.Navegar); }
        public void OnPointerExit(PointerEventData e) { hovered=pressed=false; }
        public void OnPointerDown(PointerEventData e) { if(e.button==PointerEventData.InputButton.Left) pressed=true; }
        public void OnPointerUp(PointerEventData e) { pressed=false; }
        public void OnPointerClick(PointerEventData e) { if(e.button==PointerEventData.InputButton.Left && button.IsInteractable()) AudioDoJogo.TocarUI(AudioDoJogo.SomDeUI.Confirmar); }
        public void OnSelect(BaseEventData e) { selected=true; if(navigationInput) AudioDoJogo.TocarUI(AudioDoJogo.SomDeUI.Navegar); }
        public void OnDeselect(BaseEventData e) { selected=false; }
        public void OnSubmit(BaseEventData e) { navigationInput=true; submitUntil=Time.unscaledTime+.12f; AudioDoJogo.TocarUI(AudioDoJogo.SomDeUI.Confirmar); }
    }
}
