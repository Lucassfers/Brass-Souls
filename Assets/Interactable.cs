using Unity.Netcode;
using UnityEngine;

public class Interactable : NetworkBehaviour
{
    public string interactableText; // TEXTO DE INTERAÇÃO AO ENTRAR NO COLIDOR DE INTERAÇÃO (PEGAR ITEM, PUXAR ALAVANCA, ABRIR PORTA, ETC.)
    [SerializeField] protected Collider interactableCollider; // COLLIDER QUE CHECA SE O PLAYER ESTÁ DENTRO DA ÁREA DE INTERAÇÃO
    [SerializeField] protected bool hostOnlyInteractable = true; // QUANDO HABILITADO, O OBJETO NÃO PODE SER INTERAGIDO POR JOGADORES CO-OP

    protected virtual void Awake()
    {
        if (interactableCollider == null)
        {
            interactableCollider = GetComponent<Collider>();
        }
    }

    protected virtual void Start()
    {
        
    }

    public virtual void Interact(PlayerManager player)
    {
        Debug.Log("Interacting with " + gameObject.name);

        if (!player.IsOwner)
            return;
        
        interactableCollider.enabled = false; // DESABILITA O COLIDOR DE INTERAÇÃO PARA EVITAR INTERAÇÕES DUPLAS
        player.playerInteractionManager.RemoveInteractionFromList(this); // REMOVE O OBJETO DE INTERAÇÃO DA LISTA DE INTERAÇÕES DO PLAYER
        PlayerUIManager.instance.playerUIPopUpManager.CloseAllPopUpWindows();
    }

    public virtual void OnTriggerEnter(Collider other)
    {
        PlayerManager player = other.GetComponent<PlayerManager>();

        if (player != null)
        {
            if (!player.playerNetworkManager.IsHost && hostOnlyInteractable)
                return;
                
            if (!player.IsOwner)
                return;

            player.playerInteractionManager.AddInteractionToList(this);
        }
    }

    public virtual void OnTriggerExit(Collider other)
    {
        PlayerManager player = other.GetComponent<PlayerManager>();

        if (player != null)
        {
            if (!player.playerNetworkManager.IsHost && hostOnlyInteractable)
                return;
                
            if (!player.IsOwner)
                return;

            player.playerInteractionManager.RemoveInteractionFromList(this);
            PlayerUIManager.instance.playerUIPopUpManager.CloseAllPopUpWindows();
        }
    }
}
