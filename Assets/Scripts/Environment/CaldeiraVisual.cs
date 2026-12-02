using UnityEngine;

/// <summary>
/// Anima localmente a pressão, o Éter e o vapor da Caldeira da Ordem.
/// O sistema que interage com a caldeira decide quando chamar SetLit.
/// </summary>
[DisallowMultipleComponent]
public class CaldeiraVisual : MonoBehaviour
{
    [Header("Estado inicial")]
    [SerializeField] bool startLit;

    [Header("Referências")]
    [SerializeField] Renderer corpo;
    [SerializeField, Min(0)] int eterSubmeshIndex = 1;
    [SerializeField] Transform ponteiro;
    [SerializeField] Transform valvula;
    [SerializeField] ParticleSystem vaporChamine;
    [SerializeField] ParticleSystem vaporApito;
    [SerializeField] Renderer vaporVolume;
    [SerializeField] Light luzEter;

    [Header("Eixos locais e sentido")]
    [SerializeField] Vector3 eixoPonteiro = new Vector3(0f, 0f, -1f);
    [SerializeField] float sinalPonteiro = 1f;
    [SerializeField] Vector3 eixoValvula = new Vector3(-0.099776f, 0.688453f, 0.718386f);
    [SerializeField] float sinalValvula = 1f;

    [Header("Éter")]
    [SerializeField, ColorUsage(false, true)] Color corEter = new Color(46f / 255f, 230f / 255f, 240f / 255f);
    [SerializeField] Color corApagada = new Color(0.075f, 0.15f, 0.17f, 1f);
    [SerializeField, Min(0f)] float intensidadeEmissao = 3f;
    [SerializeField, Min(0f)] float intensidadeLuz = 2.5f;

    static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");
    static readonly int EmissionColorId = Shader.PropertyToID("_EmissionColor");
    static readonly int FillId = Shader.PropertyToID("_Fill");
    static readonly int BurstId = Shader.PropertyToID("_Burst");
    static readonly int FadeId = Shader.PropertyToID("_Fade");
    MaterialPropertyBlock propriedades;
    Quaternion rotacaoPonteiroInicial;
    Quaternion rotacaoValvulaInicial;
    Transform ponteiroGuardado;
    Transform valvulaGuardada;
    bool inicializado;
    bool emTransicao;
    bool alvoLigado;
    float relogio;
    float tempoTransicao;
    float nivel;
    float anguloPonteiro;
    float anguloValvula;
    float nivelPartida;
    float ponteiroPartida;
    float valvulaPartida;
    float proximoCoice;
    float proximoApito;
    float tempoCoice = 1f;
    float forcaCoice;
    float ruidoSeed;
    float vaporFill;
    float vaporBurst;
    float vaporFade;
    float vaporFadePartida;
    float tempoVapor;
    bool vaporSubindo;
    float tempoFlashRenascimento = 1.2f;

    public bool IsLit { get; private set; }

    void Awake()
    {
        Preparar();
        ruidoSeed = Random.Range(0f, 1000f);
        SetLit(startLit, true);
    }

    void OnEnable()
    {
        // Ao reativar, restaura também os emissores contínuos.
        if (Application.isPlaying && inicializado && IsLit && vaporChamine != null)
            vaporChamine.Play(true);
    }

    void OnDisable()
    {
        PararVapor();
        if (luzEter != null) luzEter.enabled = false;
    }

    void Preparar()
    {
        if (propriedades == null) propriedades = new MaterialPropertyBlock();
        // Nunca recapturar uma rotação já animada como repouso.
        if (!inicializado || ponteiroGuardado != ponteiro)
        {
            ponteiroGuardado = ponteiro;
            if (ponteiro != null) rotacaoPonteiroInicial = ponteiro.localRotation;
        }
        if (!inicializado || valvulaGuardada != valvula)
        {
            valvulaGuardada = valvula;
            if (valvula != null) rotacaoValvulaInicial = valvula.localRotation;
        }
        inicializado = true;
    }

    public void SetLit(bool lit, bool instant = false)
    {
        Preparar();
        if (!instant && (emTransicao ? alvoLigado == lit : IsLit == lit)) return;
        alvoLigado = lit;
        IsLit = lit;
        nivelPartida = nivel;
        ponteiroPartida = anguloPonteiro;
        valvulaPartida = anguloValvula;
        tempoTransicao = 0f;
        tempoCoice = 1f;
        emTransicao = !instant;
        vaporSubindo = false;
        tempoVapor = 0f;
        vaporFadePartida = vaporFade;
        proximoCoice = relogio + Random.Range(3f, 7f);
        proximoApito = relogio + Random.Range(6f, 12f);

        if (instant)
        {
            nivel = lit ? 1f : 0f;
            anguloPonteiro = lit ? 270f : 0f;
            anguloValvula = lit ? 240f : 0f;
            if (lit) vaporFill = 1f;
            vaporFade = lit ? 1f : 0f;
            vaporBurst = 0f;
        }
        if (lit)
        {
            if (vaporChamine != null)
            {
                if (instant) vaporChamine.Play(true);
            }
        }
        else PararVapor();
        Aplicar();
    }

    void Update()
    {
        float dt = Time.deltaTime;
        tempoFlashRenascimento = Mathf.Min(1.2f, tempoFlashRenascimento + dt);
        relogio += dt;
        AtualizarVapor(dt);
        if (emTransicao)
        {
            float tempoAnterior = tempoTransicao;
            tempoTransicao += dt;
            if (alvoLigado)
            {
                float primeiroPuxao = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(0.55f, 1f, tempoTransicao));
                float segundoPuxao = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(1.15f, 1.6f, tempoTransicao));
                float puxoes = (primeiroPuxao + segundoPuxao) * 0.5f;
                anguloValvula = Mathf.Lerp(valvulaPartida, 240f, puxoes);
                anguloPonteiro = Mathf.Lerp(ponteiroPartida, 30f, puxoes);

                if (tempoTransicao >= 1.6f)
                {
                    // A pressão dispara depois do segundo puxão, com o ease-out-back original.
                    float u = Mathf.Clamp01((tempoTransicao - 1.6f) / 1f) - 1f;
                    float pressao = 1f + 2.2f * u * u * u + 1.2f * u * u;
                    anguloPonteiro = Mathf.LerpUnclamped(30f, 270f, pressao);
                }

                float partida = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(1.6f, 2.4f, tempoTransicao));
                float flicker = 0.85f + 0.15f * Mathf.Sin(tempoTransicao * 31f) * Mathf.Sin(tempoTransicao * 17f);
                // O flicker se dissipa até 2,40 s, chegando ao nível ligado sem salto.
                nivel = Mathf.Lerp(nivelPartida, 1f, partida) * Mathf.Lerp(flicker, 1f, partida);

                if (tempoAnterior < 2f && tempoTransicao >= 2f)
                {
                    vaporFill = 0f;
                    vaporFade = 1f;
                    vaporBurst = 1f;
                    tempoVapor = 0f;
                    vaporSubindo = true;
                    AtualizarVapor(tempoTransicao - 2f);
                    if (vaporChamine != null)
                    {
                        vaporChamine.Play(true);
                        vaporChamine.Emit(24);
                    }
                }
                if (tempoAnterior < 2.6f && tempoTransicao >= 2.6f && vaporApito != null)
                    vaporApito.Emit(10);

                // Assenta no mesmo pulso e tremor do loop antes de entregar o controle.
                float assentamento = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(2.6f, 2.8f, tempoTransicao));
                float nivelLigado = 1f + 0.2f * Mathf.Sin(relogio * (2f * Mathf.PI * 0.3f));
                float ponteiroLigado = Mathf.Clamp(262f
                    + (Mathf.PerlinNoise(ruidoSeed, relogio * 0.7f) * 2f - 1f) * 4f
                    + Mathf.Sin(relogio * 87f) * 1.2f, 255f, 270f);
                nivel = Mathf.Lerp(nivel, nivelLigado, assentamento);
                anguloPonteiro = Mathf.Lerp(anguloPonteiro, ponteiroLigado, assentamento);
                if (tempoTransicao >= 2.8f) emTransicao = false;
            }
            else
            {
                float t = Mathf.Clamp01(tempoTransicao / 1f);
                float suave = t * t * (3f - 2f * t);
                nivel = Mathf.Lerp(nivelPartida, 0f, suave);
                anguloValvula = Mathf.Lerp(valvulaPartida, 0f, suave);
                anguloPonteiro = Mathf.Lerp(ponteiroPartida, 0f, suave);
                if (t >= 1f)
                {
                    emTransicao = false;
                    nivel = 0f;
                    anguloPonteiro = 0f;
                }
            }
        }
        else if (IsLit)
        {
            nivel = 1f + 0.2f * Mathf.Sin(relogio * (2f * Mathf.PI * 0.3f));
            if (relogio >= proximoCoice)
            {
                tempoCoice = 0f;
                forcaCoice = Random.Range(6f, 10f);
                proximoCoice = relogio + Random.Range(3f, 7f);
            }
            tempoCoice += dt;
            float coice = tempoCoice < 0.4f
                ? forcaCoice * Mathf.Sin(0.5f * Mathf.PI * Mathf.Clamp01(tempoCoice / 0.065f)) * Mathf.Exp(-tempoCoice * 9f)
                : 0f;
            // O coice sobe em 65 ms e regressa suavemente, sem ultrapassar o batente.
            if (tempoCoice >= 0.065f && tempoCoice < 0.4f)
                coice = forcaCoice * Mathf.Exp(-(tempoCoice - 0.065f) * 15f);
            anguloPonteiro = Mathf.Clamp(262f
                + (Mathf.PerlinNoise(ruidoSeed, relogio * 0.7f) * 2f - 1f) * 4f
                + Mathf.Sin(relogio * 87f) * 1.2f + coice, 255f, 270f);
            if (relogio >= proximoApito)
            {
                if (vaporApito != null) vaporApito.Emit(10);
                proximoApito = relogio + Random.Range(6f, 12f);
            }
        }
        Aplicar();
    }

    public void RajadaDeRenascimento()
    {
        if (vaporApito != null) vaporApito.Emit(40);
        if (vaporChamine != null) vaporChamine.Emit(25);
        tempoFlashRenascimento = 0f;
        Aplicar();
    }

    void AtualizarVapor(float dt)
    {
        // A subida e a dissipacao continuam depois da transicao mecanica.
        if (vaporSubindo)
        {
            tempoVapor += dt;
            float u = Mathf.Clamp01(tempoVapor / 1.4f);
            vaporFill = 1f - Mathf.Pow(1f - u, 3f);
            vaporBurst = Mathf.Exp(-tempoVapor * 2.2f);
            if (vaporBurst < 0.001f)
            {
                vaporBurst = 0f;
                vaporSubindo = false;
            }
        }
        else if (!IsLit && vaporFade > 0f)
        {
            tempoVapor += dt;
            vaporFade = Mathf.SmoothStep(vaporFadePartida, 0f, Mathf.Clamp01(tempoVapor / 1.5f));
        }
    }

    void Aplicar()
    {
        if (ponteiro != null)
            ponteiro.localRotation = rotacaoPonteiroInicial * Quaternion.AngleAxis(anguloPonteiro * sinalPonteiro, eixoPonteiro.normalized);
        if (valvula != null)
            valvula.localRotation = rotacaoValvulaInicial * Quaternion.AngleAxis(anguloValvula * sinalValvula, eixoValvula.normalized);
        if (corpo != null && eterSubmeshIndex >= 0)
        {
            corpo.GetPropertyBlock(propriedades, eterSubmeshIndex);
            propriedades.SetColor(BaseColorId, Color.Lerp(corApagada, Color.white, Mathf.Clamp01(nivel)));
            propriedades.SetColor(EmissionColorId, corEter * (intensidadeEmissao * nivel));
            corpo.SetPropertyBlock(propriedades, eterSubmeshIndex);
        }
        if (vaporVolume != null)
        {
            vaporVolume.GetPropertyBlock(propriedades);
            propriedades.SetFloat(FillId, vaporFill);
            propriedades.SetFloat(BurstId, vaporBurst);
            propriedades.SetFloat(FadeId, vaporFade);
            vaporVolume.SetPropertyBlock(propriedades);
            vaporVolume.enabled = vaporFade > 0.001f;
        }
        if (luzEter != null)
        {
            luzEter.color = corEter;
            bool emFlash = tempoFlashRenascimento < 1.2f;
            float multiplicador = emFlash ? 1f + 3f * Mathf.Exp(-tempoFlashRenascimento * 6f) : 1f;
            // Apagada, a luz aparece só no flash, sem alterar o estado da caldeira.
            float nivelLuz = emFlash && !IsLit ? Mathf.Max(nivel, (multiplicador - 1f) * (4f / 3f)) : nivel;
            luzEter.intensity = intensidadeLuz * nivelLuz * (IsLit ? multiplicador : 1f);
            luzEter.enabled = nivel > 0.001f || emFlash;
        }
    }

    void PararVapor()
    {
        if (vaporChamine != null) vaporChamine.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
        if (vaporApito != null) vaporApito.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
    }

#if UNITY_EDITOR
    void OnValidate()
    {
        // Sem ExecuteAlways: fora do Play aplica só o estado escolhido no Inspector.
        if (!Application.isPlaying) SetLit(startLit, true);
    }
#endif

    [ContextMenu("Acender")]
    void Acender() { SetLit(true); }

    [ContextMenu("Apagar")]
    void Apagar() { SetLit(false); }
}
