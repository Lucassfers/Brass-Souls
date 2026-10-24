using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace BrassSouls.UI
{
    /// <summary>Presentation only. Selecting a slot never equips or consumes an item.</summary>
    public sealed class BrassQuickSlotView : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler, ISelectHandler, IDeselectHandler
    {
        public BrassHudTheme theme;
        public Image icon;
        public Graphic frame;
        public Graphic frameMirror;
        // Kept for migrating older prefabs. Empty slots no longer display category artwork.
        [HideInInspector] public Graphic emptySigil;
        public RectTransform contentArea;
        public CanvasGroup selection;
        public TMP_Text cycleLabel;
        [SerializeField] bool selected;
        [SerializeField] bool occupied;
        bool focused;
        float emphasis;
        int cycleIndex = -1, cycleCount;
        public bool IsSelected => selected;
        public bool IsOccupied => occupied;

        void OnEnable() { emphasis = selected ? 1 : 0; Draw(); }
        void OnDisable() { focused = false; }

        public void SetItem(Sprite sprite, bool hasItem)
        {
            occupied = hasItem;
            if (icon)
            {
                icon.sprite = sprite;
                icon.enabled = hasItem && sprite != null;
                icon.gameObject.SetActive(true);
                icon.preserveAspect = true;
                FitIcon();
            }
            RefreshCycle();
            Draw();
        }

        public void SetSelected(bool value)
        {
            selected = value;
            if (!Application.isPlaying) emphasis = value ? 1 : 0;
            Draw();
        }
        public void SetFocused(bool value) { focused = value; Draw(); }

        // No key prompts are invented: these marks show the position in the real equipment array.
        public void SetCycle(int index, int count)
        {
            cycleIndex = index;
            cycleCount = count;
            RefreshCycle();
        }

        void RefreshCycle()
        {
            if (!cycleLabel) return;
            cycleLabel.text = occupied && cycleIndex >= 0 && cycleCount > 1 ? (cycleIndex + 1) + " / " + cycleCount : string.Empty;
        }

        void Update()
        {
            float target = selected ? 1 : focused ? .5f : 0;
            float next = Mathf.MoveTowards(emphasis, target, Time.unscaledDeltaTime * 7);
            if (Mathf.Approximately(next, emphasis)) return;
            emphasis = next;
            Draw();
        }

        void Draw()
        {
            if (!theme) return;
            if (selection) selection.alpha = emphasis;
            Color frameTint = theme.slotFrameTint;
            if (frame) frame.color = frameTint;
            if (frameMirror) frameMirror.color = frameTint;
            if (emptySigil) emptySigil.gameObject.SetActive(false);
        }

        void OnRectTransformDimensionsChange() => FitIcon();

        void FitIcon()
        {
            if (theme && theme.artwork && contentArea)
                theme.artwork.FitIcon(icon, contentArea.rect.size);
        }

        public void OnPointerEnter(PointerEventData e) => SetFocused(true);
        public void OnPointerExit(PointerEventData e) => SetFocused(false);
        public void OnSelect(BaseEventData e) => SetFocused(true);
        public void OnDeselect(BaseEventData e) => SetFocused(false);
    }
}
