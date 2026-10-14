using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;

// ÁREA "EXCLUIR" DENTRO DO SLOT. NÃO É UM SELECTABLE: O CLIQUE NÃO TIRA A SELEÇÃO DO SLOT
// E, POR SER O HANDLER DE CLIQUE MAIS PRÓXIMO, NÃO DISPARA O "CARREGAR" DO BOTÃO DO SLOT
public class UI_Save_Slot_Delete_Button : MonoBehaviour, IPointerClickHandler, IPointerEnterHandler, IPointerExitHandler
{
    [SerializeField] UI_Character_Save_Slot saveSlot;
    [SerializeField] TextMeshProUGUI label;

    static readonly Color Normal = new Color(.69f, .55f, .34f);
    static readonly Color Hover = new Color(.95f, .83f, .60f);

    private void OnDisable()
    {
        if (label != null)
            label.color = Normal;
    }

    public void OnPointerEnter(PointerEventData eventData)
    {
        if (label != null)
            label.color = Hover;
    }

    public void OnPointerExit(PointerEventData eventData)
    {
        if (label != null)
            label.color = Normal;
    }

    public void OnPointerClick(PointerEventData eventData)
    {
        if (eventData.button != PointerEventData.InputButton.Left || saveSlot == null)
            return;

        saveSlot.RequestDelete();
    }
}
