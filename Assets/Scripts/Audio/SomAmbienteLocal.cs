using UnityEngine;

// Som de ambiente preso a um ponto do mapa: um loop contínuo (rio, fogo, vapor) e/ou sons soltos
// em intervalos aleatórios (rangido da roda d'água). Só local, sem rede; roteado para o canal Efeitos.
public class SomAmbienteLocal : MonoBehaviour
{
    [Header("Loop contínuo")]
    public AudioClip loop;
    [Range(0, 1)] public float volumeLoop = .6f;

    [Header("Sons soltos")]
    public AudioClip[] soltos;
    [Range(0, 1)] public float volumeSoltos = .5f;
    public Vector2 intervalo = new Vector2(3f, 7f);

    [Header("Condição")]
    [Tooltip("Se preenchido, o loop só soa com esta caldeira acesa (vapor).")]
    public CaldeiraDaOrdemInteractable somenteComCaldeiraAcesa;

    [Header("Alcance")]
    public float distanciaMinima = 3f;
    public float distanciaMaxima = 25f;

    AudioSource fonteLoop, fonteSoltos;
    float proximo;

    void Start()
    {
        if (loop)
        {
            fonteLoop = Criar("Loop");
            fonteLoop.clip = loop;
            fonteLoop.loop = true;
            fonteLoop.volume = somenteComCaldeiraAcesa ? 0 : volumeLoop;
            fonteLoop.time = Random.Range(0, loop.length); // várias fontes iguais não soam em uníssono
            fonteLoop.Play();
        }
        if (soltos != null && soltos.Length > 0)
        {
            fonteSoltos = Criar("Soltos");
            proximo = Time.time + Random.Range(intervalo.x, intervalo.y);
        }
    }

    void Update()
    {
        if (fonteLoop && somenteComCaldeiraAcesa)
        {
            float alvo = somenteComCaldeiraAcesa.isActivated.Value ? volumeLoop : 0;
            fonteLoop.volume = Mathf.MoveTowards(fonteLoop.volume, alvo, Time.deltaTime * volumeLoop / 2f); // entra em 2 s
        }
        if (!fonteSoltos || Time.time < proximo) return;
        proximo = Time.time + Random.Range(intervalo.x, intervalo.y);
        fonteSoltos.pitch = Random.Range(.9f, 1.08f);
        fonteSoltos.PlayOneShot(AudioDoJogo.Sortear(soltos), volumeSoltos);
    }

    AudioSource Criar(string nome)
    {
        var fonte = gameObject.AddComponent<AudioSource>();
        fonte.playOnAwake = false;
        fonte.spatialBlend = 1;
        fonte.rolloffMode = AudioRolloffMode.Linear;
        fonte.minDistance = distanciaMinima;
        fonte.maxDistance = distanciaMaxima;
        fonte.dopplerLevel = 0;
        if (AudioDoJogo.Sons) fonte.outputAudioMixerGroup = AudioDoJogo.Sons.grupoEfeitos;
        return fonte;
    }

    void OnDrawGizmosSelected()
    {
        Gizmos.color = new Color(.3f, .7f, 1f, .5f);
        Gizmos.DrawWireSphere(transform.position, distanciaMaxima);
    }
}
