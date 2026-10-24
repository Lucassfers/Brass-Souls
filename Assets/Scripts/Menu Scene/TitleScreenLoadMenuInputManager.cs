using UnityEngine;

public class TitleScreenLoadMenuInputManager : MonoBehaviour
{
    PlayerControls playerControls;

    [Header("Title Screen Inputs")]
    [SerializeField] bool deleteCharacterSlot = false;

    private void Update()
    {
        if (deleteCharacterSlot)
        {
            deleteCharacterSlot = false;
            TittleScreenManager.Instance.AttemptToDeleteCharacterSlot();
        }
    }

    private void OnEnable()
    {
        if (playerControls == null)
        {
            playerControls = new PlayerControls();

            // A ACTION DELETE USA A INTERACTION "TAP", QUE SÓ DISPARA "PERFORMED" SE A TECLA FOR SOLTA EM MENOS DE 0,2 S
            // "STARTED" RESPONDE NO MOMENTO EM QUE A TECLA É PRESSIONADA, MESMO SE ELA FOR SEGURADA
            playerControls.UI.Delete.started += i => deleteCharacterSlot = true;
        }

        playerControls.Enable();
    }

    private void OnDisable()
    {
        playerControls.Disable();
    }
}
