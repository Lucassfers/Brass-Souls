using UnityEngine;

public class EngrenagemGiratoria : MonoBehaviour
{
    [Header("Rotação")]
    [SerializeField] float velocidade = 30f;
    [SerializeField] Vector3 eixo = Vector3.forward;

    // DECORAÇÃO STEAMPUNK: SÓ GIRA LOCALMENTE EM CADA CLIENTE, NÃO PRECISA DE SINCRONIZAÇÃO NA REDE
    private void Update()
    {
        transform.Rotate(eixo, velocidade * Time.deltaTime, Space.Self);
    }
}
