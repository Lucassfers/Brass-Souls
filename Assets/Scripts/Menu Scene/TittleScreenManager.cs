using UnityEngine;
using Unity.Netcode;
using UnityEngine.UI;
using TMPro;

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

    [Header("Load Menu")]
    [SerializeField] UI_Load_Game_Menu loadGameMenu;

    [Header("Alternar Mapa")]
    [SerializeField] TMP_Text worldSceneToggleText;

    [Header("Character Slots")]
    public CharacterSlot currentSelectedSlot = CharacterSlot.NO_SLOT;

    [Header("Title Screen Inputs")]
    [SerializeField] bool deleteCharacterSlot = false;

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

    private void Start()
    {
        UpdateWorldSceneToggleText();
    }

    // BOTÃO DO MENU QUE ALTERNA ENTRE O MAPA DE TESTES E O MAPA NOVO
    public void ToggleWorldScene()
    {
        WorldSaveGameManager.instance.ToggleWorldScene();
        UpdateWorldSceneToggleText();
    }

    private void UpdateWorldSceneToggleText()
    {
        if (worldSceneToggleText == null || WorldSaveGameManager.instance == null)
            return;

        worldSceneToggleText.text = WorldSaveGameManager.instance.IsUsingNewWorldScene() ? "Mapa: Novo" : "Mapa: Testes";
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

        // SELECIONA O PRIMEIRO PERSONAGEM SALVO, OU O BOTÃO DE RETORNO SE NÃO HOUVER NENHUM
        loadGameMenu.SelectFirstEntry();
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

    // CHARACTER SLOTS

    public void SelectCharacterSlot(CharacterSlot characterSlot)
    {
        currentSelectedSlot = characterSlot;
    }

    public void SelectNoSlot()
    {
        currentSelectedSlot = CharacterSlot.NO_SLOT;
    }

    public void AttemptToDeleteCharacterSlot()
    {
        // ABRE A CONFIRMAÇÃO COM O FOCO NO "NÃO"
        if (currentSelectedSlot != CharacterSlot.NO_SLOT)
        {
            loadGameMenu.OpenDeletePopUp(currentSelectedSlot);
        }
    }

    public void DeleteCharacterSlot()
    {
        CharacterSlot deletedSlot = currentSelectedSlot;

        if (deletedSlot == CharacterSlot.NO_SLOT)
        {
            CloseDeleteCharacterPopUp();
            return;
        }

        WorldSaveGameManager.instance.DeleteGame(deletedSlot);

        // ATUALIZA A LISTA SEM SAIR DO LOAD MENU E SELECIONA O PERSONAGEM MAIS PRÓXIMO
        loadGameMenu.OnCharacterSlotDeleted(deletedSlot);
    }

    public void CloseDeleteCharacterPopUp()
    {
        // DEVOLVE O FOCO AO PERSONAGEM QUE ESTAVA SELECIONADO
        loadGameMenu.CloseDeletePopUp(currentSelectedSlot);
    }
}

