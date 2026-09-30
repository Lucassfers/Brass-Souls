using UnityEngine;

namespace BrassSouls.UI
{
    /// <summary>Keep HUD corners inside the device's safe area without changing the full-screen death overlay.</summary>
    [RequireComponent(typeof(RectTransform))]
    public sealed class BrassHudSafeArea : MonoBehaviour
    {
        Rect previous;
        Vector2Int resolution;
        RectTransform target;
        void OnEnable() { target = (RectTransform)transform; Apply(); }
        void Update()
        {
            if (previous != Screen.safeArea || resolution.x != Screen.width || resolution.y != Screen.height) Apply();
        }
        void Apply()
        {
            if (Screen.width <= 0 || Screen.height <= 0) return;
            previous = Screen.safeArea;
            resolution = new Vector2Int(Screen.width, Screen.height);
            target.anchorMin = new Vector2(previous.xMin / Screen.width, previous.yMin / Screen.height);
            target.anchorMax = new Vector2(previous.xMax / Screen.width, previous.yMax / Screen.height);
            target.offsetMin = target.offsetMax = Vector2.zero;
        }
    }
}
