using System;
using System.IO;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;
using UnityEngine.UI;
using UnityEngine.Video;

public class IntroCinematicPlayer : MonoBehaviour
{
    public static bool IsPlaying { get; private set; }

    private VideoPlayer videoPlayer;
    private RawImage videoImage;
    private RenderTexture renderTexture;
    private EventSystem menuEventSystem;
    private bool eventSystemWasEnabled;
    private Action onFinished;
    private Scene menuScene;
    private bool prepared;
    private bool firstFrameShown;
    private bool finished;
    private float prepareStartedAt;
    private float videoStartedAt;
    private float finishedAt;

    public static void Play(Action onFinished)
    {
        if (IsPlaying)
            return;

        // o vídeo não tem trilha: a música do título sai e entra a da abertura, que segue até o cartão no mundo
        AudioDoJogo.SilenciarMusicaDoTitulo(2f);
        if (AudioDoJogo.Sons) AudioDoJogo.TocarMusica(AudioDoJogo.Sons.musicaAbertura, 3f, false, AudioDoJogo.Sons.volumeAbertura);

        string videoPath = Path.Combine(Application.streamingAssetsPath, "Cinematics", "BrassSouls_Intro.mp4");
        if (!File.Exists(videoPath))
        {
            Debug.LogWarning("A abertura não foi encontrada: " + videoPath);
            onFinished?.Invoke();
            return;
        }

        IsPlaying = true;
        GameObject cinematic = new GameObject("IntroCinematic", typeof(RectTransform), typeof(Canvas),
            typeof(GraphicRaycaster));
        IntroCinematicPlayer player = cinematic.AddComponent<IntroCinematicPlayer>();
        player.onFinished = onFinished;
        player.Initialize(videoPath);
    }

    private void Initialize(string videoPath)
    {
        menuScene = SceneManager.GetActiveScene();
        Canvas canvas = GetComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        canvas.sortingOrder = 32000;

        GameObject background = new GameObject("Fundo Preto", typeof(RectTransform), typeof(Image));
        background.transform.SetParent(transform, false);
        Stretch(background.GetComponent<RectTransform>());
        Image backgroundImage = background.GetComponent<Image>();
        backgroundImage.color = Color.black;
        backgroundImage.raycastTarget = true;

        GameObject imageObject = new GameObject("Vídeo", typeof(RectTransform), typeof(RawImage),
            typeof(AspectRatioFitter));
        imageObject.transform.SetParent(transform, false);
        Stretch(imageObject.GetComponent<RectTransform>());
        videoImage = imageObject.GetComponent<RawImage>();
        videoImage.color = new Color(1f, 1f, 1f, 0f);
        videoImage.raycastTarget = false;
        AspectRatioFitter aspect = imageObject.GetComponent<AspectRatioFitter>();
        aspect.aspectMode = AspectRatioFitter.AspectMode.FitInParent;
        aspect.aspectRatio = 16f / 9f;

        renderTexture = new RenderTexture(1920, 1080, 0);
        renderTexture.Create();
        videoImage.texture = renderTexture;

        videoPlayer = gameObject.AddComponent<VideoPlayer>();
        videoPlayer.playOnAwake = false;
        videoPlayer.source = VideoSource.Url;
        videoPlayer.url = videoPath;
        videoPlayer.renderMode = VideoRenderMode.RenderTexture;
        videoPlayer.targetTexture = renderTexture;
        videoPlayer.isLooping = false;
        videoPlayer.audioOutputMode = VideoAudioOutputMode.None;
        videoPlayer.skipOnDrop = true;
        videoPlayer.waitForFirstFrame = true;
        videoPlayer.sendFrameReadyEvents = true;
        videoPlayer.prepareCompleted += OnPrepared;
        videoPlayer.frameReady += OnFrameReady;
        videoPlayer.loopPointReached += OnVideoFinished;
        videoPlayer.errorReceived += OnVideoError;

        menuEventSystem = EventSystem.current;
        if (menuEventSystem != null)
        {
            eventSystemWasEnabled = menuEventSystem.enabled;
            menuEventSystem.enabled = false;
        }

        prepareStartedAt = Time.unscaledTime;
        videoPlayer.Prepare();
    }

    private static void Stretch(RectTransform rect)
    {
        rect.anchorMin = Vector2.zero;
        rect.anchorMax = Vector2.one;
        rect.offsetMin = Vector2.zero;
        rect.offsetMax = Vector2.zero;
    }

    private void OnPrepared(VideoPlayer source)
    {
        if (finished)
            return;

        prepared = true;
        source.Play();
    }

    private void OnFrameReady(VideoPlayer source, long frameIndex)
    {
        ShowFirstFrame();
    }

    private void ShowFirstFrame()
    {
        if (finished || firstFrameShown)
            return;

        firstFrameShown = true;
        videoStartedAt = Time.unscaledTime;
        videoImage.color = Color.white;
        videoPlayer.sendFrameReadyEvents = false;
    }

    private void Update()
    {
        if (finished)
        {
            // Libera o menu se a troca de cena não acontecer.
            if (Time.unscaledTime - finishedAt >= 8f && SceneManager.GetActiveScene() == menuScene)
                Destroy(gameObject);
            return;
        }

        if (!prepared && Time.unscaledTime - prepareStartedAt >= 6f)
        {
            Debug.LogWarning("O preparo da abertura excedeu 6 segundos. Continuando para o mundo.", this);
            Finish();
            return;
        }

        if (prepared && !firstFrameShown && videoPlayer.time > 0)
            ShowFirstFrame();

        // Conta a partir do primeiro quadro para não aproveitar o clique de Novo Jogo.
        if (firstFrameShown && Time.unscaledTime - videoStartedAt >= 0.75f && SkipWasPressed())
            Finish();
    }

    private static bool SkipWasPressed()
    {
        Keyboard keyboard = Keyboard.current;
        Mouse mouse = Mouse.current;
        Gamepad gamepad = Gamepad.current;
        return (keyboard != null && keyboard.anyKey.wasPressedThisFrame)
            || (mouse != null && (mouse.leftButton.wasPressedThisFrame || mouse.rightButton.wasPressedThisFrame))
            || (gamepad != null && (gamepad.buttonSouth.wasPressedThisFrame
                || gamepad.buttonEast.wasPressedThisFrame || gamepad.startButton.wasPressedThisFrame
                || gamepad.selectButton.wasPressedThisFrame));
    }

    private void OnVideoFinished(VideoPlayer source)
    {
        Finish();
    }

    private void OnVideoError(VideoPlayer source, string message)
    {
        Debug.LogWarning("Não foi possível reproduzir a abertura: " + message, this);
        Finish();
    }

    private void Finish()
    {
        if (finished)
            return;

        finished = true;
        finishedAt = Time.unscaledTime;
        videoPlayer.Stop();
        videoImage.color = new Color(1f, 1f, 1f, 0f);

        // O fundo preto, o menu bloqueado e IsPlaying permanecem até a cena do menu ser descarregada (ou até o fallback de 8 s).
        Action callback = onFinished;
        onFinished = null;
        try
        {
            callback?.Invoke();
        }
        catch (Exception exception)
        {
            Debug.LogException(exception, this);
        }
    }

    private void RestoreEventSystem()
    {
        if (menuEventSystem != null)
            menuEventSystem.enabled = eventSystemWasEnabled;
        menuEventSystem = null;
    }

    private void OnDestroy()
    {
        if (videoPlayer != null)
        {
            videoPlayer.prepareCompleted -= OnPrepared;
            videoPlayer.frameReady -= OnFrameReady;
            videoPlayer.loopPointReached -= OnVideoFinished;
            videoPlayer.errorReceived -= OnVideoError;
            videoPlayer.Stop();
            videoPlayer.targetTexture = null;
        }

        RestoreEventSystem();
        IsPlaying = false;

        if (renderTexture != null)
        {
            renderTexture.Release();
            Destroy(renderTexture);
        }
    }
}
