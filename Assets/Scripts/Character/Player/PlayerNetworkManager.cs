using UnityEngine;
using Unity.Netcode;
using Unity.Collections;

public class PlayerNetworkManager : CharacterNetworkManager
{
    PlayerManager player;

    public NetworkVariable<FixedString64Bytes> characterName = new NetworkVariable<FixedString64Bytes>("Character", NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);

    [Header("Equipment")]
    public NetworkVariable<int> currentWeaponBeingUsed = new NetworkVariable<int>(0, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<int> currentRightHandWeaponID = new NetworkVariable<int>(0, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<int> currentLeftHandWeaponID = new NetworkVariable<int>(0, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> isUsingRightHand = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    public NetworkVariable<bool> isUsingLeftHand = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    
    
    protected override void Awake()
    {
        base.Awake();

        player = GetComponent<PlayerManager>();
    }

    public void SetCharacterActionHand(bool rightHandedAction)
    {
        if (rightHandedAction)
        {
            isUsingLeftHand.Value = false;
            isUsingRightHand.Value = true;
        }
        else
        {
            isUsingRightHand.Value = false;
            isUsingLeftHand.Value = true;
        }
    }

    public void SetNewMaxHealthValue(int oldVitality, int newVitality)
    {
        maxHealth.Value = player.playerStatsManager.CalculateHealthBasedOnVitalityLevel(newVitality);
        PlayerUIManager.instance.playerUIHudManager.SetMaxHealthValue(maxHealth.Value);
        currentHealth.Value = maxHealth.Value;
    }

    public void SetNewMaxStaminaValue(int oldEndurance, int newEndurance)
    {
        maxStamina.Value = player.playerStatsManager.CalculateStaminaBasedOnEnduranceLevel(newEndurance);
        PlayerUIManager.instance.playerUIHudManager.SetMaxStaminaValue(maxStamina.Value);
        currentStamina.Value = maxStamina.Value;
    }

    public void OnCurrentRightHandWeaponIDChange(int oldID, int newID)
    {
        WeaponItem newWeapon = Instantiate(WorldItemDatabase.Instance.GetWeaponByID(newID));
        player.playerInventoryManager.currentRightHandWeapon = newWeapon;
        player.playerEquipmentManager.LoadRightWeapon();
        TocarTrocaDeArma(oldID, newID, AudioDoJogo.Sons ? AudioDoJogo.Sons.trocaArmaDireita : null);

        if (player.IsOwner)
        {
            PlayerUIManager.instance.playerUIHudManager.SetRightWeaponQuickSlotIcon(newID);
        }
    }
    public void OnCurrentLeftHandWeaponIDChange(int oldID, int newID)
    {
        WeaponItem newWeapon = Instantiate(WorldItemDatabase.Instance.GetWeaponByID(newID));
        player.playerInventoryManager.currentLeftHandWeapon = newWeapon;
        player.playerEquipmentManager.LoadLeftWeapon();
        TocarTrocaDeArma(oldID, newID, AudioDoJogo.Sons ? AudioDoJogo.Sons.trocaArmaEsquerda : null);

        if (player.IsOwner)
        {
            PlayerUIManager.instance.playerUIHudManager.SetLeftWeaponQuickSlotIcon(newID);
        }
    }

    // Som de trocar de arma só numa troca de verdade: não no carregamento do save (primeiros 2 s da cena).
    void TocarTrocaDeArma(int oldID, int newID, AudioClip[] sons)
    {
        if (oldID == newID || Time.timeSinceLevelLoad < 2f) return;
        player.characterSoundFXManager.PlaySoundFX(AudioDoJogo.Sortear(sons), .8f, true, .05f);
    }

    public void OnCurrentWeaponBeingUsedIDChange(int oldID, int newID)
    {
        WeaponItem newWeapon = Instantiate(WorldItemDatabase.Instance.GetWeaponByID(newID));
        player.playerCombatManager.currentWeaponBeingUsed = newWeapon;

        if (player.IsOwner)
            return;

        if (player.playerCombatManager.currentWeaponBeingUsed != null)
            player.playerAnimatorManager.UpdateAnimatorController(player.playerCombatManager.currentWeaponBeingUsed.weaponAnimator);
        
    }

    public override void OnIsBlockingChanged(bool oldStatus, bool newStatus)
    {
        base.OnIsBlockingChanged(oldStatus, newStatus);

        if (IsOwner)
        {
            player.playerStatsManager.blockingPhysicalAbsorption = player.playerCombatManager.currentWeaponBeingUsed.physicalBaseDamageAbsorption;
            player.playerStatsManager.blockingMagicAbsorption = player.playerCombatManager.currentWeaponBeingUsed.magicBaseDamageAbsorption;
            player.playerStatsManager.blockingFireAbsorption = player.playerCombatManager.currentWeaponBeingUsed.fireBaseDamageAbsorption;
            player.playerStatsManager.blockingLightningAbsorption = player.playerCombatManager.currentWeaponBeingUsed.lightningBaseDamageAbsorption;
            player.playerStatsManager.blockingEterAbsorption = player.playerCombatManager.currentWeaponBeingUsed.eterBaseDamageAbsorption;
            player.playerStatsManager.blockingStability = player.playerCombatManager.currentWeaponBeingUsed.stability;
        }
    }

    // ITEM ACTIONS
    [ServerRpc]
    public void NotifyTheServerOfWeaponActionServerRpc(ulong clientID, int actionID, int weaponID)
    {
        if (IsServer)
        {
            NotifyTheServerOfWeaponActionClientRpc(clientID, actionID, weaponID);
        }
    }

    [ClientRpc]
    private void NotifyTheServerOfWeaponActionClientRpc(ulong clientID, int actionID, int weaponID)
    {
        if (clientID != NetworkManager.Singleton.LocalClientId)
        {
            PerformWeaponBasedAction(actionID, weaponID);
        }
    }

    // OBJETOS QUEBRÁVEIS (BARRIS, CAIXAS): QUEM QUEBROU JÁ QUEBROU LOCALMENTE; O SERVIDOR CONFIRMA E REPASSA A TODOS
    [ServerRpc]
    public void NotifyServerOfBreakableBrokenServerRpc(int breakableID, Vector3 origin)
    {
        if (BreakableObject.ServerTryMarkBroken(breakableID))
        {
            BreakBreakableClientRpc(breakableID, origin);
        }
    }

    [ClientRpc]
    private void BreakBreakableClientRpc(int breakableID, Vector3 origin)
    {
        BreakableObject.ApplyBreakFromNetwork(breakableID, origin);
    }

    [ServerRpc]
    public void NotifyServerOfRenascerNaCaldeiraServerRpc(int caldeiraID)
    {
        RenascerNaCaldeiraClientRpc(caldeiraID);
    }

    [ClientRpc]
    private void RenascerNaCaldeiraClientRpc(int caldeiraID)
    {
        if (CaldeiraDaOrdemInteractable.TentarPegarCaldeira(caldeiraID, out var c))
            c.TocarEfeitoDeRenascimento();
    }

    // QUEM ENTRA NA SESSÃO PEDE A LISTA DO QUE JÁ FOI QUEBRADO; A RESPOSTA VAI SÓ PARA ELE
    [ServerRpc]
    public void RequestBrokenBreakablesServerRpc(ServerRpcParams serverRpcParams = default)
    {
        ClientRpcParams clientRpcParams = new ClientRpcParams
        {
            Send = new ClientRpcSendParams
            {
                TargetClientIds = new ulong[] { serverRpcParams.Receive.SenderClientId }
            }
        };

        SyncBrokenBreakablesClientRpc(BreakableObject.GetConfirmedBrokenIds(), clientRpcParams);
    }

    [ClientRpc]
    private void SyncBrokenBreakablesClientRpc(int[] breakableIDs, ClientRpcParams clientRpcParams = default)
    {
        BreakableObject.ApplyBrokenSync(breakableIDs);
    }

    private void PerformWeaponBasedAction(int actionID, int weaponID)
    {
        WeaponItemAction weaponAction = WorldActionManager.instance.GetWeaponItemActionByID(actionID);

        if (weaponAction != null)
        {
            weaponAction.AttemptToPerformAction(player, WorldItemDatabase.Instance.GetWeaponByID(weaponID));
        }
        else
        {
            Debug.LogError("Ação == NULL");
        }
    }
}

