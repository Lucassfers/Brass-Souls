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

        fogWallAudioSource = gameObject.GetComponent<AudioSource>();
    }

    public override void Interact(PlayerManager player)
    {
        base.Interact(player);

        Quaternion targetRotation = Quaternion.LookRotation(Vector3.forward);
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
        }
        else
        {
            foreach (var fogObject in fogGameObjects)
            {
                fogObject.SetActive(false);
            }
        }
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
        PlayerManager player = NetworkManager.Singleton.SpawnManager.SpawnedObjects[playerObjectID].GetComponent<PlayerManager>();

        fogWallAudioSource.PlayOneShot(fogWallSFX);

        if (player != null)
            StartCoroutine(DisableCollisionForTime(player));
    }

    private IEnumerator DisableCollisionForTime (PlayerManager player)
    {
        Physics.IgnoreCollision(player.characterController, fogWallCollider, true);
        yield return new WaitForSeconds(3f);
        Physics.IgnoreCollision(player.characterController, fogWallCollider, false);
    }
}
