using UnityEngine;
using Unity.Netcode;
using UnityEngine.UI;

public class TittleScreenManager : MonoBehaviour
{
    public static TittleScreenManager Instance;
    [Header("Menus")]
    [SerializeField] GameObject tittleScreenMainMenu;
    [SerializeField] GameObject tittleScreenLoadMenu;

    [Header("Buttons")]
    [SerializeField] Button loadMenuReturnButton;
    [SerializeField] Button mainMenuLoadGameButton;
    [SerializeField] Button mainMenuNewGameButton;

    [Header("Pop Ups")]
    [SerializeField] GameObject noCharacterSlotsPopUp;
    [SerializeField] Button noCharacterSlotsOkayButton;

    private void Awake()
    {
        if (Instance == null)
        {
            Instance = this;
        }
        else
        {
            Destroy(gameObject);
        }
    }

    public void StartNetworkAsHost()
    {
        NetworkManager.Singleton.StartHost();
    }

    public void StartNewGame()
    {
        WorldSaveGameManager.instance.AttemptToCreateNewGame();
    }

    public void OpenLoadGameMenu()
    {
        // FECHA O MENU PRINCIPAL
        tittleScreenMainMenu.SetActive(false);

        // ABRE O MENU DE CARREGAMENTO
        tittleScreenLoadMenu.SetActive(true);

        // SELECIONA O BOTÃO DE RETORNO PRIMEIRO
        loadMenuReturnButton.Select();
    }

    public void CloseLoadGameMenu()
    {
        // ABRE O MENU DE CARREGAMENTO
        tittleScreenLoadMenu.SetActive(false);
        
        // FECHA O MENU PRINCIPAL
        tittleScreenMainMenu.SetActive(true);

        // SELECIONA O BOTÃO DE RETORNO
        mainMenuLoadGameButton.Select();
    }

    public void DisplayNoFreeCharacterSlotsPopUp()
    {
        noCharacterSlotsPopUp.SetActive(true);
        noCharacterSlotsOkayButton.Select();
    }

    public void CloseNoFreeCharacterSlotsPopUp()
    {
        noCharacterSlotsPopUp.SetActive(false);
        mainMenuNewGameButton.Select();
    }
}

