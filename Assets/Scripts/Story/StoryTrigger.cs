using UnityEngine;

[RequireComponent(typeof(BoxCollider))]
public class StoryTrigger : MonoBehaviour
{
    [SerializeField] StoryLine[] lines;
    bool played;

    void Reset()
    {
        GetComponent<BoxCollider>().isTrigger = true;
    }

    void OnTriggerEnter(Collider other)
    {
        if (played) return;
        PlayerManager player = other.GetComponentInParent<PlayerManager>();
        if (!player || !player.IsOwner || !StoryUI.instance) return;
        played = true;
        StoryUI.instance.PlaySubtitles(lines);
    }
}
