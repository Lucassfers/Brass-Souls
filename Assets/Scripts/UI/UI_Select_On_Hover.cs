using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

// SELECIONA O ELEMENTO QUANDO O MOUSE SE MOVE SOBRE ELE, ASSIM MOUSE E TECLADO USAM SEMPRE A MESMA SELEÇÃO
[RequireComponent(typeof(Selectable))]
public class UI_Select_On_Hover : MonoBehaviour, IPointerMoveHandler
{
    Selectable selectable;

    static GameObject lastPointerSelection;
    static int lastPointerSelectionFrame = -1;

    private void Awake()
    {
        selectable = GetComponent<Selectable>();
    }

    // O MÓDULO DE UI SÓ ENVIA ESTE EVENTO QUANDO O MOUSE SE MEXE DE VERDADE
    // UMA LISTA ROLANDO SOB UM CURSOR PARADO NÃO TROCA A SELEÇÃO
    public void OnPointerMove(PointerEventData eventData)
    {
        EventSystem eventSystem = EventSystem.current;

        if (eventSystem == null || eventSystem.alreadySelecting || !selectable.IsInteractable())
            return;

        if (eventSystem.currentSelectedGameObject == gameObject)
            return;

        lastPointerSelection = gameObject;
        lastPointerSelectionFrame = Time.frameCount;
        eventSystem.SetSelectedGameObject(gameObject, eventData);
    }

    // USADO PELO MENU PARA NÃO ROLAR A LISTA QUANDO A SELEÇÃO VEIO DO MOUSE (O ITEM JÁ ESTÁ À VISTA)
    public static bool WasJustSelectedByPointer(GameObject target)
    {
        return target != null && target == lastPointerSelection && Time.frameCount - lastPointerSelectionFrame <= 1;
    }
}
