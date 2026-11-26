using System;
using TMPro;
using UnityEngine;
using UnityEngine.UI;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

/// <summary>Aplica as preferências gráficas e oferece um painel controlado pelo teclado (F4).</summary>
[DisallowMultipleComponent]
public class GraphicsQualityManager : MonoBehaviour
{
    const string PresetKey = "BrassSouls.Graphics.Preset";
    const string FpsKey = "BrassSouls.Graphics.FpsLimit";
    static readonly string[] Presets = { "Baixo", "Médio", "Alto" };
    static readonly float[] GrassScales = { 0.5f, 0.7f, 1f };
    static readonly string[] FpsLabels = { "VSync", "30", "60", "120", "144", "Sem limite" };
    static readonly int[] FrameRates = { -1, 30, 60, 120, 144, -1 };

    public static GraphicsQualityManager Instance { get; private set; }
    public string CurrentPreset { get; private set; }
    public int CurrentFpsLimit { get; private set; }

    GameObject ownCanvas;
    TMP_Text qualityText;
    TMP_Text fpsText;
    int selectedRow;
#if UNITY_EDITOR
    string originalQualityName;
#endif

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Bootstrap()
    {
        if (Application.isBatchMode || Instance != null) return;
        if (FindAnyObjectByType<GraphicsQualityManager>() != null) return;

        var go = new GameObject("Graphics Quality Manager");
        go.AddComponent<GraphicsQualityManager>();
    }

    void Awake()
    {
        if (Application.isBatchMode)
        {
            enabled = false;
            return;
        }
        if (Instance != null && Instance != this)
        {
            Destroy(gameObject);
            return;
        }

        Instance = this;
        DontDestroyOnLoad(gameObject);
        CurrentPreset = QualitySettings.names[QualitySettings.GetQualityLevel()];
#if UNITY_EDITOR
        // Guarde apenas o nome: os índices mudam conforme a plataforma e o Play Mode.
        originalQualityName = CurrentPreset;
        Application.quitting += RestoreEditorQuality;
#endif
        CurrentFpsLimit = Mathf.Clamp(PlayerPrefs.GetInt(FpsKey, 0), 0, FpsLabels.Length - 1);
        SetPreset(PlayerPrefs.GetString(PresetKey, "Alto"));
        SetFpsLimit(CurrentFpsLimit);
        CreatePanel();
        RefreshText();
        ownCanvas.SetActive(false);
    }

    public void SetPreset(string nome)
    {
        int preset = Array.IndexOf(Presets, nome);
        int quality = Array.IndexOf(QualitySettings.names, nome);
        if (preset < 0 || quality < 0)
        {
            Debug.LogWarning($"Preset gráfico '{nome}' indisponível. A qualidade atual será mantida.", this);
            return;
        }

        QualitySettings.SetQualityLevel(quality, true);
        GrassComputeScript.DrawDistanceScale = GrassScales[preset];
        CurrentPreset = nome;
        // O nível de qualidade redefine o vSync; reaplique o limite depois dele.
        ApplyFpsLimit();
        PlayerPrefs.SetString(PresetKey, nome);
        PlayerPrefs.Save();
        RefreshText();
    }

    /// <summary>Índices: 0 VSync, 1 30, 2 60, 3 120, 4 144, 5 sem limite.</summary>
    public void SetFpsLimit(int indice)
    {
        if (indice < 0 || indice >= FpsLabels.Length)
        {
            Debug.LogWarning($"Índice de limite de FPS inválido: {indice}.", this);
            return;
        }

        CurrentFpsLimit = indice;
        ApplyFpsLimit();
        PlayerPrefs.SetInt(FpsKey, indice);
        PlayerPrefs.Save();
        RefreshText();
    }

    void ApplyFpsLimit()
    {
        QualitySettings.vSyncCount = CurrentFpsLimit == 0 ? 1 : 0;
        Application.targetFrameRate = FrameRates[CurrentFpsLimit];
    }

#if UNITY_EDITOR
    void RestoreEditorQuality()
    {
        int quality = Array.IndexOf(QualitySettings.names, originalQualityName);
        if (quality >= 0) QualitySettings.SetQualityLevel(quality, true);
        else Debug.LogWarning($"Não foi possível restaurar a qualidade '{originalQualityName}' no Editor.", this);
    }
#endif

    void OnDestroy()
    {
        if (Instance != this) return;
#if UNITY_EDITOR
        Application.quitting -= RestoreEditorQuality;
#endif
        Instance = null;
    }

    void Update()
    {
        if (KeyPressed(KeyCode.F4)) ownCanvas.SetActive(!ownCanvas.activeSelf);
        if (!ownCanvas.activeSelf) return;
        if (KeyPressed(KeyCode.Escape))
        {
            ownCanvas.SetActive(false);
            return;
        }

        if (KeyPressed(KeyCode.UpArrow) || KeyPressed(KeyCode.DownArrow))
        {
            selectedRow = 1 - selectedRow;
            RefreshText();
        }

        int direction = (KeyPressed(KeyCode.RightArrow) ? 1 : 0)
                      - (KeyPressed(KeyCode.LeftArrow) ? 1 : 0);
        if (direction == 0) return;
        if (selectedRow == 0)
        {
            int preset = Array.IndexOf(Presets, CurrentPreset);
            SetPreset(Presets[(preset + direction + Presets.Length) % Presets.Length]);
        }
        else SetFpsLimit((CurrentFpsLimit + direction + FpsLabels.Length) % FpsLabels.Length);
    }

    static bool KeyPressed(KeyCode key)
    {
#if ENABLE_INPUT_SYSTEM
        var keyboard = Keyboard.current;
        if (keyboard == null) return false;
        switch (key)
        {
            case KeyCode.F4: return keyboard.f4Key.wasPressedThisFrame;
            case KeyCode.Escape: return keyboard.escapeKey.wasPressedThisFrame;
            case KeyCode.UpArrow: return keyboard.upArrowKey.wasPressedThisFrame;
            case KeyCode.DownArrow: return keyboard.downArrowKey.wasPressedThisFrame;
            case KeyCode.LeftArrow: return keyboard.leftArrowKey.wasPressedThisFrame;
            case KeyCode.RightArrow: return keyboard.rightArrowKey.wasPressedThisFrame;
            default: return false;
        }
#else
        return Input.GetKeyDown(key);
#endif
    }

    void RefreshText()
    {
        if (qualityText == null || fpsText == null) return;
        qualityText.text = $"Qualidade: ◄ {CurrentPreset} ►";
        fpsText.text = $"Limite de FPS: ◄ {FpsLabels[CurrentFpsLimit]} ►";
        var selected = new Color(1f, 0.85f, 0.4f);
        var normal = new Color(0.92f, 0.92f, 0.92f);
        qualityText.color = selectedRow == 0 ? selected : normal;
        fpsText.color = selectedRow == 1 ? selected : normal;
    }

    void CreatePanel()
    {
        ownCanvas = new GameObject("Graphics Canvas", typeof(Canvas), typeof(CanvasScaler));
        ownCanvas.transform.SetParent(transform, false);
        var canvas = ownCanvas.GetComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        canvas.sortingOrder = 1001;
        var scaler = ownCanvas.GetComponent<CanvasScaler>();
        scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1920f, 1080f);
        scaler.matchWidthOrHeight = 0.5f;

        var panel = new GameObject("Painel gráfico", typeof(RectTransform), typeof(Image));
        panel.transform.SetParent(ownCanvas.transform, false);
        var rect = panel.GetComponent<RectTransform>();
        rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0.5f, 0.5f);
        rect.sizeDelta = new Vector2(700f, 320f);
        var background = panel.GetComponent<Image>();
        background.color = new Color(0.03f, 0.04f, 0.06f, 0.9f);
        background.raycastTarget = false;

        CreateText(panel.transform, "Título", "Gráficos", 95f, 34f);
        qualityText = CreateText(panel.transform, "Qualidade", "", 25f, 28f);
        fpsText = CreateText(panel.transform, "Limite de FPS", "", -35f, 28f);
        CreateText(panel.transform, "Rodapé", "↑↓ escolher · ←→ alterar · F4 fechar", -110f, 22f);
    }

    static TMP_Text CreateText(Transform parent, string nome, string texto, float y, float size)
    {
        var go = new GameObject(nome, typeof(RectTransform));
        go.transform.SetParent(parent, false);
        var rect = go.GetComponent<RectTransform>();
        rect.anchorMin = rect.anchorMax = rect.pivot = new Vector2(0.5f, 0.5f);
        rect.anchoredPosition = new Vector2(0f, y);
        rect.sizeDelta = new Vector2(660f, 55f);
        var tmp = go.AddComponent<TextMeshProUGUI>();
        tmp.font = TMP_Settings.defaultFontAsset;
        tmp.fontSize = size;
        tmp.alignment = TextAlignmentOptions.Center;
        tmp.raycastTarget = false;
        tmp.text = texto;
        return tmp;
    }
}
