using UnityEngine;
using UnityEngine.SceneManagement;

// Esconde a coluna de fumaça volumétrica quando a câmera chega perto dela.
// Com a câmera dentro do volume o raymarch cobre a tela inteira: pesa e tapa a visão do jogador.
// Instala-se sozinho em toda fumaça com o material abaixo, sem precisar editar a cena.
[RequireComponent(typeof(Renderer))]
public class FumacaSomeDePerto : MonoBehaviour
{
    const string MaterialDaFumaca = "Fumaca_Incendio_Volume";
    const float FolgaParaEsconder = 2.5f;   // metros além da borda do volume
    const float FolgaParaMostrar = 3.1f;    // um pouco maior, para não piscar na borda

    Renderer volume;
    Bounds limites;

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
    static void Registrar()
    {
        SceneManager.sceneLoaded += (cena, modo) => InstalarNaCena();
        InstalarNaCena();
    }

    static void InstalarNaCena()
    {
        foreach (var r in FindObjectsByType<MeshRenderer>(FindObjectsInactive.Include, FindObjectsSortMode.None))
        {
            var mat = r.sharedMaterial;
            if (mat != null && mat.name == MaterialDaFumaca && !r.GetComponent<FumacaSomeDePerto>())
                r.gameObject.AddComponent<FumacaSomeDePerto>();
        }
    }

    void Awake()
    {
        volume = GetComponent<Renderer>();
        limites = volume.bounds;   // a fumaça é fixa no cenário
    }

    void LateUpdate()
    {
        Camera cam = PlayerCamera.instance != null && PlayerCamera.instance.cameraObject != null
            ? PlayerCamera.instance.cameraObject : Camera.main;
        if (cam == null) return;

        Vector3 p = cam.transform.position;
        Vector2 eixo = new Vector2(limites.center.x - p.x, limites.center.z - p.z);
        float raio = Mathf.Max(limites.extents.x, limites.extents.z);
        bool naAltura = p.y > limites.min.y - 1f && p.y < limites.max.y;
        float folga = volume.enabled ? FolgaParaEsconder : FolgaParaMostrar;

        volume.enabled = !(naAltura && eixo.magnitude < raio + folga);
    }
}
