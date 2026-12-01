using UnityEngine;
using Unity.Netcode;
using System.Collections.Generic;
using System.Collections;

public class FogWallInteractable : Interactable
{
    [Header("Fog Wall")]
    [SerializeField] GameObject[] fogGameObjects;

    [Header("Collision")]
    [SerializeField] Collider fogWallCollider;

    [Header("ID")]
    public int fogWallID;

    [Header("Sound")]
    private AudioSource fogWallAudioSource;
    [SerializeField] AudioClip fogWallSFX;

    [Header("Active")]
    public NetworkVariable<bool> isActive = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);

    protected override void Awake()
    {
        base.Awake();

        // O PREFAB NÃO REFERENCIA O COLLIDER DE INTERAÇÃO (FICA NUM FILHO): PEGA O PRIMEIRO TRIGGER DOS FILHOS
        if (interactableCollider == null)
        {
            foreach (Collider col in GetComponentsInChildren<Collider>(true))
            {
                if (col.isTrigger)
                {
                    interactableCollider = col;
                    break;
                }
            }
        }

        if (string.IsNullOrEmpty(interactableText))
            interactableText = "Atravessar a névoa";

        fogWallAudioSource = gameObject.GetComponent<AudioSource>();

        if (fogWallAudioSource == null)
        {
            fogWallAudioSource = gameObject.AddComponent<AudioSource>();
            fogWallAudioSource.spatialBlend = 1f;
            fogWallAudioSource.playOnAwake = false;
        }
    }

    public override void Interact(PlayerManager player)
    {
        base.Interact(player);

        Quaternion targetRotation = Quaternion.LookRotation(transform.forward);
        player.transform.rotation = targetRotation;

        AllowPlayerThroughFogWallCollidersServerRpc(player.NetworkObjectId);
        player.playerAnimatorManager.PlayTargetActionAnimation("Pass_Through_Fog_01", true);
    }

    public override void OnNetworkSpawn()
    {
        base.OnNetworkSpawn();

        OnIsActiveChanged(false, isActive.Value);
        isActive.OnValueChanged += OnIsActiveChanged;
        WorldObjectManager.instance.AddFogWallToList(this);
    }

    public override void OnNetworkDespawn()
    {
        base.OnNetworkDespawn();

        isActive.OnValueChanged -= OnIsActiveChanged;
        WorldObjectManager.instance.RemoveFogWallFromList(this);
    }

    private void OnIsActiveChanged(bool oldStatus, bool newStatus)
    {
        if (isActive.Value)
        {
            foreach (var fogObject in fogGameObjects)
            {
                fogObject.SetActive(true);
            }

            // RELIGA A INTERAÇÃO (ELA É DESLIGADA AO ATRAVESSAR) PARA PODER ATRAVESSAR DE NOVO
            if (interactableCollider != null)
                interactableCollider.enabled = true;
        }
        else
        {
            foreach (var fogObject in fogGameObjects)
            {
                fogObject.SetActive(false);
            }

            // SEM NÉVOA NÃO HÁ O QUE ATRAVESSAR: DESLIGA O TRIGGER (TAMBÉM NO ESTADO INICIAL, CHAMADO PELO OnNetworkSpawn)
            if (interactableCollider != null)
                interactableCollider.enabled = false;

            // DESATIVAR O OBJETO NÃO DISPARA OnTriggerExit: TIRA A NÉVOA DA LISTA DO JOGADOR LOCAL PARA O PROMPT NÃO FICAR PRESO
            RemoveFromLocalPlayerInteractions();
        }
    }

    private void RemoveFromLocalPlayerInteractions()
    {
        NetworkManager networkManager = NetworkManager.Singleton;

        if (networkManager == null || networkManager.LocalClient == null || networkManager.LocalClient.PlayerObject == null)
            return;

        PlayerManager localPlayer = networkManager.LocalClient.PlayerObject.GetComponent<PlayerManager>();

        if (localPlayer != null && localPlayer.playerInteractionManager != null && localPlayer.playerInteractionManager.RemoveInteractionFromList(this) && PlayerUIManager.instance != null)
            PlayerUIManager.instance.playerUIPopUpManager.CloseAllPopUpWindows();
    }

    // QUANDO UM SERVER RPC NÃO RECEBE O REQUIREOWNERSHIP, O CLIENTE PODE CHAMAR O SERVER RPC MESMO SEM SER O DONO DO OBJETO, 
    // MAS O SERVIDOR AINDA PODE VALIDAR SE O CLIENTE TEM PERMISSÃO PARA EXECUTAR A AÇÃO. 
    // ISSO É ÚTIL PARA INTERAÇÕES ONDE VÁRIOS CLIENTES PODEM PRECISAR ACESSAR UMA FUNÇÃO NO SERVIDOR, 
    // MAS O SERVIDOR AINDA QUER CONTROLAR QUEM PODE FAZER ISSO.
    [ServerRpc(RequireOwnership = false)]
    private void AllowPlayerThroughFogWallCollidersServerRpc(ulong playerObjectID)
    {
        if (IsServer)
        {
            AllowPlayerThroughFogWallCollidersClientRpc(playerObjectID);
        }
    }

    [ClientRpc]

    private void AllowPlayerThroughFogWallCollidersClientRpc(ulong playerObjectID)
    {
        // O JOGADOR PODE TER SAÍDO/DESPAWNADO ENTRE O ServerRpc E O ClientRpc
        if (!NetworkManager.Singleton.SpawnManager.SpawnedObjects.TryGetValue(playerObjectID, out NetworkObject playerObject))
            return;

        PlayerManager player = playerObject.GetComponent<PlayerManager>();

        if (fogWallAudioSource != null && fogWallSFX != null)
            fogWallAudioSource.PlayOneShot(fogWallSFX);

        if (player != null)
            StartCoroutine(DisableCollisionForTime(player));
    }

    private IEnumerator DisableCollisionForTime (PlayerManager player)
    {
        Collider playerCollider = player.characterController;

        if (playerCollider != null && fogWallCollider != null)
            Physics.IgnoreCollision(playerCollider, fogWallCollider, true);

        // A ANIMAÇÃO Pass_Through_Fog_01 DURA ~3,07s: UMA FOLGA PARA O JOGADOR TERMINAR DE ATRAVESSAR ANTES DA PAREDE VOLTAR
        yield return new WaitForSeconds(3.5f);

        if (playerCollider != null && fogWallCollider != null)
            Physics.IgnoreCollision(playerCollider, fogWallCollider, false);

        // RELIGA O TRIGGER DE INTERAÇÃO PARA QUE O JOGADOR CONSIGA ATRAVESSAR DE NOVO (SÓ SE A NÉVOA AINDA ESTIVER ATIVA)
        if (interactableCollider != null && isActive.Value)
            interactableCollider.enabled = true;
    }
}
