using UnityEngine;
using Unity.Netcode;

public class AICharacterNetworkManager : CharacterNetworkManager
{
    // OBJETOS QUEBRÁVEIS PISADOS PELO BOSS: A IA RODA NO SERVIDOR, ENTÃO ELE MESMO MARCA E REPASSA A TODOS (HOST INCLUSO)
    public void ServerBreakBreakable(BreakableObject breakable, Vector3 origin)
    {
        if (!IsServer || breakable == null || breakable.IsBroken || !breakable.QuebraComBoss)
            return;

        if (BreakableObject.ServerTryMarkBroken(breakable.Id))
            BreakBreakableClientRpc(breakable.Id, origin);
    }

    [ClientRpc]
    private void BreakBreakableClientRpc(int breakableID, Vector3 origin)
    {
        BreakableObject.ApplyBreakFromNetwork(breakableID, origin);
    }
}
