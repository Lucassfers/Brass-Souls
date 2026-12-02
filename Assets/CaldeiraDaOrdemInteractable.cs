using UnityEngine;
using System.Collections;
using System.Collections.Generic;
using Unity.Netcode;

public class CaldeiraDaOrdemInteractable : Interactable
{
    [Header("Caldeira Da Ordem Info")]
    [SerializeField] int caldeiraDaOrdemID;
    public NetworkVariable<bool> isActivated = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);

    [Header("VFX")]
    [SerializeField] GameObject activatedParticles;
    [SerializeField] CaldeiraVisual caldeiraVisual;

    [SerializeField] Vector3 pontoDeAtivacaoLocal = new Vector3(0.213056f, 0f, 1.009177f);
    [SerializeField] float yawDeAtivacaoLocal = 181f;

    [Header("Renascimento")]
    [SerializeField] AudioClip somRenascimento;
    [SerializeField] float volumeRenascimento = 0.8f;
    [SerializeField] float duracaoSomRenascimento = 1.8f;

    // caldeiras presentes na cena, por ID, para o respawn achar a última usada
    static readonly Dictionary<int, CaldeiraDaOrdemInteractable> caldeirasNaCena = new Dictionary<int, CaldeiraDaOrdemInteractable>();

    [Header("Interaction Text")]
    [SerializeField] string unactivatedInteractionText = "Restaurar a Ordem";
    [SerializeField] string activatedInteractionText = "Descansar";

    protected override void Awake()
    {
        base.Awake();

        if (caldeiraVisual == null)
            caldeiraVisual = GetComponentInChildren<CaldeiraVisual>();
    }

    protected override void Start()
    {
        base.Start();

        if (IsOwner)
        {
            if (WorldSaveGameManager.instance.currentCharacterData.caldeirasDaOrdemActivated.ContainsKey(caldeiraDaOrdemID))
            {
                isActivated.Value = WorldSaveGameManager.instance.currentCharacterData.caldeirasDaOrdemActivated[caldeiraDaOrdemID];
            }
            else
            {
                isActivated.Value = false;
            }

            if (caldeiraVisual != null) caldeiraVisual.SetLit(isActivated.Value, true);
            if (activatedParticles != null) activatedParticles.SetActive(isActivated.Value);
        }
    }

    public override void OnNetworkSpawn()
    {
        base.OnNetworkSpawn();

        if (!IsOwner)
        {
            if (caldeiraVisual != null) caldeiraVisual.SetLit(isActivated.Value, true);
            if (activatedParticles != null) activatedParticles.SetActive(isActivated.Value);
        }
        
        isActivated.OnValueChanged += OnIsActivatedChanged;
        caldeirasNaCena[caldeiraDaOrdemID] = this;
    }

    public override void OnNetworkDespawn()
    {
        base.OnNetworkDespawn();

        if (caldeirasNaCena.TryGetValue(caldeiraDaOrdemID, out var registrada) && registrada == this)
            caldeirasNaCena.Remove(caldeiraDaOrdemID);

        isActivated.OnValueChanged -= OnIsActivatedChanged;
    }

    private void RestaurarCaldeiraDaOrdem(PlayerManager player)
    {
        isActivated.Value = true;

        if (WorldSaveGameManager.instance.currentCharacterData.caldeirasDaOrdemActivated.ContainsKey(caldeiraDaOrdemID))
            WorldSaveGameManager.instance.currentCharacterData.caldeirasDaOrdemActivated.Remove(caldeiraDaOrdemID);

        WorldSaveGameManager.instance.currentCharacterData.caldeirasDaOrdemActivated.Add(caldeiraDaOrdemID, true);
        WorldSaveGameManager.instance.currentCharacterData.ultimaCaldeiraDaOrdemID = caldeiraDaOrdemID;

        PosicionarJogador(player);

        player.playerAnimatorManager.PlayTargetActionAnimation("Activate_Caldeira_Da_Ordem_01", true);
        PlayerUIManager.instance.playerUIPopUpManager.SendCaldeiraRestoredPopUp("CALDEIRA DA ORDEM RESTAURADA");

        StartCoroutine(WaitForAnimationAndPopUpThenRestoreCollider());
    }

    private void DescansarAtCaldeiraDaOrdem(PlayerManager player)
    {
        Debug.Log("Descansando na Caldeira da Ordem");

        interactableCollider.enabled = true; //TEMPORARIO
        WorldSaveGameManager.instance.currentCharacterData.ultimaCaldeiraDaOrdemID = caldeiraDaOrdemID;
        player.playerNetworkManager.currentHealth.Value = player.playerNetworkManager.maxHealth.Value;
        player.playerNetworkManager.currentStamina.Value = player.playerNetworkManager.maxStamina.Value;

        WorldAIManager.instance.ResetAllCharacters();
    }

    // Coloca o jogador em frente à caldeira, no ponto da animação de ativação.
    public void PosicionarJogador(PlayerManager player)
    {
        player.characterController.enabled = false;
        player.transform.SetPositionAndRotation(transform.TransformPoint(pontoDeAtivacaoLocal),
            transform.rotation * Quaternion.Euler(0f, yawDeAtivacaoLocal, 0f));
        player.characterController.enabled = true;
    }

    public static bool TentarPegarCaldeira(int id, out CaldeiraDaOrdemInteractable caldeira)
    {
        return caldeirasNaCena.TryGetValue(id, out caldeira) && caldeira != null;
    }

    public void TocarEfeitoDeRenascimento()
    {
        if (caldeiraVisual != null) caldeiraVisual.RajadaDeRenascimento();
        if (somRenascimento != null) StartCoroutine(TocarSomDeRenascimento());
    }

    private IEnumerator TocarSomDeRenascimento()
    {
        GameObject objetoSom = new GameObject("Vapor de renascimento");
        objetoSom.transform.position = transform.position;
        AudioSource fonte = objetoSom.AddComponent<AudioSource>();
        fonte.playOnAwake = false;
        fonte.clip = somRenascimento;
        fonte.spatialBlend = 1f;
        fonte.minDistance = 3f;
        fonte.maxDistance = 30f;
        fonte.volume = Mathf.Clamp01(volumeRenascimento);
        fonte.Play();

        // Garante a limpeza mesmo se a caldeira sair da cena durante o som.
        float duracao = Mathf.Max(0f, duracaoSomRenascimento);
        Destroy(objetoSom, duracao);
        float tempo = 0f;
        while (tempo < duracao && fonte != null)
        {
            fonte.volume = Mathf.Clamp01(volumeRenascimento) * (1f - tempo / duracao);
            tempo += Time.deltaTime;
            yield return null;
        }
        if (objetoSom != null) Destroy(objetoSom);
    }

    private IEnumerator WaitForAnimationAndPopUpThenRestoreCollider()
    {
        yield return new WaitForSeconds(2f);
        interactableCollider.enabled = true;
    }

    private void OnIsActivatedChanged(bool oldStatus, bool newStatus)
    {
        if (caldeiraVisual != null) caldeiraVisual.SetLit(newStatus);
        if (activatedParticles != null) activatedParticles.SetActive(newStatus);

        if (isActivated.Value)
        {
            interactableText = activatedInteractionText;
        }
        else
        {
            interactableText = unactivatedInteractionText;
        }
    }

    public override void Interact(PlayerManager player)
    {
        base.Interact(player);

        if (!isActivated.Value)
        {
            RestaurarCaldeiraDaOrdem(player);
        }
        else
        {
            DescansarAtCaldeiraDaOrdem(player);
        }
    }

    private void OnDrawGizmosSelected()
    {
        Vector3 ponto = transform.TransformPoint(pontoDeAtivacaoLocal);
        Quaternion rotacao = transform.rotation * Quaternion.Euler(0f, yawDeAtivacaoLocal, 0f);
        Vector3 direcao = rotacao * Vector3.forward;
        Gizmos.color = Color.cyan;
        Gizmos.DrawWireSphere(ponto, 0.15f);
        Gizmos.DrawLine(ponto, ponto + direcao * 0.75f);
        Gizmos.DrawLine(ponto + direcao * 0.75f, ponto + rotacao * new Vector3(-0.12f, 0f, 0.55f));
        Gizmos.DrawLine(ponto + direcao * 0.75f, ponto + rotacao * new Vector3(0.12f, 0f, 0.55f));
    }
}
