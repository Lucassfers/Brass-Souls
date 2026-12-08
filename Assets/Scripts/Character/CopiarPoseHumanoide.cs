using UnityEngine;

// Faz um modelo humanoide seguir a pose do Animator do personagem: troca o visual sem mexer no esqueleto que segura as armas.
[DefaultExecutionOrder(10000)]
public sealed class CopiarPoseHumanoide : MonoBehaviour
{
    [SerializeField] private Animator origem;
    [SerializeField] private Avatar avatarDestino;
    // Compensa a diferença de altura entre os tornozelos dos modelos.
    [SerializeField] private float ajusteAltura = 0f;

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
        Quaternion rotacaoInversa = Quaternion.Inverse(origem.transform.rotation);
        pose.bodyRotation = rotacaoInversa * pose.bodyRotation;
        pose.bodyPosition = rotacaoInversa * (pose.bodyPosition - origem.transform.position);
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
        // Os slots de armas ficam nas mãos antigas e precisam acompanhar as mãos visíveis.
        if (maoEsquerdaOrigem != null && maoEsquerdaDestino != null) maoEsquerdaOrigem.position = maoEsquerdaDestino.position;
        if (maoDireitaOrigem != null && maoDireitaDestino != null) maoDireitaOrigem.position = maoDireitaDestino.position;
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
