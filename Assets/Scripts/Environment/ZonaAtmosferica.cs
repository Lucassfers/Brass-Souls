using UnityEngine;
using UnityEngine.Rendering;

/// <summary>
/// Clima local de uma área (ex.: arena do boss), sem colisores: conforme a câmera se aproxima do centro,
/// aumenta o peso de um Volume próprio e mistura a cor/densidade da névoa.
/// Puramente visual e local; não passa pela rede.
/// </summary>
public class ZonaAtmosferica : MonoBehaviour
{
    [SerializeField] Volume volume;
    [SerializeField, Min(0f)] float raioInterno = 20f;
    [SerializeField, Min(0f)] float raioExterno = 34f;

    [Header("Névoa dentro da zona")]
    [SerializeField] Color corNevoa = new Color(0.32f, 0.2f, 0.2f);
    [SerializeField, Min(0f)] float densidadeNevoa = 0.012f;

    Color corBase;
    float densidadeBase;
    bool capturado;
    float pesoAnterior = -1f;

    void LateUpdate()
    {
        Camera cam = Camera.main;
        if (cam == null) return;

        if (!capturado)
        {
            corBase = RenderSettings.fogColor;
            densidadeBase = RenderSettings.fogDensity;
            capturado = true;
        }

        Vector3 d = cam.transform.position - transform.position;
        d.y = 0f;
        float t = 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(raioInterno, raioExterno, d.magnitude));
        if (Mathf.Approximately(t, pesoAnterior)) return;
        pesoAnterior = t;

        if (volume != null) volume.weight = t;
        RenderSettings.fogColor = Color.Lerp(corBase, corNevoa, t);
        RenderSettings.fogDensity = Mathf.Lerp(densidadeBase, densidadeNevoa, t);
    }

    void OnDisable()
    {
        if (!capturado) return;
        RenderSettings.fogColor = corBase;
        RenderSettings.fogDensity = densidadeBase;
        if (volume != null) volume.weight = 0f;
        pesoAnterior = -1f;
    }

    void OnDrawGizmosSelected()
    {
        Gizmos.color = new Color(1f, 0.2f, 0.1f, 0.6f);
        Gizmos.DrawWireSphere(transform.position, raioInterno);
        Gizmos.color = new Color(1f, 0.6f, 0.2f, 0.4f);
        Gizmos.DrawWireSphere(transform.position, raioExterno);
    }
}
