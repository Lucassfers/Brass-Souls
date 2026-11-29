using System;
using TMPro;
using UnityEngine;
using UnityEngine.UI;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

/// <summary>Aplica e salva as preferências gráficas; a tela de ajustes fica no MenuDoJogo (Esc / F4).</summary>
[DisallowMultipleComponent]
public class GraphicsQualityManager : MonoBehaviour
{
    const string PresetKey = "BrassSouls.Graphics.Preset";
    const string FpsKey = "BrassSouls.Graphics.FpsLimit";
    public static readonly string[] Presets = { "Baixo", "Médio", "Alto" };
    static readonly float[] GrassScales = { 0.5f, 0.7f, 1f };
    public static readonly string[] FpsLabels = { "VSync", "30", "60", "120", "144", "Sem limite" };
    static readonly int[] FrameRates = { -1, 30, 60, 120, 144, -1 };

    public static GraphicsQualityManager Instance { get; private set; }
    public string CurrentPreset { get; private set; }
    public int CurrentFpsLimit { get; private set; }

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
}
