using System;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using TMPro;

public class UI_Character_Save_Slot : MonoBehaviour, ISelectHandler
{
    SaveFileDataWriter saveFileWriter;
    UI_Load_Game_Menu menu;
    Button button;
    float emphasis;
    float appliedEmphasis = -1;

    [Header("Game Slot")]
    public CharacterSlot characterSlot;

    [Header("Character Info")]
    public TextMeshProUGUI characterName;
    public TextMeshProUGUI timedPlayed;
    public TextMeshProUGUI location;
    public TextMeshProUGUI attributes;

    [Header("Selection")]
    [SerializeField] Graphic background;
    [SerializeField] Graphic frame;
    [SerializeField] CanvasGroup selectionGroup;    // MARCADOR, BRILHO E "EXCLUIR"
    [SerializeField] float transitionDuration = 0.15f;

    // CORES DO SLOT: NÃO SELECIONADO -> SELECIONADO
    static readonly Color IdleName = new Color(.64f, .61f, .54f);
    static readonly Color SelectedName = new Color(.94f, .90f, .80f);
    static readonly Color IdleDetail = new Color(.50f, .48f, .42f);
    static readonly Color SelectedDetail = new Color(.85f, .80f, .71f);
    static readonly Color IdleBackground = new Color(.035f, .032f, .027f, .55f);
    static readonly Color SelectedBackground = new Color(.078f, .066f, .048f, .92f);
    static readonly Color IdleFrame = new Color(.69f, .55f, .34f, .14f);
    static readonly Color SelectedFrame = new Color(.69f, .55f, .34f, 1f);

    public bool HasSave { get; private set; }
    public CharacterSaveData SaveData { get; private set; }
    public Button Button => button != null ? button : button = GetComponent<Button>();
    public int SlotNumber => (int)characterSlot + 1;

    // CHAMADO PELO MENU DE CARREGAMENTO. RETORNA FALSE SE NÃO EXISTIR SAVE NESTE SLOT
    public bool Refresh(UI_Load_Game_Menu loadGameMenu)
    {
        menu = loadGameMenu;

        if (saveFileWriter == null)
            saveFileWriter = new SaveFileDataWriter();

        saveFileWriter.saveDataDirectoryPath = Application.persistentDataPath;
        saveFileWriter.saveFileName = WorldSaveGameManager.instance.DecideCharacterFileNameBasedOnCharacterSlotBeingUsed(characterSlot);

        // CHECA SE O ARQUIVO EXISTE, SE EXISTIR LÊ AS INFORMAÇÕES DO SLOT PARA EXIBIR
        HasSave = saveFileWriter.CheckToSeeIfFileExists();
        SaveData = HasSave ? saveFileWriter.LoadSaveFile() : null;

        if (!HasSave)
            return false;

        bool hasData = SaveData != null;
        characterName.text = hasData ? SaveData.characterName : "Personagem";
        timedPlayed.text = FormatTimePlayed(hasData ? SaveData.secondsPlayed : 0);

        if (location != null)
            location.text = hasData ? menu.GetLocationName(SaveData.sceneIndex) : "-";

        if (attributes != null)
            attributes.text = hasData ? $"Vitalidade {SaveData.vitality}   ·   Resistência {SaveData.endurance}" : string.Empty;

        return true;
    }

    public static string FormatTimePlayed(float seconds)
    {
        TimeSpan time = TimeSpan.FromSeconds(Mathf.Max(0, seconds));
        return $"{(int)time.TotalHours:00}:{time.Minutes:00}:{time.Seconds:00}";
    }

    private void Update()
    {
        EventSystem eventSystem = EventSystem.current;
        bool selected = eventSystem != null && eventSystem.currentSelectedGameObject == gameObject;

        // TRANSIÇÃO EM TEMPO NÃO ESCALADO, FUNCIONA MESMO COM O JOGO PAUSADO
        emphasis = Mathf.MoveTowards(emphasis, selected ? 1 : 0, Time.unscaledDeltaTime / Mathf.Max(0.01f, transitionDuration));
        ApplyEmphasis();
    }

    private void OnDisable()
    {
        emphasis = 0;
        ApplyEmphasis();
    }

    private void ApplyEmphasis()
    {
        if (Mathf.Approximately(appliedEmphasis, emphasis))
            return;

        appliedEmphasis = emphasis;
        float t = Mathf.SmoothStep(0, 1, emphasis);
        Color detail = Color.Lerp(IdleDetail, SelectedDetail, t);

        if (characterName != null) characterName.color = Color.Lerp(IdleName, SelectedName, t);
        if (timedPlayed != null) timedPlayed.color = detail;
        if (location != null) location.color = detail;
        if (attributes != null) attributes.color = detail;
        if (background != null) background.color = Color.Lerp(IdleBackground, SelectedBackground, t);
        if (frame != null) frame.color = Color.Lerp(IdleFrame, SelectedFrame, t);
        if (selectionGroup != null) selectionGroup.alpha = t;
    }

    public void LoadGameFromCharacterSlot()
    {
        WorldSaveGameManager.instance.currentCharacterSlotBeingUsed = characterSlot;
        WorldSaveGameManager.instance.LoadGame();
    }

    public void SelectCurrentSlot()
    {
        TittleScreenManager.Instance.SelectCharacterSlot(characterSlot);
    }

    // AVISA O MENU NA HORA DA SELEÇÃO (DETALHES, SCROLL E RETORNO DO "VOLTAR")
    public void OnSelect(BaseEventData eventData)
    {
        if (menu != null)
            menu.OnCharacterSlotSelected(this);
    }

    // CHAMADO PELO "EXCLUIR" DO SLOT: GARANTE QUE ESTE SLOT ESTÁ SELECIONADO E PEDE A CONFIRMAÇÃO
    public void RequestDelete()
    {
        EventSystem eventSystem = EventSystem.current;

        if (eventSystem != null && eventSystem.currentSelectedGameObject != gameObject)
            eventSystem.SetSelectedGameObject(gameObject);

        TittleScreenManager.Instance.AttemptToDeleteCharacterSlot();
    }
}
