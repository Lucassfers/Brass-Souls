using BrassSouls.UI;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;

// ÁREA "EXCLUIR" DENTRO DO SLOT. NÃO É UM SELECTABLE: O CLIQUE NÃO TIRA A SELEÇÃO DO SLOT
// E, POR SER O HANDLER DE CLIQUE MAIS PRÓXIMO, NÃO DISPARA O "CARREGAR" DO BOTÃO DO SLOT
public class UI_Save_Slot_Delete_Button : MonoBehaviour, IPointerClickHandler, IPointerEnterHandler, IPointerExitHandler
{
    [SerializeField] UI_Character_Save_Slot saveSlot;
    [SerializeField] TextMeshProUGUI label;
    [SerializeField] BrassUIPalette palette;    // METAL EM REPOUSO, DESTAQUE NO HOVER

    private void OnDisable()
    {
        SetHighlighted(false);
    }

    public void OnPointerEnter(PointerEventData eventData)
    {
        SetHighlighted(true);
    }

    public void OnPointerExit(PointerEventData eventData)
    {
        SetHighlighted(false);
    }

    public void OnPointerClick(PointerEventData eventData)
    {
        if (eventData.button != PointerEventData.InputButton.Left || saveSlot == null)
            return;

        saveSlot.RequestDelete();
    }

    private void SetHighlighted(bool highlighted)
    {
        if (label != null && palette != null)
            label.color = highlighted ? palette.highlight : palette.metal;
    }
}
