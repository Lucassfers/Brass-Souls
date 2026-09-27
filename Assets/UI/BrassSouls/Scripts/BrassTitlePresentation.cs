using System;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Utilities;
using UnityEngine.UI;

namespace BrassSouls.UI
{
    /// <summary>Presentation and any-button adapter. Reuses all serialized start-button events.</summary>
    public sealed class BrassTitlePresentation : MonoBehaviour
    {
        public Button startButton;
        public CanvasGroup logo;
        public CanvasGroup prompt;
        public CanvasGroup mainMenu;
        IDisposable subscription;
        bool pending;
        float entered;
        void OnEnable()
        {
            entered=Time.unscaledTime;
            subscription=InputSystem.onAnyButtonPress.Call(control =>
            {
                if (startButton && startButton.gameObject.activeInHierarchy && Time.unscaledTime-entered>.3f)
                {
                    BrassButtonVisual.UseNavigationInput(!(control.device is Pointer));
                    pending=true;
                }
            });
        }
        void OnDisable() { subscription?.Dispose(); subscription=null; pending=false; }
        void Update()
        {
            // Run outside InputSystem's event dispatch; Submit may already have opened the menu.
            if(pending)
            {
                pending=false;
                if(startButton && startButton.gameObject.activeInHierarchy && startButton.IsInteractable())
                    startButton.onClick.Invoke();
            }
            if(logo) logo.alpha=Mathf.SmoothStep(0,1,(Time.unscaledTime-entered)/1.2f);
            if(prompt && prompt.gameObject.activeInHierarchy)
                prompt.alpha=.70f+.22f*(.5f+.5f*Mathf.Sin(Time.unscaledTime*1.4f));
            if(mainMenu && mainMenu.gameObject.activeInHierarchy)
            {
                mainMenu.alpha=Mathf.MoveTowards(mainMenu.alpha,1,Time.unscaledDeltaTime/ .25f);
                mainMenu.interactable=mainMenu.blocksRaycasts=mainMenu.alpha>=.99f;
            }
            else if(mainMenu)
            {
                mainMenu.alpha=0;
                mainMenu.interactable=mainMenu.blocksRaycasts=false;
            }
        }
    }
}
