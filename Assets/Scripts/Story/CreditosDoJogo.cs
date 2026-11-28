using TMPro;
using UnityEngine;

// Textos e imagens dos créditos finais. Edite o asset em Assets/Resources/Creditos/CreditosDoJogo.asset.
[CreateAssetMenu(menuName = "Brass Souls/Créditos do Jogo")]
public class CreditosDoJogo : ScriptableObject
{
    public const string CaminhoResources = "Creditos/CreditosDoJogo";

    [System.Serializable]
    public struct Secao
    {
        public string titulo;
        [TextArea(1, 6)] public string[] linhas;
    }

    [Header("Epílogo (antes dos créditos)")]
    [TextArea(3, 8)] public string epilogo;
    public float duracaoEpilogo = 7f;

    [Header("Créditos que sobem")]
    public Secao[] secoes;
    [Tooltip("Pixels por segundo, em 1080p.")]
    public float velocidadeRolagem = 70f;

    [Header("Cartão final")]
    [TextArea(3, 8)] public string agradecimento;
    [TextArea(1, 3)] public string rodapeAcademico;
    [Tooltip("PNG oficial da instituição (Sprite). Vazio mostra um aviso de onde ela vai ficar.")]
    public Sprite logoDaInstituicao;
    public string textoFim = "FIM";
    public float duracaoCartaoFinal = 9f;

    [Header("Visual")]
    public TMP_FontAsset fonte;
    [Tooltip("Logo animada do Brass Souls (o relógio).")]
    public GameObject prefabLogo;
}
