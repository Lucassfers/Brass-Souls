using UnityEngine;

[CreateAssetMenu(menuName = "Items/Brass Souls/Parry")]
public class Parry : BrassSoulsItem
{
    public override void AttemptToPerformAction(PlayerManager PlayerPerfomingAction)
    {
        if (!CanIUseThisAbility(PlayerPerfomingAction))
            return;

        // O PARRY É TENTADO TODA VEZ QUE O ESCUDO SOBE (MESMO BOTÃO DA DEFESA): COBRAR AQUI GASTAVA STAMINA SÓ DE ERGUER O ESCUDO.
        // A STAMINA DA DEFESA SAI SÓ QUANDO UM GOLPE É DEFENDIDO (TakeBlockedDamageEffect).
        DeductFocusPointsCost(PlayerPerfomingAction);
        PlayerPerfomingAction.playerCombatManager.StartParryWindow();
    }

    public override bool CanIUseThisAbility(PlayerManager PlayerPerfomingAction)
    {
        string reason = null;
        WeaponItem weapon = PlayerPerfomingAction.playerInventoryManager.currentLeftHandWeapon;

        if (!PlayerPerfomingAction.IsOwner)
            reason = "JOGADOR NAO E O DONO";
        else if (PlayerPerfomingAction.isDead.Value)
            reason = "JOGADOR MORTO";
        else if (PlayerPerfomingAction.isPerformingAction)
            reason = "ACAO EM ANDAMENTO";
        else if (PlayerPerfomingAction.playerNetworkManager.isJumping.Value)
            reason = "JOGADOR PULANDO";
        else if (!PlayerPerfomingAction.playerLocomotionManager.isGrounded)
            reason = "JOGADOR FORA DO CHAO";
        else if (PlayerPerfomingAction.playerNetworkManager.currentStamina.Value <= 0)
            reason = "SEM STAMINA";
        else if (weapon == null || weapon.weaponClass != WeaponClass.MediumShield)
            reason = "MAO ESQUERDA SEM ESCUDO";
        else if (!PlayerPerfomingAction.playerCombatManager.CanStartParry())
            reason = "PARRY EM JANELA OU COOLDOWN";

        if (reason == null)
            return true;

        Debug.Log("[Parry] " + reason);
        return false;
    }
}
