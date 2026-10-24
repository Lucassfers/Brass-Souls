using System.Text;
using TMPro;
using Unity.Netcode;
using Unity.Profiling;
using UnityEngine;
#if ENABLE_INPUT_SYSTEM
using UnityEngine.InputSystem;
#endif

/// <summary>
/// Painel de desempenho exibido na interface do jogo.
/// F3 alterna entre: escondido, só FPS, painel completo (CPU/GPU, RAM, VRAM, render, ping).
/// Se nenhum texto for atribuído no Inspector, cria o próprio Canvas em tempo de execução,
/// sem depender de prefabs ou cenas.
///
/// Observações:
/// - Tempo de GPU vem do FrameTimingManager. No Editor e em build de desenvolvimento ele
///   já funciona; em build final é preciso ligar "Frame Timing Stats" nas Player Settings.
/// - Contadores de renderização (draw calls, batches, triângulos) só existem no Editor e em
///   build de desenvolvimento. Em build final o painel mostra "n/d".
/// </summary>
[DisallowMultipleComponent]
public class PerformanceOverlay : MonoBehaviour
{
    public enum Mode
    {
        Hidden = 0,
        FpsOnly = 1,
        Full = 2
    }

    const string PrefsKey = "BrassSouls.PerformanceOverlay.Mode";
    const string ObjectName = "Performance Overlay";
    const float BytesPerMegabyte = 1024f * 1024f;
    const float BytesPerGigabyte = 1024f * 1024f * 1024f;

    public static PerformanceOverlay Instance { get; private set; }

    [Header("VISUAL")]
    [Tooltip("Texto que recebe o painel. Se vazio, um Canvas próprio é criado em tempo de execução.")]
    [SerializeField] TMP_Text overlayText;
    [Tooltip("Fonte opcional. Se vazio, usa a fonte padrão do TextMeshPro.")]
    [SerializeField] TMP_FontAsset fontOverride;
    [SerializeField] int fontSize = 22;
    [Tooltip("Intervalo, em segundos, entre atualizações do texto.")]
    [SerializeField] float refreshInterval = 0.5f;
    [Tooltip("Quantidade de frames usada para média, mínimo e máximo de FPS.")]
    [SerializeField] int sampleWindow = 120;

    [Header("CORES POR FAIXA DE FPS")]
    [SerializeField] Color goodColor = new Color(0.55f, 0.95f, 0.55f);
    [SerializeField] Color warningColor = new Color(0.98f, 0.85f, 0.35f);
    [SerializeField] Color badColor = new Color(0.95f, 0.40f, 0.35f);
    [SerializeField] Color detailColor = new Color(0.92f, 0.92f, 0.92f);
    [SerializeField] float goodThreshold = 55f;
    [SerializeField] float badThreshold = 30f;

    public Mode CurrentMode { get; private set; }
    public float CurrentFps { get; private set; }
    public float AverageFps { get; private set; }
    public float MinFps { get; private set; }
    public float MaxFps { get; private set; }
    public double CpuFrameMs { get; private set; }
    public double GpuFrameMs { get; private set; }
    public long TotalUsedMemoryBytes => ReadCounter(totalUsedMemory);
    public long GcUsedMemoryBytes => ReadCounter(gcUsedMemory);
    public long GfxUsedMemoryBytes => ReadCounter(gfxUsedMemory);

    float[] samples;
    int sampleIndex;
    int sampleCount;
    int framesSinceRefresh;
    float timeSinceRefresh;
    bool frameTimingsAvailable;
    GameObject ownCanvas;

    ProfilerRecorder totalUsedMemory;
    ProfilerRecorder gcUsedMemory;
    ProfilerRecorder gfxUsedMemory;
    ProfilerRecorder drawCalls;
    ProfilerRecorder batches;
    ProfilerRecorder triangles;
    ProfilerRecorder setPassCalls;

    readonly FrameTiming[] frameTimings = new FrameTiming[1];
    readonly StringBuilder builder = new StringBuilder(512);
    string goodHex, warningHex, badHex, detailHex;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Bootstrap()
    {
        if (Instance != null) return;
        if (FindAnyObjectByType<PerformanceOverlay>() != null) return;

        var go = new GameObject(ObjectName);
        go.AddComponent<PerformanceOverlay>();
    }

    void Awake()
    {
        if (Instance != null && Instance != this)
        {
            Destroy(gameObject);
            return;
        }

        Instance = this;
        DontDestroyOnLoad(gameObject);

        samples = new float[Mathf.Max(1, sampleWindow)];
        CurrentMode = (Mode)Mathf.Clamp(PlayerPrefs.GetInt(PrefsKey, (int)Mode.Hidden), 0, 2);

        goodHex = ColorUtility.ToHtmlStringRGB(goodColor);
        warningHex = ColorUtility.ToHtmlStringRGB(warningColor);
        badHex = ColorUtility.ToHtmlStringRGB(badColor);
        detailHex = ColorUtility.ToHtmlStringRGB(detailColor);

        EnsureText();
        ApplyVisibility();
    }

    void OnEnable()
    {
        totalUsedMemory = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "Total Used Memory");
        gcUsedMemory = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "GC Used Memory");
        gfxUsedMemory = ProfilerRecorder.StartNew(ProfilerCategory.Memory, "Gfx Used Memory");
        drawCalls = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Draw Calls Count");
        batches = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Batches Count");
        triangles = ProfilerRecorder.StartNew(ProfilerCategory.Render, "Triangles Count");
        setPassCalls = ProfilerRecorder.StartNew(ProfilerCategory.Render, "SetPass Calls Count");
    }

    void OnDisable()
    {
        totalUsedMemory.Dispose();
        gcUsedMemory.Dispose();
        gfxUsedMemory.Dispose();
        drawCalls.Dispose();
        batches.Dispose();
        triangles.Dispose();
        setPassCalls.Dispose();
    }

    void OnDestroy()
    {
        if (Instance == this) Instance = null;
    }

    void Update()
    {
        if (ToggleKeyPressed()) Toggle();

        if (CurrentMode == Mode.Full)
        {
            FrameTimingManager.CaptureFrameTimings();
        }

        float dt = Time.unscaledDeltaTime;
        if (dt <= 0f) return;

        samples[sampleIndex] = dt;
        sampleIndex = (sampleIndex + 1) % samples.Length;
        if (sampleCount < samples.Length) sampleCount++;

        framesSinceRefresh++;
        timeSinceRefresh += dt;

        if (timeSinceRefresh < refreshInterval) return;

        CurrentFps = framesSinceRefresh / timeSinceRefresh;
        RecalculateWindowStats();
        framesSinceRefresh = 0;
        timeSinceRefresh = 0f;

        if (CurrentMode == Mode.Full) ReadFrameTimings();
        if (CurrentMode != Mode.Hidden) RefreshText();
    }

    /// <summary>Avança para o próximo modo: escondido, só FPS, completo.</summary>
    public void Toggle()
    {
        SetMode((Mode)(((int)CurrentMode + 1) % 3));
    }

    public void SetMode(Mode mode)
    {
        CurrentMode = mode;
        PlayerPrefs.SetInt(PrefsKey, (int)mode);
        PlayerPrefs.Save();
        ApplyVisibility();
        if (mode != Mode.Hidden) RefreshText();
    }

    public void ResetStats()
    {
        sampleIndex = 0;
        sampleCount = 0;
        framesSinceRefresh = 0;
        timeSinceRefresh = 0f;
        CurrentFps = AverageFps = MinFps = MaxFps = 0f;
        CpuFrameMs = GpuFrameMs = 0d;
    }

    static bool ToggleKeyPressed()
    {
#if ENABLE_INPUT_SYSTEM
        var keyboard = Keyboard.current;
        return keyboard != null && keyboard.f3Key.wasPressedThisFrame;
#else
        return Input.GetKeyDown(KeyCode.F3);
#endif
    }

    static long ReadCounter(ProfilerRecorder recorder)
    {
        return recorder.Valid && recorder.Count > 0 ? recorder.LastValue : -1;
    }

    void RecalculateWindowStats()
    {
        if (sampleCount == 0) return;

        float sum = 0f;
        float minDt = float.MaxValue;
        float maxDt = 0f;

        for (int i = 0; i < sampleCount; i++)
        {
            float dtSample = samples[i];
            sum += dtSample;
            if (dtSample < minDt) minDt = dtSample;
            if (dtSample > maxDt) maxDt = dtSample;
        }

        AverageFps = sampleCount / sum;
        MinFps = 1f / maxDt;
        MaxFps = 1f / minDt;
    }

    void ReadFrameTimings()
    {
        uint count = FrameTimingManager.GetLatestTimings(1, frameTimings);
        frameTimingsAvailable = count > 0;
        if (!frameTimingsAvailable) return;

        CpuFrameMs = frameTimings[0].cpuFrameTime;
        GpuFrameMs = frameTimings[0].gpuFrameTime;
    }

    void RefreshText()
    {
        if (overlayText == null) return;

        builder.Clear();

        builder.Append("<color=#").Append(FpsHex(CurrentFps)).Append('>')
               .Append("FPS ").Append(CurrentFps.ToString("0"))
               .Append("</color>");

        if (CurrentMode == Mode.FpsOnly)
        {
            builder.Append("\n<size=70%><color=#").Append(detailHex).Append('>')
                   .Append("MÉD ").Append(AverageFps.ToString("0"))
                   .Append("   MÍN ").Append(MinFps.ToString("0"))
                   .Append("   MÁX ").Append(MaxFps.ToString("0"))
                   .Append("</color></size>");
            overlayText.text = builder.ToString();
            return;
        }

        builder.Append("<size=75%><color=#").Append(detailHex).Append('>');
        builder.Append("   MÉD ").Append(AverageFps.ToString("0"))
               .Append("  MÍN ").Append(MinFps.ToString("0"))
               .Append("  MÁX ").Append(MaxFps.ToString("0"));

        builder.Append("\nCPU ").Append(FormatMs(frameTimingsAvailable ? CpuFrameMs : -1))
               .Append("   GPU ").Append(FormatMs(frameTimingsAvailable ? GpuFrameMs : -1));

        builder.Append("\nRAM ").Append(FormatBytes(ReadCounter(totalUsedMemory)))
               .Append(" / ").Append(SystemInfo.systemMemorySize / 1024f > 1f
                   ? (SystemInfo.systemMemorySize / 1024f).ToString("0.#") + " GB"
                   : SystemInfo.systemMemorySize + " MB")
               .Append("   heap C# ").Append(FormatBytes(ReadCounter(gcUsedMemory)));

        builder.Append("\nVRAM ").Append(FormatBytes(ReadCounter(gfxUsedMemory)))
               .Append(" / ").Append(SystemInfo.graphicsMemorySize / 1024f > 1f
                   ? (SystemInfo.graphicsMemorySize / 1024f).ToString("0.#") + " GB"
                   : SystemInfo.graphicsMemorySize + " MB");

        builder.Append("\nDraw calls ").Append(FormatCount(ReadCounter(drawCalls)))
               .Append("   Batches ").Append(FormatCount(ReadCounter(batches)))
               .Append("   SetPass ").Append(FormatCount(ReadCounter(setPassCalls)))
               .Append("   Tris ").Append(FormatCount(ReadCounter(triangles)));

        builder.Append('\n').Append(PingText());

        builder.Append("</color></size>");
        overlayText.text = builder.ToString();
    }

    string FpsHex(float fps)
    {
        if (fps >= goodThreshold) return goodHex;
        if (fps >= badThreshold) return warningHex;
        return badHex;
    }

    static string FormatMs(double ms)
    {
        return ms < 0 ? "n/d" : ms.ToString("0.0") + " ms";
    }

    static string FormatBytes(long bytes)
    {
        if (bytes < 0) return "n/d";
        if (bytes >= BytesPerGigabyte) return (bytes / BytesPerGigabyte).ToString("0.00") + " GB";
        return (bytes / BytesPerMegabyte).ToString("0") + " MB";
    }

    static string FormatCount(long value)
    {
        if (value < 0) return "n/d";
        if (value >= 1_000_000) return (value / 1_000_000f).ToString("0.0") + " M";
        if (value >= 10_000) return (value / 1_000f).ToString("0.0") + " k";
        return value.ToString();
    }

    static string PingText()
    {
        var network = NetworkManager.Singleton;
        if (network == null || !network.IsListening) return "Ping -- (sem rede)";
        if (network.IsServer) return "Ping 0 ms (host)";

        var transport = network.NetworkConfig != null ? network.NetworkConfig.NetworkTransport : null;
        if (transport == null) return "Ping --";

        return "Ping " + transport.GetCurrentRtt(NetworkManager.ServerClientId) + " ms";
    }

    void ApplyVisibility()
    {
        if (overlayText == null) return;

        overlayText.gameObject.SetActive(CurrentMode != Mode.Hidden);
        frameTimingsAvailable = false;
    }

    void EnsureText()
    {
        if (overlayText != null) return;

        ownCanvas = new GameObject("Performance Canvas", typeof(Canvas), typeof(UnityEngine.UI.CanvasScaler));
        ownCanvas.transform.SetParent(transform, false);

        var canvas = ownCanvas.GetComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        canvas.sortingOrder = 1000;

        var scaler = ownCanvas.GetComponent<UnityEngine.UI.CanvasScaler>();
        scaler.uiScaleMode = UnityEngine.UI.CanvasScaler.ScaleMode.ScaleWithScreenSize;
        scaler.referenceResolution = new Vector2(1920f, 1080f);
        scaler.matchWidthOrHeight = 0.5f;

        var textGo = new GameObject("Performance Text", typeof(RectTransform));
        textGo.transform.SetParent(ownCanvas.transform, false);

        var rect = textGo.GetComponent<RectTransform>();
        rect.anchorMin = new Vector2(1f, 1f);
        rect.anchorMax = new Vector2(1f, 1f);
        rect.pivot = new Vector2(1f, 1f);
        rect.anchoredPosition = new Vector2(-16f, -16f);
        rect.sizeDelta = new Vector2(620f, 200f);

        var tmp = textGo.AddComponent<TextMeshProUGUI>();
        if (fontOverride != null) tmp.font = fontOverride;
        tmp.fontSize = fontSize;
        tmp.fontStyle = FontStyles.Bold;
        tmp.alignment = TextAlignmentOptions.TopRight;
        tmp.raycastTarget = false;
        tmp.richText = true;
        tmp.text = "FPS --";

        overlayText = tmp;
    }
}
