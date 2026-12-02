using UnityEngine;

// BOLINHA DO LOCK ON (ESTILO ELDEN RING): PONTO BRANCO COM BRILHO SUAVE SOBRE O LOCKONTRANSFORM DO ALVO.
// ADICIONADO AUTOMATICAMENTE PELA PlayerCamera; SÓ EXISTE NO CLIENTE LOCAL.
public class LockOnMarker : MonoBehaviour
{
    [SerializeField] float tamanho = 22f; // EM PIXELS PARA TELA 1080p
    [SerializeField] Color cor = new Color(1f, 1f, 1f, 0.95f);

    PlayerCamera playerCamera;
    Texture2D textura;

    void Awake()
    {
        playerCamera = GetComponent<PlayerCamera>();

        // GRADIENTE RADIAL: NÚCLEO SÓLIDO + HALO QUE SOME
        const int res = 64;
        textura = new Texture2D(res, res, TextureFormat.RGBA32, false) { wrapMode = TextureWrapMode.Clamp };
        for (int y = 0; y < res; y++)
            for (int x = 0; x < res; x++)
            {
                float d = Vector2.Distance(new Vector2(x + 0.5f, y + 0.5f), new Vector2(res / 2f, res / 2f)) / (res / 2f);
                float nucleo = 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.22f, 0.3f, d)); // Mathf.SmoothStep NÃO É O smoothstep DE SHADER
                float halo = Mathf.Pow(Mathf.Clamp01(1f - d), 2.5f) * 0.55f;
                textura.SetPixel(x, y, new Color(1f, 1f, 1f, Mathf.Max(nucleo, halo)));
            }
        textura.Apply();
    }

    void OnDestroy()
    {
        if (textura != null) Destroy(textura);
    }

    void OnGUI()
    {
        if (Event.current.type != EventType.Repaint || playerCamera == null) return;
        // OnGUI FICA POR CIMA DE TODO CANVAS: SOME NAS TELAS CHEIAS (CINEMÁTICA, HISTÓRIA, PAUSA, CRÉDITOS)
        if (IntroCinematicPlayer.IsPlaying || MenuDoJogo.Aberto || ComoJogar.Aberto || TelaDeCreditos.Tocando || (StoryUI.instance != null && StoryUI.instance.IsPlayingCard)) return;

        PlayerManager player = playerCamera.player;
        if (player == null || !player.playerNetworkManager.isLockedOn.Value) return;

        CharacterManager alvo = player.playerCombatManager.currentTarget;
        if (alvo == null || alvo.isDead.Value || alvo.characterCombatManager.lockOnTransform == null) return;

        Camera cam = playerCamera.cameraObject;
        Vector3 tela = cam.WorldToScreenPoint(alvo.characterCombatManager.lockOnTransform.position);
        if (tela.z <= 0f) return; // ATRÁS DA CÂMERA

        float lado = tamanho * Screen.height / 1080f;
        Rect r = new Rect(tela.x - lado / 2f, Screen.height - tela.y - lado / 2f, lado, lado);
        Color antiga = GUI.color;
        GUI.color = cor;
        GUI.DrawTexture(r, textura);
        GUI.color = antiga;
    }
}
