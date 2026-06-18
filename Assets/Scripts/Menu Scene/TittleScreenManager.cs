using UnityEngine;
using Unity.Netcode;
using UnityEngine.UI;

public class TittleScreenManager : MonoBehaviour
{
    [Header("Menus")]
    [SerializeField] GameObject tittleScreenMainMenu;
    [SerializeField] GameObject tittleScreenLoadMenu;

    [Header("Buttons")]
    [SerializeField] Button loadMenuReturnButton;
    [SerializeField] Button mainMenuLoadGameButton;

    public void StartNetworkAsHost()
    {
        NetworkManager.Singleton.StartHost();
    }

    public void StartNewGame()
    {
        WorldSaveGameManager.instance.CreateNewGame();
        StartCoroutine(WorldSaveGameManager.instance.LoadWorldScene());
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
}

