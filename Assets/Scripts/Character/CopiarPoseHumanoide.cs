using UnityEngine;

// Faz um modelo humanoide seguir a pose do Animator do personagem: troca o visual sem mexer no esqueleto que segura as armas.
[DefaultExecutionOrder(10000)]
public sealed class CopiarPoseHumanoide : MonoBehaviour
{
    [SerializeField] private Animator origem;
    [SerializeField] private Avatar avatarDestino;
    // Compensa a diferença de altura entre os tornozelos dos modelos.
    [SerializeField] private float ajusteAltura = 0f;

    // Caído (morto), alinhar pelos pés deixa o tronco no ar: as pernas do visual são mais longas e, dobradas, o sustentam.
    // Então, conforme o corpo deita, o tronco do visual passa a encostar no chão real.
    [Header("Caído")]
    [SerializeField] private float raioDoTronco = 0.2f;    // do osso até a superfície da malha (armadura incluída)
    [SerializeField] private float raioDaCabeca = 0.15f;
    [SerializeField] private float duracaoParaDeitar = 0.6f;
    [SerializeField] private LayerMask camadasDoChao = ~0;

    private static readonly RaycastHit[] acertos = new RaycastHit[8];
    private CharacterManager personagem;
    private Transform cabecaOrigem;
    private Transform peitoDestino;
    private Transform cabecaDestino;
    private float pesoCaido;

    private HumanPoseHandler leitor;
    private HumanPoseHandler escritor;
    private HumanPose pose;
    private Transform quadrilOrigem;
    private Transform quadrilDestino;
    private Transform peEsquerdoOrigem;
    private Transform peDireitoOrigem;
    private Transform peEsquerdoDestino;
    private Transform peDireitoDestino;
    private Transform maoEsquerdaOrigem;
    private Transform maoDireitaOrigem;
    private Transform maoEsquerdaDestino;
    private Transform maoDireitaDestino;

    private void OnEnable()
    {
        if (origem == null) origem = transform.parent.GetComponentInParent<Animator>();
        if (origem == null || origem.avatar == null || avatarDestino == null)
        {
            Debug.LogWarning($"{name}: CopiarPoseHumanoide sem Animator de origem ou avatar.", this);
            enabled = false;
            return;
        }
        leitor = new HumanPoseHandler(origem.avatar, origem.transform);
        escritor = new HumanPoseHandler(avatarDestino, transform);
        quadrilOrigem = origem.GetBoneTransform(HumanBodyBones.Hips);
        peEsquerdoOrigem = origem.GetBoneTransform(HumanBodyBones.LeftFoot);
        peDireitoOrigem = origem.GetBoneTransform(HumanBodyBones.RightFoot);
        maoEsquerdaOrigem = origem.GetBoneTransform(HumanBodyBones.LeftHand);
        maoDireitaOrigem = origem.GetBoneTransform(HumanBodyBones.RightHand);
        cabecaOrigem = origem.GetBoneTransform(HumanBodyBones.Head);
        personagem = GetComponentInParent<CharacterManager>();
        peitoDestino = OssoVisivel(HumanBodyBones.Chest);
        cabecaDestino = OssoVisivel(HumanBodyBones.Head);
        pesoCaido = 0f;
        quadrilDestino = null;
        peEsquerdoDestino = null;
        peDireitoDestino = null;
        maoEsquerdaDestino = null;
        maoDireitaDestino = null;
        foreach (HumanBone osso in avatarDestino.humanDescription.human)
        {
            if (osso.humanName == "Hips") quadrilDestino = AcharOsso(transform, osso.boneName);
            else if (osso.humanName == "LeftFoot") peEsquerdoDestino = AcharOsso(transform, osso.boneName);
            else if (osso.humanName == "RightFoot") peDireitoDestino = AcharOsso(transform, osso.boneName);
            else if (osso.humanName == "LeftHand") maoEsquerdaDestino = AcharOsso(transform, osso.boneName);
            else if (osso.humanName == "RightHand") maoDireitaDestino = AcharOsso(transform, osso.boneName);
        }
    }

    private void OnDisable()
    {
        leitor?.Dispose();
        escritor?.Dispose();
        leitor = null;
        escritor = null;
    }

    private void LateUpdate()
    {
        leitor.GetHumanPose(ref pose);
        // A pose vem no espaço do pai do Animator de origem e é aplicada no espaço do pai deste esqueleto.
        // Convertendo pelos pais, o visual acompanha o giro mesmo quando o Animator está dentro de um objeto girado.
        Transform paiOrigem = origem.transform.parent;
        Transform paiDestino = transform.parent;
        Quaternion rotacaoMundo = (paiOrigem != null ? paiOrigem.rotation : Quaternion.identity) * pose.bodyRotation;
        Vector3 posicaoMundo = paiOrigem != null ? paiOrigem.TransformPoint(pose.bodyPosition) : pose.bodyPosition;
        pose.bodyRotation = (paiDestino != null ? Quaternion.Inverse(paiDestino.rotation) : Quaternion.identity) * rotacaoMundo;
        pose.bodyPosition = paiDestino != null ? paiDestino.InverseTransformPoint(posicaoMundo) : posicaoMundo;
        escritor.SetHumanPose(ref pose);
        // A pose vem em escala humana normalizada; o quadril é ancorado no do esqueleto que segura as armas.
        if (quadrilOrigem != null && quadrilDestino != null) quadrilDestino.position = quadrilOrigem.position;
        if (quadrilDestino != null && peEsquerdoOrigem != null && peDireitoOrigem != null &&
            peEsquerdoDestino != null && peDireitoDestino != null)
        {
            float alturaOrigem = Mathf.Min(peEsquerdoOrigem.position.y, peDireitoOrigem.position.y);
            float alturaDestino = Mathf.Min(peEsquerdoDestino.position.y, peDireitoDestino.position.y);
            quadrilDestino.position += Vector3.up * (alturaOrigem - alturaDestino + ajusteAltura);
        }
        EncostarTroncoNoChaoSeCaido();
        // Os slots de armas ficam nas mãos antigas e precisam acompanhar as mãos visíveis.
        if (maoEsquerdaOrigem != null && maoEsquerdaDestino != null) maoEsquerdaOrigem.position = maoEsquerdaDestino.position;
        if (maoDireitaOrigem != null && maoDireitaDestino != null) maoDireitaOrigem.position = maoDireitaDestino.position;
    }

    private void EncostarTroncoNoChaoSeCaido()
    {
        bool morto = personagem != null && personagem.isDead.Value;
        pesoCaido = Mathf.MoveTowards(pesoCaido, morto ? 1f : 0f, Time.deltaTime / Mathf.Max(0.01f, duracaoParaDeitar));
        if (pesoCaido <= 0f || quadrilOrigem == null || cabecaOrigem == null || quadrilDestino == null) return;

        // 0 com o tronco de pé, 1 deitado: assim a queda da animação de morte não puxa o corpo para baixo antes da hora.
        float vertical = Vector3.Dot((cabecaOrigem.position - quadrilOrigem.position).normalized, Vector3.up);
        float peso = pesoCaido * (1f - Mathf.InverseLerp(0.25f, 0.6f, vertical));
        if (peso <= 0f || !AcharChao(out float chao)) return;

        float maisBaixo = quadrilDestino.position.y - raioDoTronco;
        if (peitoDestino != null) maisBaixo = Mathf.Min(maisBaixo, peitoDestino.position.y - raioDoTronco);
        if (cabecaDestino != null) maisBaixo = Mathf.Min(maisBaixo, cabecaDestino.position.y - raioDaCabeca);
        quadrilDestino.position += Vector3.up * ((chao - maisBaixo) * peso);
    }

    // Chão logo abaixo do quadril visível, ignorando os colisores do próprio personagem.
    private bool AcharChao(out float altura)
    {
        altura = 0f;
        Vector3 inicio = quadrilDestino.position + Vector3.up * 1f;
        int total = Physics.RaycastNonAlloc(inicio, Vector3.down, acertos, 4f, camadasDoChao, QueryTriggerInteraction.Ignore);
        float melhor = float.MaxValue;
        for (int i = 0; i < total; i++)
        {
            if (personagem != null && acertos[i].collider.transform.IsChildOf(personagem.transform)) continue;
            if (acertos[i].distance < melhor)
            {
                melhor = acertos[i].distance;
                altura = acertos[i].point.y;
            }
        }
        return melhor < float.MaxValue;
    }

    // Osso do modelo visível equivalente ao osso humanoide pedido (null se o avatar não o tiver).
    // Quem precisa prender algo no corpo que aparece na tela (ex.: lanterna na cintura) usa este, não o esqueleto de origem.
    public Transform OssoVisivel(HumanBodyBones osso)
    {
        if (avatarDestino == null || osso < 0 || osso >= HumanBodyBones.LastBone) return null;
        string nomeHumano = HumanTrait.BoneName[(int)osso];
        foreach (HumanBone humano in avatarDestino.humanDescription.human)
            if (humano.humanName == nomeHumano) return AcharOsso(transform, humano.boneName);
        return null;
    }

    private static Transform AcharOsso(Transform raiz, string nome)
    {
        if (raiz.name == nome) return raiz;
        foreach (Transform filho in raiz)
        {
            Transform achado = AcharOsso(filho, nome);
            if (achado != null) return achado;
        }
        return null;
    }
}
