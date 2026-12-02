using System.Collections;
using System.Collections.Generic;
using Unity.Netcode;
using UnityEngine;
using UnityEngine.SceneManagement;

// Objeto quebrável do cenário (barris, caixas, velas): o JOGADOR quebra rolando contra ele ou acertando com a arma;
// o BOSS quebra passando por cima (o servidor decide e avisa todos pelo AICharacterNetworkManager).
// NÃO É UM NetworkObject: CADA MÁQUINA TEM O PRÓPRIO OBJETO DA CENA E TODAS CHEGAM AO MESMO ID
// (NOME DA CENA + POSIÇÃO NO MUNDO). QUEM QUEBRA AVISA O SERVIDOR PELO PlayerNetworkManager E O SERVIDOR REPASSA A TODOS.
// O OBJETO NÃO É DESATIVADO NEM DESTRUÍDO: SÓ OS RENDERERS E COLLIDERS DELE SÃO DESLIGADOS.
public class BreakableObject : MonoBehaviour
{
    public enum BreakSource { Roll, Weapon }

    [Header("Como quebra")]
    [SerializeField] bool quebraAoRolar = true;
    [SerializeField] bool quebraComArma = true;
    [Tooltip("O boss quebra o objeto ao passar por cima dele (decidido no servidor).")]
    [SerializeField] bool quebraComBoss = true;

    public bool QuebraComBoss => quebraComBoss;

    [Tooltip("Objetos desativados junto com a quebra (ex.: o fogo, a luz e a fumaça de um braseiro).")]
    [SerializeField] GameObject[] desligarAoQuebrar;

    [Header("Efeitos")]
    [SerializeField] GameObject particulasPrefab;
    [SerializeField] float duracaoParticulas = 3f;
    [Tooltip("Vazio = usa os sons de quebra de madeira da Biblioteca de Sons.")]
    [SerializeField] AudioClip[] sonsDeQuebra;
    [Range(0, 1)] [SerializeField] float volume = .9f;

    // os clipes de madeira têm 4-6 s de detritos: corta cedo e varia para não soar repetido
    const float DuracaoMaxSomQuebra = 1.1f;
    const float InicioMaxSomQuebra = .05f;
    const float VariacaoTomQuebra = .15f;
    static AudioClip ultimoSomDeQuebra;
    static float ultimaQuebraComSom = -10f;

    [Header("Pedaços")]
    [Tooltip("Vazio = cubos simples com o material do próprio objeto.")]
    [SerializeField] GameObject pedacoPrefab;
    [SerializeField] int quantidadeDePedacos = 5;
    [SerializeField] float forcaDosPedacos = 3.5f;
    [SerializeField] float tempoDeVidaDosPedacos = 4f;
    [SerializeField] float tempoEncolhendo = .6f;

    // A TÁBUA DA SYNTY (SM_Gen_Prop_Plank_01) TEM ~1.7m DE COMPRIMENTO
    const float ComprimentoDaTabua = 1.7f;
    const int CamadaIgnoreRaycast = 2;

    static readonly Dictionary<int, BreakableObject> porId = new Dictionary<int, BreakableObject>();
    static readonly Dictionary<Collider, BreakableObject> porCollider = new Dictionary<Collider, BreakableObject>();
    // IDS QUE O SERVIDOR JÁ CONFIRMOU COMO QUEBRADOS (NO SERVIDOR É A FONTE DA VERDADE; NOS CLIENTES É O QUE CHEGOU POR REDE)
    static readonly HashSet<int> quebradosConfirmados = new HashSet<int>();

    public int Id { get; private set; }
    public bool IsBroken { get; private set; }

    Renderer[] renderers;
    Collider[] colliders;
    bool registrado;

    // O PROJETO PODE ENTRAR NO PLAY SEM RECARREGAR O DOMÍNIO: OS ESTÁTICOS SÃO ZERADOS AQUI A CADA PLAY
    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
    static void ResetarEstaticos()
    {
        porId.Clear();
        porCollider.Clear();
        quebradosConfirmados.Clear();
        SceneManager.sceneLoaded -= AoCarregarCena;
        SceneManager.sceneLoaded += AoCarregarCena;
    }

    // VOLTAR AO MENU ENCERRA A SESSÃO: A PRÓXIMA PARTIDA COMEÇA COM TUDO INTEIRO
    static void AoCarregarCena(Scene cena, LoadSceneMode modo)
    {
        if (cena.buildIndex == 0)
            quebradosConfirmados.Clear();
    }

    void Awake()
    {
        renderers = GetComponentsInChildren<Renderer>(true);
        colliders = GetComponentsInChildren<Collider>(true);
        Id = CalcularId();

        if (porId.TryGetValue(Id, out BreakableObject outro) && outro != null && outro != this)
        {
            Debug.LogWarning("[BreakableObject] Id duplicado (" + Id + ") entre '" + name + "' e '" + outro.name +
                "'. Dois quebráveis na mesma posição não sincronizam direito em multiplayer.", this);
        }
        else
        {
            porId[Id] = this;
            registrado = true;
        }

        foreach (Collider c in colliders)
        {
            if (c != null)
                porCollider[c] = this;
        }
    }

    void Start()
    {
        // JÁ FOI QUEBRADO NESTA SESSÃO (ENTROU DEPOIS OU A CENA FOI RECARREGADA): SOME SEM EFEITOS
        if (!IsBroken && quebradosConfirmados.Contains(Id))
            Quebrar(transform.position, false);
    }

    void OnDestroy()
    {
        if (registrado && porId.TryGetValue(Id, out BreakableObject atual) && atual == this)
            porId.Remove(Id);

        if (colliders != null)
        {
            foreach (Collider c in colliders)
            {
                if (c != null && porCollider.TryGetValue(c, out BreakableObject dono) && dono == this)
                    porCollider.Remove(c);
            }
        }
    }

    // FNV-1a 32 BITS DO NOME DA CENA + POSIÇÃO EM CENTÍMETROS (string.GetHashCode MUDA ENTRE PROCESSOS)
    int CalcularId()
    {
        unchecked
        {
            uint hash = 2166136261;
            string cena = gameObject.scene.name ?? string.Empty;
            foreach (char ch in cena)
            {
                hash = (hash ^ (byte)(ch & 0xFF)) * 16777619;
                hash = (hash ^ (byte)(ch >> 8)) * 16777619;
            }

            Vector3 pos = transform.position;
            hash = MisturarInt(hash, Mathf.RoundToInt(pos.x * 100f));
            hash = MisturarInt(hash, Mathf.RoundToInt(pos.y * 100f));
            hash = MisturarInt(hash, Mathf.RoundToInt(pos.z * 100f));
            return (int)hash;
        }
    }

    static uint MisturarInt(uint hash, int valor)
    {
        unchecked
        {
            uint v = (uint)valor;
            for (int i = 0; i < 4; i++)
            {
                hash = (hash ^ (byte)(v >> (i * 8))) * 16777619;
            }
            return hash;
        }
    }

    // ---------------------------------------------------------------- API

    public static bool TryGetFromCollider(Collider collider, out BreakableObject breakable)
    {
        breakable = null;
        if (collider == null)
            return false;

        return porCollider.TryGetValue(collider, out breakable) && breakable != null;
    }

    // CHAMADO SÓ NA MÁQUINA DO JOGADOR QUE QUEBROU: QUEBRA NA HORA AQUI E AVISA O SERVIDOR
    public void RequestBreak(PlayerManager quebrador, Vector3 origem, BreakSource fonte)
    {
        if (IsBroken)
            return;

        if (fonte == BreakSource.Roll && !quebraAoRolar)
            return;

        if (fonte == BreakSource.Weapon && !quebraComArma)
            return;

        if (quebrador == null || !quebrador.IsOwner)
            return;

        Quebrar(origem, true);

        if (NetworkManager.Singleton != null && NetworkManager.Singleton.IsListening)
            quebrador.playerNetworkManager.NotifyServerOfBreakableBrokenServerRpc(Id, origem);
        else
            quebradosConfirmados.Add(Id);
    }

    // TETO DEFENSIVO: NENHUMA CENA TEM TANTOS QUEBRÁVEIS; IMPEDE UM CLIENTE DE INFLAR A LISTA DE SINCRONIA
    const int MaximoDeQuebrados = 1024;

    // SERVIDOR: MARCA COMO QUEBRADO. FALSE SE JÁ ESTAVA (OUTRO JOGADOR QUEBROU ANTES).
    // O HOST SEMPRE TEM A CENA CARREGADA: ID DESCONHECIDO É IGNORADO
    public static bool ServerTryMarkBroken(int id)
    {
        if (!porId.ContainsKey(id))
            return false;

        if (quebradosConfirmados.Count >= MaximoDeQuebrados)
            return false;

        return quebradosConfirmados.Add(id);
    }

    // CLIENTES (E HOST): O SERVIDOR CONFIRMOU A QUEBRA. IDEMPOTENTE: QUEM JÁ QUEBROU LOCALMENTE NÃO REPETE OS EFEITOS
    public static void ApplyBreakFromNetwork(int id, Vector3 origem)
    {
        quebradosConfirmados.Add(id);

        if (porId.TryGetValue(id, out BreakableObject breakable) && breakable != null && !breakable.IsBroken)
            breakable.Quebrar(origem, true);
    }

    public static int[] GetConfirmedBrokenIds()
    {
        int[] ids = new int[quebradosConfirmados.Count];
        quebradosConfirmados.CopyTo(ids);
        return ids;
    }

    // QUEM ENTROU NA SESSÃO RECEBE O QUE JÁ ESTAVA QUEBRADO: SOME SEM EFEITOS
    public static void ApplyBrokenSync(int[] ids)
    {
        if (ids == null)
            return;

        foreach (int id in ids)
        {
            quebradosConfirmados.Add(id);

            if (porId.TryGetValue(id, out BreakableObject breakable) && breakable != null && !breakable.IsBroken)
                breakable.Quebrar(breakable.transform.position, false);
        }
    }

    // ---------------------------------------------------------------- quebra

    void Quebrar(Vector3 origem, bool comEfeitos)
    {
        if (IsBroken)
            return;

        IsBroken = true;

        Bounds limites = CalcularLimites();

        if (desligarAoQuebrar != null)
        {
            foreach (GameObject extra in desligarAoQuebrar)
            {
                if (extra != null)
                    extra.SetActive(false);
            }
        }

        foreach (Renderer r in renderers)
        {
            if (r != null)
                r.enabled = false;
        }

        foreach (Collider c in colliders)
        {
            if (c != null)
                c.enabled = false;
        }

        if (!comEfeitos)
            return;

        Vector3 centro = limites.center;

        if (particulasPrefab != null)
        {
            GameObject fx = Instantiate(particulasPrefab, centro, Quaternion.identity);
            Destroy(fx, duracaoParticulas);
        }

        AudioClip[] clips = sonsDeQuebra != null && sonsDeQuebra.Length > 0
            ? sonsDeQuebra
            : (AudioDoJogo.Sons != null ? AudioDoJogo.Sons.quebraMadeira : null);
        AudioClip clip = AudioDoJogo.Sortear(clips);
        if (clips != null && clips.Length > 1 && clip == ultimoSomDeQuebra)
            clip = clips[(System.Array.IndexOf(clips, clip) + 1) % clips.Length];
        ultimoSomDeQuebra = clip;

        // várias quebras em sequência não podem somar caudas no volume cheio
        float desdeAnterior = Time.time - ultimaQuebraComSom;
        ultimaQuebraComSom = Time.time;
        float volumeFinal = volume * (desdeAnterior < .25f ? .45f : desdeAnterior < .6f ? .7f : 1f);

        AudioDoJogo.TocarEm(clip, centro, volumeFinal, VariacaoTomQuebra, DuracaoMaxSomQuebra, InicioMaxSomQuebra);

        if (quantidadeDePedacos > 0 && isActiveAndEnabled)
            StartCoroutine(SoltarPedacos(limites, origem));
    }

    Bounds CalcularLimites()
    {
        bool temLimite = false;
        Bounds limites = new Bounds(transform.position, Vector3.one * .5f);

        foreach (Renderer r in renderers)
        {
            // OBJETO DESATIVADO (EX.: O FRASCO QUEBRADO QUE A HISTÓRIA LIGA DEPOIS) NÃO TEM LIMITE VÁLIDO.
            // RENDERER NO STATIC BATCHING DEVOLVE O LIMITE DA MALHA COMBINADA (DEZENAS DE METROS) E GERAVA PEDAÇOS GIGANTES
            if (r == null || !r.enabled || !r.gameObject.activeInHierarchy || r is ParticleSystemRenderer || r.isPartOfStaticBatch)
                continue;

            if (!temLimite)
            {
                limites = r.bounds;
                temLimite = true;
            }
            else
            {
                limites.Encapsulate(r.bounds);
            }
        }

        // OS COLLIDERS (AINDA LIGADOS AQUI) DÃO O TAMANHO REAL DO OBJETO: ENTRAM NO LIMITE TAMBÉM
        foreach (Collider c in colliders)
        {
            if (c == null || !c.enabled || c.isTrigger || !c.gameObject.activeInHierarchy)
                continue;

            if (!temLimite)
            {
                limites = c.bounds;
                temLimite = true;
            }
            else
            {
                limites.Encapsulate(c.bounds);
            }
        }

        // TETO DE SEGURANÇA: NENHUM QUEBRÁVEL DA CENA PASSA DISSO; UM LIMITE ERRADO NUNCA MAIS VIRA UM BLOCO GIGANTE
        Vector3 tamanho = limites.size;
        limites.size = new Vector3(Mathf.Min(tamanho.x, TamanhoMaximoDoLimite), Mathf.Min(tamanho.y, TamanhoMaximoDoLimite), Mathf.Min(tamanho.z, TamanhoMaximoDoLimite));

        return limites;
    }

    const float TamanhoMaximoDoLimite = 4f;

    IEnumerator SoltarPedacos(Bounds limites, Vector3 origem)
    {
        Vector3 centro = limites.center;
        float maiorLado = Mathf.Max(limites.size.x, Mathf.Max(limites.size.y, limites.size.z));
        maiorLado = Mathf.Max(maiorLado, .1f);

        Vector3 direcao = centro - origem;
        direcao.y = 0;
        direcao = direcao.sqrMagnitude > .0001f ? direcao.normalized : Vector3.zero;

        Material material = null;
        foreach (Renderer r in renderers)
        {
            if (r != null && r.sharedMaterial != null)
            {
                material = r.sharedMaterial;
                break;
            }
        }

        List<Collider> collidersDosJogadores = ColetarCollidersDosJogadores();
        List<Transform> pedacos = new List<Transform>();
        float tempoTotal = tempoDeVidaDosPedacos + tempoEncolhendo;

        for (int i = 0; i < quantidadeDePedacos; i++)
        {
            Vector3 posicao = new Vector3(
                Random.Range(limites.min.x, limites.max.x),
                Random.Range(limites.min.y, limites.max.y),
                Random.Range(limites.min.z, limites.max.z));

            GameObject pedaco = CriarPedaco(posicao, maiorLado, material);
            if (pedaco == null)
                continue;

            PrepararPedaco(pedaco, collidersDosJogadores);

            Rigidbody corpo = pedaco.GetComponent<Rigidbody>();
            if (corpo == null)
                corpo = pedaco.AddComponent<Rigidbody>();

            corpo.isKinematic = false;
            corpo.mass = .5f;
            corpo.interpolation = RigidbodyInterpolation.Interpolate;
            Vector3 impulso = (direcao + Vector3.up + Random.insideUnitSphere * .6f) * forcaDosPedacos;
            corpo.AddForce(impulso, ForceMode.VelocityChange);
            corpo.AddTorque(Random.insideUnitSphere * forcaDosPedacos * 2f, ForceMode.VelocityChange);

            // SEGURANÇA: SE ESTE OBJETO FOR DESTRUÍDO (TROCA DE CENA) A COROUTINE PARA, MAS O PEDAÇO SOME MESMO ASSIM
            Destroy(pedaco, tempoTotal + .5f);
            pedacos.Add(pedaco.transform);
        }

        yield return new WaitForSeconds(tempoDeVidaDosPedacos);

        List<Vector3> escalas = new List<Vector3>();
        foreach (Transform p in pedacos)
            escalas.Add(p != null ? p.localScale : Vector3.zero);

        for (float t = 0; t < tempoEncolhendo; t += Time.deltaTime)
        {
            float k = 1f - t / tempoEncolhendo;
            for (int i = 0; i < pedacos.Count; i++)
            {
                if (pedacos[i] != null)
                    pedacos[i].localScale = escalas[i] * k;
            }
            yield return null;
        }

        foreach (Transform p in pedacos)
        {
            if (p != null)
                Destroy(p.gameObject);
        }
    }

    GameObject CriarPedaco(Vector3 posicao, float maiorLado, Material material)
    {
        Quaternion rotacao = Random.rotation;

        if (pedacoPrefab != null)
        {
            GameObject pedaco = Instantiate(pedacoPrefab, posicao, rotacao);
            float escala = maiorLado * .5f / ComprimentoDaTabua;
            pedaco.transform.localScale = Vector3.Scale(pedacoPrefab.transform.localScale, Vector3.one * escala);
            return pedaco;
        }

        GameObject cubo = GameObject.CreatePrimitive(PrimitiveType.Cube);
        cubo.name = name + " (pedaço)";
        cubo.transform.SetPositionAndRotation(posicao, rotacao);
        float lado = maiorLado * .25f;
        cubo.transform.localScale = new Vector3(lado, lado * .35f, lado * .7f);

        Renderer render = cubo.GetComponent<Renderer>();
        if (render != null && material != null)
            render.sharedMaterial = material;

        return cubo;
    }

    // PEDAÇOS NÃO ATRAPALHAM A MIRA/CÂMERA E NÃO EMPURRAM NEM PRENDEM OS JOGADORES
    static void PrepararPedaco(GameObject pedaco, List<Collider> collidersDosJogadores)
    {
        foreach (Transform t in pedaco.GetComponentsInChildren<Transform>(true))
            t.gameObject.layer = CamadaIgnoreRaycast;

        foreach (Collider c in pedaco.GetComponentsInChildren<Collider>(true))
        {
            // MeshCollider NÃO CONVEXO NÃO FUNCIONA COM RIGIDBODY DINÂMICO
            if (c is MeshCollider malha)
                malha.convex = true;

            foreach (Collider doJogador in collidersDosJogadores)
            {
                if (doJogador != null)
                    Physics.IgnoreCollision(c, doJogador, true);
            }
        }
    }

    static List<Collider> ColetarCollidersDosJogadores()
    {
        List<Collider> lista = new List<Collider>();
        if (WorldGameSessionManager.instance == null)
            return lista;

        foreach (PlayerManager jogador in WorldGameSessionManager.instance.players)
        {
            if (jogador == null)
                continue;

            if (jogador.characterController != null)
                lista.Add(jogador.characterController);

            lista.AddRange(jogador.GetComponentsInChildren<Collider>(true));
        }

        return lista;
    }
}
