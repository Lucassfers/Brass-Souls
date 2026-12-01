using UnityEngine;
using System.Collections.Generic;

public class PlayerInteractionManager : MonoBehaviour
{
    PlayerManager player;

    private List<Interactable> currentInteractableActions; 

    private void Awake()
    {
        player = GetComponent<PlayerManager>();
    }

    private void Start()
    {
        currentInteractableActions = new List<Interactable>();
    }

    private void FixedUpdate()
    {
        if (!player.IsOwner)
            return;

        if (!PlayerUIManager.instance.menuWindowsIsOpen && !PlayerUIManager.instance.popUpWindowsIsOpen)
            CheckForInteractable();
    }

    private void CheckForInteractable()
    {
        if (currentInteractableActions.Count == 0)
            return;

        if (currentInteractableActions[0] == null)
        {
            currentInteractableActions.RemoveAt(0);
            return;
        }

        if (currentInteractableActions[0] != null)
            PlayerUIManager.instance.playerUIPopUpManager.SendPlayerMessagePopUp(FormatInteractionPrompt(currentInteractableActions[0].interactableText));
    }

    // MOSTRA A TECLA DE INTERAÇÃO (Interact = <Keyboard>/e) EM TODO PROMPT, SEM DUPLICAR SE O TEXTO JÁ TIVER
    private static string FormatInteractionPrompt(string text)
    {
        if (string.IsNullOrWhiteSpace(text))
            return "Interagir (E)";

        if (text.Contains("(E)"))
            return text;

        return text.Trim() + " (E)";
    }

    public void RefreshInteractionList()
    {
        for (int i = currentInteractableActions.Count - 1; i > -1; i--)
        {
            if (currentInteractableActions[i] == null)
            {
                currentInteractableActions.RemoveAt(i);
            }
        }
    }

    public void AddInteractionToList(Interactable interactableObject)
    {
        RefreshInteractionList();

        if (!currentInteractableActions.Contains(interactableObject))
            currentInteractableActions.Add(interactableObject);
    }

    public bool RemoveInteractionFromList(Interactable interactableObject)
    {
        if (currentInteractableActions == null)
            return false;

        bool removed = currentInteractableActions.Remove(interactableObject);

        RefreshInteractionList();

        return removed;
    }

    public void Interact()
    {
        // O E TAMBÉM AVANÇA A LEGENDA: ENQUANTO ELA ROLA, NÃO ACIONA OUTRO INTERAGÍVEL
        if (StoryUI.instance != null && StoryUI.instance.IsPlayingSubtitles)
            return;

        if (currentInteractableActions.Count == 0)
            return;
            
        if (currentInteractableActions[0] != null)
        {
            currentInteractableActions[0].Interact(player);
            RefreshInteractionList();
        }
    }
}
