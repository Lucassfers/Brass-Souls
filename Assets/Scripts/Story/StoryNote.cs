using System.Collections;
using UnityEngine;

public class StoryNote : Interactable
{
    [SerializeField] StoryLine[] lines;
    [SerializeField] GameObject marker;
    [SerializeField] bool repeatable;

    void Reset()
    {
        interactableText = "Examinar";
        hostOnlyInteractable = false;
    }

    public override void Interact(PlayerManager player)
    {
        if (!player.IsOwner) return;
        base.Interact(player);
        StoryUI ui = StoryUI.instance;
        if (ui) ui.PlaySubtitles(lines);
        if (!repeatable)
        {
            if (marker) marker.SetActive(false);
        }
        else StartCoroutine(ReenableAfterSubtitles(ui));
    }

    IEnumerator ReenableAfterSubtitles(StoryUI ui)
    {
        while (ui && ui.IsPlayingSubtitles) yield return null;
        if (interactableCollider) interactableCollider.enabled = true;
    }
}
