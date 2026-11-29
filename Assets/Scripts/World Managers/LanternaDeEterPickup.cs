using UnityEngine;
using Unity.Netcode;

// Lanterna de Éter Negro largada pelo velho acendedor de Pedraluz. Pegá-la libera o selo do Portão da Colheita.
public class LanternaDeEterPickup : Interactable
{
    [SerializeField] StoryLine[] falasAoPegar;

    static LanternaDeEterPickup ativa;

    public override void OnNetworkSpawn()
    {
        base.OnNetworkSpawn();

        // O acendedor renasce ao descansar na caldeira: não larga outra lanterna se ela não é mais necessária.
        bool desnecessaria = ArenaGateInteractable.instance != null && !ArenaGateInteractable.instance.PrecisaDaLanterna;
        if (IsServer && ((ativa != null && ativa != this) || desnecessaria))
        {
            NetworkObject.Despawn(true);
            return;
        }
        ativa = this;
    }

    public override void OnNetworkDespawn()
    {
        base.OnNetworkDespawn();
        if (ativa == this) ativa = null;
    }

    public override void Interact(PlayerManager player)
    {
        if (!player.IsOwner) return;
        base.Interact(player);
        AudioDoJogo.TocarEm(AudioDoJogo.Sons ? AudioDoJogo.Sons.pegarItem : null, transform.position, .9f, .02f);

        if (StoryUI.instance != null && falasAoPegar != null && falasAoPegar.Length > 0)
            StoryUI.instance.PlaySubtitles(falasAoPegar);

        if (ArenaGateInteractable.instance != null)
        {
            // host é dono do portão (interação só do host); o portão prende a lanterna na cintura de quem pegou
            ArenaGateInteractable.instance.temLanterna.Value = true;
            ArenaGateInteractable.instance.portadorDaLanterna.Value = player.NetworkObjectId;
        }

        if (IsServer)
            NetworkObject.Despawn(true);
    }
}
