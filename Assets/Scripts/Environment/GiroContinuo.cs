using UnityEngine;

/// <summary>
/// Gira o objeto sem parar em volta de um eixo local (pás de moinho, rodas d'água).
/// Puramente visual e local: cada cliente gira a própria cópia, nada passa pela rede.
/// </summary>
public class GiroContinuo : MonoBehaviour
{
    [SerializeField] Vector3 eixoLocal = Vector3.forward;
    [SerializeField] float grausPorSegundo = 25f;

    [Tooltip("Variação lenta da velocidade (0 = constante), para parecer vento.")]
    [SerializeField, Range(0f, 1f)] float rajada = 0f;

    float fase;

    void Awake()
    {
        fase = Random.value * 100f;
    }

    void Update()
    {
        float velocidade = grausPorSegundo;
        if (rajada > 0f)
            velocidade *= 1f + rajada * (Mathf.PerlinNoise(fase, Time.time * 0.15f) - 0.5f) * 2f;

        transform.Rotate(eixoLocal, velocidade * Time.deltaTime, Space.Self);
    }
}
