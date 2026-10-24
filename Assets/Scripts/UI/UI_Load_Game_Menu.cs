using System.Collections.Generic;
using System.IO;
using BrassSouls.UI;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

// APRESENTAÇÃO DA TELA "CARREGAR JOGO": FADES, LISTA, DETALHES, NAVEGAÇÃO E POP UP DE EXCLUSÃO
// CARREGAR E EXCLUIR CONTINUAM NO TittleScreenManager E NO WorldSaveGameManager
public class UI_Load_Game_Menu : MonoBehaviour
{
    [Header("Screen")]
    [SerializeField] CanvasGroup screenGroup;
    [SerializeField] RectTransform layoutRoot;
    [SerializeField] float layoutWidth = 1640;
    [SerializeField] float fadeDuration = 0.2f;

    [Header("Character Slots")]
    [SerializeField] UI_Character_Save_Slot[] characterSlots;
    [SerializeField] ScrollRect scrollRect;
    [SerializeField] Button returnButton;
    [SerializeField] GameObject noCharacterSlotsMessage;
    [SerializeField] GameObject[] characterSlotHints;     // DICAS QUE SÓ FAZEM SENTIDO COM SAVES (CARREGAR, EXCLUIR)

    [Header("Details")]
    [SerializeField] CanvasGroup detailsGroup;
    [SerializeField] TextMeshProUGUI detailsSlotNumber;
    [SerializeField] TextMeshProUGUI detailsCharacterName;
    [SerializeField] TextMeshProUGUI detailsLocation;
    [SerializeField] TextMeshProUGUI detailsTimePlayed;
    [SerializeField] TextMeshProUGUI detailsHealth;
    [SerializeField] TextMeshProUGUI detailsStamina;
    [SerializeField] TextMeshProUGUI detailsVitality;
    [SerializeField] TextMeshProUGUI detailsEndurance;

    [Header("Delete Pop Up")]
    [SerializeField] GameObject deletePopUp;
    [SerializeField] CanvasGroup deletePopUpGroup;
    [SerializeField] TextMeshProUGUI deletePopUpCharacterName;
    [SerializeField] Button deletePopUpCancelButton;

    [Header("Atmosphere")]
    [SerializeField] RectTransform mist;

    [Header("Locations")]
    [Tooltip("Nome exibido para cada build index salvo em sceneIndex. Vazio usa o nome do arquivo da cena.")]
    [SerializeField] string[] locationNames = new string[0];

    readonly List<UI_Character_Save_Slot> visibleSlots = new List<UI_Character_Save_Slot>();
    UI_Character_Save_Slot focusedSlot;
    bool pendingRefresh;
    bool closing;
    bool deletePopUpClosing;
    bool scrolling;
    float scrollTarget;
    float lastScrollPosition;
    Vector2 mistOrigin;
    bool hasMistOrigin;

    public bool IsDeletePopUpOpen => deletePopUp != null && deletePopUp.activeSelf && !deletePopUpClosing;

    private void OnEnable()
    {
        // A LISTA É ATUALIZADA FORA DO OnEnable, POIS ATIVAR/DESATIVAR FILHOS DURANTE A ATIVAÇÃO DO PAI NÃO É PERMITIDO
        pendingRefresh = true;
        closing = false;
        deletePopUpClosing = false;
        scrolling = false;

        if (screenGroup != null)
        {
            screenGroup.alpha = 0;
            screenGroup.interactable = true;
            screenGroup.blocksRaycasts = true;
        }
    }

    private void Update()
    {
        if (pendingRefresh)
            Refresh();

        float fadeStep = Time.unscaledDeltaTime / Mathf.Max(0.01f, fadeDuration);

        if (UpdateScreenFade(fadeStep))
            return;

        UpdateDeletePopUpFade(fadeStep);
        HandleCancelInput();
        KeepSelection();
        UpdateScroll();
        UpdateDetailsFade(fadeStep);
        UpdateMist();
        FitLayout();
    }

    // ABERTURA E FECHAMENTO

    // CHAMADO PELO TittleScreenManager LOGO APÓS ATIVAR O LOAD MENU
    public void SelectFirstEntry()
    {
        Refresh();
        JumpScrollToTop();

        if (visibleSlots.Count > 0)
            Select(visibleSlots[0].gameObject);
        else
            SelectButton(returnButton);
    }

    // CHAMADO PELO BOTÃO "VOLTAR" E PELO ESC: FAZ O FADE E SÓ DEPOIS VOLTA AO MENU PRINCIPAL
    public void Close()
    {
        if (closing || IsDeletePopUpOpen)
            return;

        closing = true;
        screenGroup.interactable = false;
        screenGroup.blocksRaycasts = false;
    }

    private bool UpdateScreenFade(float step)
    {
        screenGroup.alpha = Mathf.MoveTowards(screenGroup.alpha, closing ? 0 : 1, step);

        if (closing && screenGroup.alpha <= 0)
        {
            closing = false;
            TittleScreenManager.Instance.CloseLoadGameMenu();
            return true;
        }

        return closing;
    }

    // LISTA

    public void Refresh()
    {
        pendingRefresh = false;
        visibleSlots.Clear();

        foreach (UI_Character_Save_Slot slot in characterSlots)
        {
            if (slot == null)
                continue;

            // SLOTS SEM ARQUIVO DE SAVE FICAM ESCONDIDOS
            bool hasSave = slot.Refresh(this);

            if (slot.gameObject.activeSelf != hasSave)
                slot.gameObject.SetActive(hasSave);

            if (hasSave)
                visibleSlots.Add(slot);
        }

        bool hasSaves = visibleSlots.Count > 0;

        if (noCharacterSlotsMessage != null)
            noCharacterSlotsMessage.SetActive(!hasSaves);

        foreach (GameObject hint in characterSlotHints)
        {
            if (hint != null)
                hint.SetActive(hasSaves);
        }

        if (!visibleSlots.Contains(focusedSlot))
            focusedSlot = null;

        if (focusedSlot != null)
            ShowDetails(focusedSlot);

        UpdateNavigation();
    }

    private void UpdateNavigation()
    {
        // NAVEGAÇÃO EXPLÍCITA: SLOTS EM COLUNA E O ÚLTIMO DESCE PARA O "VOLTAR"
        for (int i = 0; i < visibleSlots.Count; i++)
        {
            Navigation navigation = new Navigation { mode = Navigation.Mode.Explicit };
            navigation.selectOnUp = i > 0 ? visibleSlots[i - 1].Button : null;
            navigation.selectOnDown = i < visibleSlots.Count - 1 ? visibleSlots[i + 1].Button : returnButton;
            visibleSlots[i].Button.navigation = navigation;
        }

        UpdateReturnNavigation();
    }

    private void UpdateReturnNavigation()
    {
        // DO "VOLTAR", SUBIR VOLTA PARA O ÚLTIMO PERSONAGEM SELECIONADO
        UI_Character_Save_Slot target = focusedSlot;

        if (target == null && visibleSlots.Count > 0)
            target = visibleSlots[visibleSlots.Count - 1];

        returnButton.navigation = new Navigation
        {
            mode = Navigation.Mode.Explicit,
            selectOnUp = target != null ? target.Button : null
        };
    }

    public void SelectSlot(CharacterSlot characterSlot)
    {
        UI_Character_Save_Slot slot = FindVisibleSlot(characterSlot);
        Select(slot != null ? slot.gameObject : DefaultSelection());
    }

    // CHAMADO PELO PRÓPRIO SLOT AO SER SELECIONADO (TECLADO, MOUSE OU CÓDIGO)
    public void OnCharacterSlotSelected(UI_Character_Save_Slot slot)
    {
        if (!visibleSlots.Contains(slot))
            return;

        if (slot != focusedSlot)
        {
            focusedSlot = slot;
            ShowDetails(slot);
            UpdateReturnNavigation();
        }

        // O SCROLL ACOMPANHA O TECLADO; O QUE FOI SELECIONADO PELO MOUSE JÁ ESTÁ À VISTA
        if (!UI_Select_On_Hover.WasJustSelectedByPointer(slot.gameObject))
            ScrollTo((RectTransform)slot.transform);
    }

    private void KeepSelection()
    {
        GameObject selected = EventSystem.current != null ? EventSystem.current.currentSelectedGameObject : null;

        // SE A SELEÇÃO SE PERDER (OBJETO DESATIVADO, CLIQUE FORA), DEVOLVE O FOCO PARA O TECLADO CONTINUAR FUNCIONANDO
        if ((selected == null || !selected.activeInHierarchy) && !closing)
            Select(IsDeletePopUpOpen ? deletePopUpCancelButton.gameObject : DefaultSelection());
    }

    private GameObject DefaultSelection()
    {
        if (focusedSlot != null && focusedSlot.gameObject.activeInHierarchy)
            return focusedSlot.gameObject;

        return visibleSlots.Count > 0 ? visibleSlots[0].gameObject : returnButton.gameObject;
    }

    private UI_Character_Save_Slot FindVisibleSlot(CharacterSlot characterSlot)
    {
        return visibleSlots.Find(slot => slot.characterSlot == characterSlot);
    }

    private static void Select(GameObject target)
    {
        if (target != null && EventSystem.current != null)
            EventSystem.current.SetSelectedGameObject(target);
    }

    // FOCO DEFINIDO PELO MENU (NÃO PELO MOUSE): OS BOTÕES BRASS PASSAM A REALÇAR A SELEÇÃO, NÃO SÓ O HOVER
    private static void SelectButton(Button button)
    {
        BrassButtonVisual.UseNavigationInput(true);
        Select(button.gameObject);
    }

    // SCROLL

    private void JumpScrollToTop()
    {
        if (scrollRect == null)
            return;

        Canvas.ForceUpdateCanvases();
        scrollRect.velocity = Vector2.zero;
        scrollRect.content.anchoredPosition = new Vector2(scrollRect.content.anchoredPosition.x, 0);
        scrolling = false;
    }

    private void ScrollTo(RectTransform target)
    {
        if (scrollRect == null)
            return;

        RectTransform viewport = scrollRect.viewport != null ? scrollRect.viewport : (RectTransform)scrollRect.transform;
        RectTransform content = scrollRect.content;
        Canvas.ForceUpdateCanvases();

        // CALCULA A PARTIR DO DESTINO ATUAL PARA QUE TECLAS REPETIDAS NÃO DEIXEM O ITEM FORA DA TELA
        Bounds bounds = RectTransformUtility.CalculateRelativeRectTransformBounds(viewport, target);
        Rect view = viewport.rect;
        float current = content.anchoredPosition.y;
        float destination = scrolling ? scrollTarget : current;
        float shift = destination - current;

        if (bounds.max.y + shift > view.yMax)
            destination -= bounds.max.y + shift - view.yMax;
        else if (bounds.min.y + shift < view.yMin)
            destination += view.yMin - (bounds.min.y + shift);

        float maxScroll = Mathf.Max(0, content.rect.height - view.height);
        scrollTarget = Mathf.Clamp(destination, 0, maxScroll);
        scrolling = !Mathf.Approximately(scrollTarget, current);
        lastScrollPosition = current;
        scrollRect.velocity = Vector2.zero;
    }

    private void UpdateScroll()
    {
        if (!scrolling || scrollRect == null)
            return;

        RectTransform content = scrollRect.content;
        Vector2 position = content.anchoredPosition;

        // SE O JOGADOR ROLOU COM A RODA DO MOUSE, A ANIMAÇÃO CEDE O CONTROLE
        if (Mathf.Abs(position.y - lastScrollPosition) > 0.5f)
        {
            scrolling = false;
            return;
        }

        position.y = Mathf.Lerp(position.y, scrollTarget, 1 - Mathf.Exp(-16f * Time.unscaledDeltaTime));

        if (Mathf.Abs(position.y - scrollTarget) < 0.5f)
        {
            position.y = scrollTarget;
            scrolling = false;
        }

        content.anchoredPosition = position;
        lastScrollPosition = position.y;
    }

    // DETALHES

    private void ShowDetails(UI_Character_Save_Slot slot)
    {
        CharacterSaveData data = slot.SaveData;
        bool hasData = data != null;

        detailsSlotNumber.text = $"Slot {slot.SlotNumber:00}";
        detailsCharacterName.text = slot.characterName.text;
        detailsLocation.text = slot.location != null ? slot.location.text : "-";
        detailsTimePlayed.text = slot.timedPlayed.text;
        detailsHealth.text = hasData ? data.currentHealth.ToString() : "-";
        detailsStamina.text = hasData ? Mathf.RoundToInt(data.currentStamina).ToString() : "-";
        detailsVitality.text = hasData ? data.vitality.ToString() : "-";
        detailsEndurance.text = hasData ? data.endurance.ToString() : "-";

        // UM LEVE ESMAECIMENTO AO TROCAR DE PERSONAGEM
        detailsGroup.alpha = Mathf.Min(detailsGroup.alpha, 0.35f);
    }

    private void UpdateDetailsFade(float step)
    {
        detailsGroup.alpha = Mathf.MoveTowards(detailsGroup.alpha, focusedSlot != null ? 1 : 0, step);
    }

    public string GetLocationName(int sceneIndex)
    {
        if (locationNames != null && sceneIndex >= 0 && sceneIndex < locationNames.Length && !string.IsNullOrWhiteSpace(locationNames[sceneIndex]))
            return locationNames[sceneIndex];

        string scenePath = SceneUtility.GetScenePathByBuildIndex(sceneIndex);

        if (string.IsNullOrEmpty(scenePath))
            return "Local desconhecido";

        return Path.GetFileNameWithoutExtension(scenePath).Replace("Scene_", string.Empty).Replace('_', ' ');
    }

    // POP UP DE EXCLUSÃO

    public void OpenDeletePopUp(CharacterSlot characterSlot)
    {
        UI_Character_Save_Slot slot = FindVisibleSlot(characterSlot);

        if (closing || IsDeletePopUpOpen || slot == null)
            return;

        deletePopUpCharacterName.text = slot.characterName.text;

        if (!deletePopUp.activeSelf)
            deletePopUpGroup.alpha = 0;

        deletePopUpClosing = false;
        deletePopUpGroup.interactable = true;
        deletePopUpGroup.blocksRaycasts = true;
        deletePopUp.transform.SetAsLastSibling();
        deletePopUp.SetActive(true);

        // O FOCO COMEÇA NO "NÃO" PARA EVITAR EXCLUSÕES ACIDENTAIS
        SelectButton(deletePopUpCancelButton);
    }

    public void CloseDeletePopUp(CharacterSlot slotToSelect)
    {
        if (!IsDeletePopUpOpen)
            return;

        BeginDeletePopUpFadeOut();
        SelectSlot(slotToSelect);
    }

    // DEPOIS DE EXCLUIR: FECHA O POP UP, ATUALIZA A LISTA E SELECIONA O PERSONAGEM MAIS PRÓXIMO
    public void OnCharacterSlotDeleted(CharacterSlot deletedSlot)
    {
        int deletedIndex = visibleSlots.FindIndex(slot => slot.characterSlot == deletedSlot);

        BeginDeletePopUpFadeOut();
        Refresh();

        if (visibleSlots.Count == 0)
            SelectButton(returnButton);
        else
            Select(visibleSlots[Mathf.Clamp(deletedIndex, 0, visibleSlots.Count - 1)].gameObject);
    }

    private void BeginDeletePopUpFadeOut()
    {
        deletePopUpClosing = true;
        deletePopUpGroup.interactable = false;
        deletePopUpGroup.blocksRaycasts = false;
    }

    private void UpdateDeletePopUpFade(float step)
    {
        if (!deletePopUp.activeSelf)
            return;

        deletePopUpGroup.alpha = Mathf.MoveTowards(deletePopUpGroup.alpha, deletePopUpClosing ? 0 : 1, step);

        if (deletePopUpClosing && deletePopUpGroup.alpha <= 0)
        {
            deletePopUpClosing = false;
            deletePopUp.SetActive(false);
        }
    }

    // INPUT

    private void HandleCancelInput()
    {
        // USA A ACTION "CANCEL" PADRÃO DA UI (ESC), SEM DEPENDER DOS INPUTS DE GAMEPLAY
        InputSystemUIInputModule module = EventSystem.current != null ? EventSystem.current.currentInputModule as InputSystemUIInputModule : null;
        InputActionReference cancel = module != null ? module.cancel : null;

        if (cancel == null || cancel.action == null || !cancel.action.WasPerformedThisFrame())
            return;

        // O ESC FECHA PRIMEIRO O POP UP; SEM POP UP, VOLTA AO MENU PRINCIPAL
        if (IsDeletePopUpOpen)
            TittleScreenManager.Instance.CloseDeleteCharacterPopUp();
        else
            Close();
    }

    // LAYOUT E ATMOSFERA

    private void FitLayout()
    {
        // EM TELAS MAIS ESTREITAS QUE A REFERÊNCIA (EX.: 4:3), REDUZ O CONJUNTO INTEIRO EM VEZ DE CORTAR
        if (layoutRoot == null)
            return;

        float width = ((RectTransform)transform).rect.width;
        float scale = Mathf.Min(1f, width / layoutWidth);

        if (!Mathf.Approximately(layoutRoot.localScale.x, scale))
            layoutRoot.localScale = new Vector3(scale, scale, 1);
    }

    private void UpdateMist()
    {
        if (mist == null)
            return;

        if (!hasMistOrigin)
        {
            mistOrigin = mist.anchoredPosition;
            hasMistOrigin = true;
        }

        float time = Time.unscaledTime;
        mist.anchoredPosition = mistOrigin + new Vector2(Mathf.Sin(time * 0.045f) * 90f, Mathf.Sin(time * 0.07f) * 14f);
    }
}
