using UnityEngine;
using UnityEngine.Audio;

// Todos os sons globais do jogo num lugar só (Resources/Audio/BibliotecaDeSons.asset).
// Sons de um personagem específico (voz, golpes da arma) continuam no prefab dele.
[CreateAssetMenu(menuName = "Brass Souls/Biblioteca de Sons")]
public class BibliotecaDeSons : ScriptableObject
{
    public const string CaminhoResources = "Audio/BibliotecaDeSons";

    [System.Serializable]
    public struct Superficie
    {
        public string nome;
        [Tooltip("Pedaços do nome do objeto pisado (minúsculas) que indicam esta superfície.")]
        public string[] chaves;
        public AudioClip[] caminhada;
        public AudioClip[] corrida;
    }

    [Header("Mixer")]
    public AudioMixer mixer;
    public AudioMixerGroup grupoMusica;
    public AudioMixerGroup grupoEfeitos;
    public AudioMixerGroup grupoUI;

    [Header("Música e vinhetas")]
    [Tooltip("Toca na cinemática de abertura e segue pelo cartão de abertura no mundo.")]
    public AudioClip musicaAbertura;
    [Range(0, 1)] public float volumeAbertura = .25f;
    public AudioClip vinhetaMorte;
    [Range(0, 1)] public float volumeVinhetaMorte = .3f;
    public AudioClip vinhetaBossDerrotado;
    [Range(0, 1)] public float volumeVinhetaBoss = .25f;
    public AudioClip vinhetaCaldeira;
    [Range(0, 1)] public float volumeVinhetaCaldeira = .5f;

    [Header("Ambiente (loop 2D no mundo)")]
    public AudioClip[] ambienteNoite;
    [Range(0, 1)] public float volumeAmbiente = .55f;

    [Header("Interface")]
    public AudioClip uiNavegar;
    public AudioClip uiConfirmar;
    public AudioClip uiVoltar;
    public AudioClip uiAbrirMenu;
    [Range(0, 1)] public float volumeUI = .6f;

    [Header("Passos (a primeira superfície é a padrão)")]
    public Superficie[] superficies;

    // Superfície pelo nome do objeto pisado (e "terreno" para Terrain); a primeira da lista é a padrão.
    public Superficie EscolherSuperficie(Collider chao)
    {
        if (chao && superficies != null)
        {
            string nome = chao.name.ToLowerInvariant();
            if (chao is TerrainCollider) nome += " terreno";
            foreach (var s in superficies)
                if (s.chaves != null)
                    foreach (string chave in s.chaves)
                        if (!string.IsNullOrEmpty(chave) && nome.Contains(chave)) return s;
        }
        return superficies != null && superficies.Length > 0 ? superficies[0] : default;
    }

    [Header("Combate")]
    public AudioClip[] impactoCarne;
    public AudioClip[] bloqueioEscudo;
    public AudioClip quebraDeGuarda;
    public AudioClip[] rolamento;
    [Tooltip("Ao trocar a arma da mão direita (espada).")]
    public AudioClip[] trocaArmaDireita;
    [Tooltip("Ao trocar a arma da mão esquerda (escudo).")]
    public AudioClip[] trocaArmaEsquerda;

    [Header("Mundo")]
    public AudioClip pegarItem;
    public AudioClip portaoAbrindo;
    [Tooltip("Barris e caixas quebrando (BreakableObject sem sons próprios).")]
    public AudioClip[] quebraMadeira;
}
