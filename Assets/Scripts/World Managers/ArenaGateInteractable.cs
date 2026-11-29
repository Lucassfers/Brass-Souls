using System.Collections;
using UnityEngine;
using Unity.Netcode;

// Portão da Colheita (entrada da arena do Guardião). Só cede à Lanterna de Éter:
// 1) erguer a lanterna desfaz as correntes de Éter; 2) o portão emperrado é empurrado e abre para dentro da arena.
// Segue o padrão da Caldeira da Ordem: objeto de rede na cena, só o host interage e escreve o estado.
public class ArenaGateInteractable : Interactable
{
    public static ArenaGateInteractable instance;

    [Header("Portão")]
    [SerializeField] int bossID = 0;
    [SerializeField] Transform folhaEsquerda;   // Folha_E: abre girando -Y
    [SerializeField] Transform folhaDireita;    // Folha_D: abre girando +Y
    [SerializeField] GameObject correntes;

    [Header("Jogador")]
    [SerializeField] Vector3 pontoDeEmpurrarLocal = new Vector3(0f, 0f, -0.4f);   // Socket_Empurrar do modelo
    [SerializeField] string animacaoEmpurrar = "Push_Gate_01";                    // tocada só se existir no Animator

    [Header("Textos")]
    [SerializeField] string textoSelado = "Examinar o selo";
    [SerializeField] string textoComLanterna = "Erguer a lanterna";
    [SerializeField] string textoDestrancado = "Empurrar o portão";
    [SerializeField] StoryLine[] falasSemLanterna;
    [SerializeField] StoryLine[] falasDesfazerSelo;
    [SerializeField] StoryLine[] falasEmpurrar;

    [Header("Lanterna na cintura do portador")]
    [SerializeField] LanternaNaCintura lanternaNaCinturaPrefab;

    public const ulong SemPortador = ulong.MaxValue;
    public NetworkVariable<ulong> portadorDaLanterna = new NetworkVariable<ulong>(SemPortador, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    LanternaNaCintura lanternaPresa;

    public NetworkVariable<bool> temLanterna = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> destrancado = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> aberto = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);

    public bool PrecisaDaLanterna => !temLanterna.Value && !destrancado.Value;

    protected override void Awake()
    {
        base.Awake();
        instance = this;
    }

    public override void OnNetworkSpawn()
    {
        base.OnNetworkSpawn();

        // Com o boss já desperto (save), o jogador já passou por aqui: o portão começa aberto e a névoa assume.
        if (IsOwner && BossJaDesperto())
        {
            destrancado.Value = true;
            aberto.Value = true;
        }

        temLanterna.OnValueChanged += OnTemLanternaChanged;
        destrancado.OnValueChanged += OnDestrancadoChanged;
        aberto.OnValueChanged += OnAbertoChanged;
        portadorDaLanterna.OnValueChanged += OnPortadorChanged;
        AplicarEstado();
        PrenderLanternaNoPortador();
    }

    public override void OnNetworkDespawn()
    {
        base.OnNetworkDespawn();

        temLanterna.OnValueChanged -= OnTemLanternaChanged;
        destrancado.OnValueChanged -= OnDestrancadoChanged;
        aberto.OnValueChanged -= OnAbertoChanged;
        portadorDaLanterna.OnValueChanged -= OnPortadorChanged;
        if (lanternaPresa != null) Destroy(lanternaPresa.gameObject);
        if (instance == this) instance = null;
    }

    private void OnPortadorChanged(ulong oldValue, ulong newValue)
    {
        PrenderLanternaNoPortador();
    }

    private void PrenderLanternaNoPortador()
    {
        if (lanternaPresa != null) Destroy(lanternaPresa.gameObject);
        if (portadorDaLanterna.Value != SemPortador && lanternaNaCinturaPrefab != null)
            StartCoroutine(PrenderQuandoOPortadorExistir(portadorDaLanterna.Value));
    }

    // Quem entra depois na sessão pode receber o portão antes do jogador portador.
    private IEnumerator PrenderQuandoOPortadorExistir(ulong id)
    {
        for (float t = 0f; t < 10f; t += Time.deltaTime)
        {
            if (NetworkManager.SpawnManager.SpawnedObjects.TryGetValue(id, out NetworkObject obj) && obj.TryGetComponent(out PlayerManager portador))
            {
                lanternaPresa = Instantiate(lanternaNaCinturaPrefab);
                lanternaPresa.Prender(portador);
                yield break;
            }
            yield return null;
        }
    }

    public override void Interact(PlayerManager player)
    {
        if (!player.IsOwner) return;
        base.Interact(player);

        if (!destrancado.Value)
        {
            if (!temLanterna.Value)
            {
                Falar(falasSemLanterna);
                StartCoroutine(ReabilitarAposFalas());   // pode voltar e tentar de novo
                return;
            }

            PosicionarJogador(player);
            Falar(falasDesfazerSelo);
            destrancado.Value = true;
            return;
        }

        if (!aberto.Value)
            StartCoroutine(EmpurrarDesarmado(player));
    }

    // Guarda as armas, empurra o portão com as mãos livres e volta a empunhá-las.
    // A troca de arma troca o Animator, por isso nunca acontece durante o empurrão.
    private IEnumerator EmpurrarDesarmado(PlayerManager player)
    {
        var rede = player.playerNetworkManager;
        int direita = rede.currentRightHandWeaponID.Value, esquerda = rede.currentLeftHandWeaponID.Value;
        int desarmado = WorldItemDatabase.Instance.unarmedWeapon.itemID;
        bool armado = direita != desarmado || esquerda != desarmado;

        PosicionarJogador(player);
        if (armado)
        {
            rede.currentRightHandWeaponID.Value = desarmado;
            rede.currentLeftHandWeaponID.Value = desarmado;
            TocarTrocaDeArma(player);
            yield return new WaitForSeconds(DuracaoTrocaDeArma);
            PosicionarJogador(player);
        }

        if (TemEstado(player.animator, animacaoEmpurrar))
            player.playerAnimatorManager.PlayTargetActionAnimation(animacaoEmpurrar, true);
        Falar(falasEmpurrar);
        aberto.Value = true;
        if (!armado) yield break;

        yield return new WaitForSeconds(DuracaoDaAbertura);
        rede.currentRightHandWeaponID.Value = direita;
        rede.currentLeftHandWeaponID.Value = esquerda;
        TocarTrocaDeArma(player);
    }

    // Mesmos parâmetros do PlayerEquipmentManager.SwitchRightWeapon (camada de cima, não prende o jogador).
    private static void TocarTrocaDeArma(PlayerManager player)
    {
        player.playerAnimatorManager.PlayTargetActionAnimation(AnimacaoTrocaDeArma, false, false, true, true);
    }

    const string AnimacaoTrocaDeArma = "Upperbody Override.Swap_Right_Weapon_01";
    const float DuracaoTrocaDeArma = 0.6f;   // straight_sword_main_equip_R_01

    // as animações de ação ficam na camada "Action Override", não na base: procurar em todas
    private static bool TemEstado(Animator animator, string estado)
    {
        if (animator == null) return false;
        int hash = Animator.StringToHash(estado);
        for (int camada = 0; camada < animator.layerCount; camada++)
            if (animator.HasState(camada, hash)) return true;
        return false;
    }

    private bool BossJaDesperto()
    {
        var awakened = WorldSaveGameManager.instance.currentCharacterData.bossesAwakened;
        return awakened.ContainsKey(bossID) && awakened[bossID];
    }

    private void PosicionarJogador(PlayerManager player)
    {
        player.characterController.enabled = false;
        player.transform.SetPositionAndRotation(transform.TransformPoint(pontoDeEmpurrarLocal), transform.rotation * Quaternion.Euler(0f, 180f, 0f));
        player.characterController.enabled = true;
    }

    private void Falar(StoryLine[] falas)
    {
        if (StoryUI.instance != null && falas != null && falas.Length > 0)
            StoryUI.instance.PlaySubtitles(falas);
    }

    private IEnumerator ReabilitarAposFalas()
    {
        yield return null;
        while (StoryUI.instance != null && StoryUI.instance.IsPlayingSubtitles) yield return null;
        if (!destrancado.Value) interactableCollider.enabled = true;
    }

    // Curva da abertura, casada com a animação Push_Gate_01: o gerador da animação usa esta mesma função para
    // as mãos acompanharem as folhas. Mudou aqui, regere a animação (ArtSource/Gate/tools/GatePushBuilder.cs).
    public const float DuracaoDaAbertura = 4.5f;
    public static float AnguloDaAbertura(float t)
    {
        if (t < 0.55f) return 0f;                                                                // mãos chegando
        if (t < 1.00f) return 1.2f * Suave((t - 0.55f) / 0.45f);                                 // começa a ceder
        if (t < 1.12f) return Mathf.Lerp(1.2f, 2.6f, Suave((t - 1.00f) / 0.12f));                // a ferrugem escorrega
        if (t < 2.15f) return Mathf.Lerp(2.6f, 5.0f, Suave((t - 1.12f) / 1.03f));                // esforço lento
        if (t < 2.75f) return 5.0f - 0.3f * Mathf.Sin(Mathf.PI * (t - 2.15f) / 0.60f);           // ele recua para tomar impulso
        if (t < 3.05f) { float u = (t - 2.75f) / 0.30f; return 5.0f + 9.0f * u * u; }            // o tranco
        float v = Mathf.Min((t - 3.05f) / 1.45f, 1f);                                            // embalo: sai a 60°/s e para em 80°
        return (2f * v * v * v - 3f * v * v + 1f) * 14f + (v * v * v - 2f * v * v + v) * 60f * 1.45f + (-2f * v * v * v + 3f * v * v) * 80f;
    }

    static float Suave(float x)
    {
        x = Mathf.Clamp01(x);
        return x * x * (3f - 2f * x);
    }

    private void AplicarEstado()
    {
        if (correntes != null) correntes.SetActive(!destrancado.Value);
        GirarFolhas(aberto.Value ? AnguloDaAbertura(DuracaoDaAbertura) : 0f);
        interactableCollider.enabled = !aberto.Value;
        AtualizarTexto();
    }

    private void AtualizarTexto()
    {
        interactableText = destrancado.Value ? textoDestrancado : (temLanterna.Value ? textoComLanterna : textoSelado);
    }

    private void GirarFolhas(float angulo)
    {
        if (folhaEsquerda != null) folhaEsquerda.localRotation = Quaternion.Euler(0f, -angulo, 0f);
        if (folhaDireita != null) folhaDireita.localRotation = Quaternion.Euler(0f, angulo, 0f);
    }

    private void OnTemLanternaChanged(bool oldValue, bool newValue)
    {
        AtualizarTexto();
    }

    private void OnDestrancadoChanged(bool oldValue, bool newValue)
    {
        AtualizarTexto();
        if (newValue) StartCoroutine(DesfazerCorrentes());
    }

    private void OnAbertoChanged(bool oldValue, bool newValue)
    {
        if (!newValue) return;
        StartCoroutine(AbrirFolhas());
        AudioDoJogo.TocarEm(AudioDoJogo.Sons ? AudioDoJogo.Sons.portaoAbrindo : null, transform.position + Vector3.up * 2f, 1f, .03f);
    }

    private IEnumerator DesfazerCorrentes()
    {
        if (correntes != null && correntes.activeSelf)
        {
            Transform t = correntes.transform;
            Vector3 escala = t.localScale;
            for (float tempo = 0f; tempo < 1.4f; tempo += Time.deltaTime)
            {
                float k = tempo / 1.4f;
                t.localScale = escala * (1f - k * k) + Random.insideUnitSphere * 0.015f * (1f - k);   // tremem e se desfazem
                yield return null;
            }
            correntes.SetActive(false);
            t.localScale = escala;
        }

        // Religar o gatilho com o jogador dentro dispara um novo OnTriggerEnter: aparece "Empurrar o portão".
        if (!aberto.Value) interactableCollider.enabled = true;
    }

    private IEnumerator AbrirFolhas()
    {
        interactableCollider.enabled = false;
        for (float t = 0f; t < DuracaoDaAbertura; t += Time.deltaTime)
        {
            GirarFolhas(AnguloDaAbertura(t));
            yield return null;
        }
        GirarFolhas(AnguloDaAbertura(DuracaoDaAbertura));
    }

    private void OnDrawGizmosSelected()
    {
        Vector3 ponto = transform.TransformPoint(pontoDeEmpurrarLocal);
        Gizmos.color = Color.cyan;
        Gizmos.DrawWireSphere(ponto, 0.3f);
        Gizmos.DrawLine(ponto, ponto + transform.rotation * Vector3.back);
    }
}
