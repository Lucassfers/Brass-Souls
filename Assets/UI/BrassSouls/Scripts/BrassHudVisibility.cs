using UnityEngine;
using UnityEngine.SceneManagement;

namespace BrassSouls.UI
{
    /// <summary>Keep the persistent HUD alive for network bindings, hide it on the title scene.</summary>
    [RequireComponent(typeof(CanvasGroup))]
    public sealed class BrassHudVisibility : MonoBehaviour
    {
        public string titleScene = "Scene_Main_Menu_01";
        CanvasGroup group;
        void Awake() { group=GetComponent<CanvasGroup>(); }
        void OnEnable() { SceneManager.activeSceneChanged+=SceneChanged; Apply(SceneManager.GetActiveScene()); }
        void OnDisable() { SceneManager.activeSceneChanged-=SceneChanged; }
        void SceneChanged(Scene before,Scene after) { Apply(after); }
        void Apply(Scene scene)
        {
            if(!group) group=GetComponent<CanvasGroup>();
            group.alpha=scene.name==titleScene?0:1;
            group.interactable=false;
            group.blocksRaycasts=false;
        }
    }
}
