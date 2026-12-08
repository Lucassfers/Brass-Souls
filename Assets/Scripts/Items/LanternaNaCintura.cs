using UnityEngine;

// Lanterna de Éter pendurada na cintura do portador, com física própria: um pêndulo (gravidade, inércia,
// amortecimento e limite de abertura) que bate nas coxas, na pelve e no braço esquerdo. É só visual e local: cada cliente simula a sua
// a partir do quadril animado do portador, então nada disso passa pela rede.
public class LanternaNaCintura : MonoBehaviour
{
    [Header("Encaixe")]
    [SerializeField] Vector3 ganchoNoCorpo = new Vector3(-0.16f, 0.08f, -0.10f);   // na superfície da cintura, trás-esquerda (altura do cinto), em metros a partir do quadril visível, nos eixos do personagem (x = direita, z = frente)
    [SerializeField] float yawDoModelo = -125f;                                    // vira o selo da cúpula para fora/trás
    [SerializeField] string socketDaAlca = "Socket_Alca_01";
    [SerializeField] string socketDaChama = "Socket_Luz_01";
    [SerializeField] float escalaExtra = 1f;   // ajuste fino por cima da escala automática (proporção da perna visível)

    [Header("Física")]
    [SerializeField] float gravidade = 9.81f;
    [SerializeField] float amortecimento = 1.8f;    // perda de velocidade por segundo
    [SerializeField] float anguloMaximo = 80f;      // abertura máxima em relação à vertical
    [SerializeField] float raioDaCoxa = 0.09f;
    [SerializeField] Vector3 pelveSemiEixos = new Vector3(0.19f, 0.22f, 0.17f);   // quadril do modelo visível como elipsoide (meia-largura, meia-altura, meia-profundidade), em metros
    [SerializeField] float raioDoBraco = 0.05f;
    [SerializeField] float raioDaLanterna = 0.07f;
    [SerializeField] float passo = 1f / 120f;

    Transform corpo, quadril;
    Transform[] coxas, joelhos;   // esquerda e direita
    Transform antebraco, mao;      // braço esquerdo, que balança perto da lanterna
    Vector3 alcaLocal;              // alça no espaço da raiz (já com a escala)
    float comprimento;              // da alça até a chama (centro do pêndulo)
    Vector3 centro, centroAnterior, ganchoAnterior;
    float acumulado;
    float escala = 1f;              // tamanho da lanterna e raios de colisão acompanham o modelo visível
    bool simulando;

    public void Prender(PlayerManager player)
    {
        corpo = player.transform;
        Animator anim = player.animator != null ? player.animator : player.GetComponentInChildren<Animator>();

        // Com o visual trocado, o esqueleto do Animator fica escondido e é menor que o modelo da tela:
        // a lanterna se prende e colide com os ossos visíveis e cresce na proporção da perna do modelo novo.
        CopiarPoseHumanoide visual = player.GetComponentInChildren<CopiarPoseHumanoide>();
        System.Func<HumanBodyBones, Transform> osso = b =>
        {
            Transform visivel = visual != null && visual.isActiveAndEnabled ? visual.OssoVisivel(b) : null;
            return visivel != null ? visivel : anim.GetBoneTransform(b);
        };
        float pernaOrigem = ComprimentoDaPerna(anim.GetBoneTransform);
        float pernaVisivel = ComprimentoDaPerna(osso);
        escala = (pernaOrigem > 1e-3f && pernaVisivel > 1e-3f ? pernaVisivel / pernaOrigem : 1f) * escalaExtra;
        transform.localScale *= escala;

        quadril = osso(HumanBodyBones.Hips);
        coxas = new[] { osso(HumanBodyBones.LeftUpperLeg), osso(HumanBodyBones.RightUpperLeg) };
        joelhos = new[] { osso(HumanBodyBones.LeftLowerLeg), osso(HumanBodyBones.RightLowerLeg) };
        antebraco = osso(HumanBodyBones.LeftLowerArm);
        mao = osso(HumanBodyBones.LeftHand);

        Transform alca = BuscarFilho(transform, socketDaAlca);
        Transform chama = BuscarFilho(transform, socketDaChama);
        transform.rotation = Quaternion.identity;
        alcaLocal = alca != null ? transform.InverseTransformPoint(alca.position) : Vector3.up * 0.3f;
        alcaLocal = Vector3.Scale(alcaLocal, transform.lossyScale);
        comprimento = alca != null && chama != null ? Vector3.Distance(alca.position, chama.position) : 0.24f;
        simulando = false;
    }

    void LateUpdate()
    {
        // Portador saiu do jogo ou foi destruído: a lanterna some junto.
        if (corpo == null || quadril == null)
        {
            Destroy(gameObject);
            return;
        }

        Vector3 gancho = quadril.position + corpo.rotation * ganchoNoCorpo;
        if (!simulando)
        {
            centro = centroAnterior = gancho + Vector3.down * comprimento;
            ganchoAnterior = gancho;
            simulando = true;
            // Já nasce acomodada (corpo e coxas resolvidos), em vez de cair e se ajeitar na frente do jogador.
            for (int i = 0; i < 240; i++) Simular(gancho);
            centroAnterior = centro;
        }

        // Passos fixos: o balanço não depende do FPS; o gancho é interpolado entre o quadro anterior e o atual.
        acumulado = Mathf.Min(acumulado + Time.deltaTime, passo * 8f);
        int total = Mathf.FloorToInt(acumulado / passo);
        for (int i = 1; i <= total; i++)
        {
            Simular(Vector3.Lerp(ganchoAnterior, gancho, (float)i / total));
            acumulado -= passo;
        }
        ganchoAnterior = gancho;

        Posicionar(gancho);
    }

    void Simular(Vector3 gancho)
    {
        // Verlet: a velocidade é o deslocamento do passo anterior, então a inércia vem de graça.
        Vector3 velocidade = (centro - centroAnterior) * (1f - amortecimento * passo);
        centroAnterior = centro;
        centro += velocidade + Vector3.down * gravidade * passo * passo;

        Restringir(gancho);

        // Bate nas duas coxas e na pelve em vez de atravessar o corpo.
        for (int i = 0; i < coxas.Length; i++)
            if (coxas[i] != null && joelhos[i] != null)
                Empurrar(PontoMaisProximo(coxas[i].position, joelhos[i].position, centro), raioDaCoxa * escala, gancho);
        EmpurrarDaPelve(gancho);
        if (antebraco != null && mao != null)
            Empurrar(PontoMaisProximo(antebraco.position, mao.position, centro), raioDoBraco * escala, gancho);
        // Sem colisão com o escudo: a borda de trás dele encosta no quadril, então qualquer colisão tirava a lanterna
        // do lugar (presa atrás do quadril ou empurrada para fora). Ela pende reta do gancho, junto ao corpo.
    }

    // A pelve é um elipsoide nos eixos do personagem, do tamanho do quadril visível: uma esfera pequena deixava a
    // lanterna entrar nas costas e no quadril. Se o centro entrar no elipsoide (inflado pelo raio da lanterna), sai pela radial.
    void EmpurrarDaPelve(Vector3 gancho)
    {
        float raio = raioDaLanterna * escala;
        Vector3 semi = pelveSemiEixos + Vector3.one * raio;
        Vector3 local = Quaternion.Inverse(corpo.rotation) * (centro - quadril.position);
        Vector3 normalizado = new Vector3(local.x / semi.x, local.y / semi.y, local.z / semi.z);
        float distancia = normalizado.magnitude;
        if (distancia >= 1f || distancia < 1e-5f) return;
        local = Vector3.Scale(normalizado / distancia, semi);
        centro = quadril.position + corpo.rotation * local;
        Restringir(gancho);
    }

    void Empurrar(Vector3 eixo, float raio, Vector3 gancho)
    {
        Vector3 fora = centro - eixo;
        float distancia = fora.magnitude;
        float minimo = raio + raioDaLanterna * escala;
        if (distancia < minimo && distancia > 1e-5f)
        {
            centro = eixo + fora / distancia * minimo;
            Restringir(gancho);
        }
    }

    void Restringir(Vector3 gancho)
    {
        Vector3 direcao = centro - gancho;
        direcao = direcao.sqrMagnitude > 1e-8f ? direcao.normalized : Vector3.down;
        float angulo = Vector3.Angle(Vector3.down, direcao);
        if (angulo > anguloMaximo)
            direcao = Vector3.Slerp(Vector3.down, direcao, anguloMaximo / angulo);
        centro = gancho + direcao * comprimento;
    }

    void Posicionar(Vector3 gancho)
    {
        Vector3 cima = (gancho - centro).normalized;
        Vector3 frente = Vector3.ProjectOnPlane(corpo.forward, cima);
        if (frente.sqrMagnitude < 1e-4f) frente = Vector3.ProjectOnPlane(corpo.right, cima);
        Quaternion rotacao = Quaternion.LookRotation(frente.normalized, cima) * Quaternion.Euler(0f, yawDoModelo, 0f);
        transform.SetPositionAndRotation(gancho - rotacao * alcaLocal, rotacao);
    }

    // Coxa + canela de um lado: não muda com a pose, então serve para comparar o tamanho de dois esqueletos.
    static float ComprimentoDaPerna(System.Func<HumanBodyBones, Transform> osso)
    {
        Transform coxa = osso(HumanBodyBones.LeftUpperLeg), joelho = osso(HumanBodyBones.LeftLowerLeg), pe = osso(HumanBodyBones.LeftFoot);
        if (coxa == null || joelho == null || pe == null) return 0f;
        return Vector3.Distance(coxa.position, joelho.position) + Vector3.Distance(joelho.position, pe.position);
    }

    static Vector3 PontoMaisProximo(Vector3 a, Vector3 b, Vector3 p)
    {
        Vector3 ab = b - a;
        float t = Mathf.Clamp01(Vector3.Dot(p - a, ab) / Mathf.Max(ab.sqrMagnitude, 1e-6f));
        return a + ab * t;
    }

    static Transform BuscarFilho(Transform raiz, string nome)
    {
        foreach (Transform t in raiz.GetComponentsInChildren<Transform>(true))
            if (t.name == nome) return t;
        return null;
    }
}
