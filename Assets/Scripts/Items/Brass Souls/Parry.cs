using UnityEngine;

[CreateAssetMenu(menuName = "Items/Brass Souls/Parry")]
public class Parry : BrassSoulsItem
{
    public override void AttemptToPerformAction(PlayerManager PlayerPerfomingAction)
    {
        base.AttemptToPerformAction(PlayerPerfomingAction);

        if (!PlayerPerfomingAction.IsOwner)
            return;

        PlayerPerfomingAction.playerNetworkManager.isBlocking.Value = true;

        WeaponItem weapon = PlayerPerfomingAction.playerInventoryManager.currentLeftHandWeapon;
        PlayerPerfomingAction.playerStatsManager.blockingPhysicalAbsorption = weapon.physicalBaseDamageAbsorption;
        PlayerPerfomingAction.playerStatsManager.blockingMagicAbsorption = weapon.magicBaseDamageAbsorption;
        PlayerPerfomingAction.playerStatsManager.blockingFireAbsorption = weapon.fireBaseDamageAbsorption;
        PlayerPerfomingAction.playerStatsManager.blockingLightningAbsorption = weapon.lightningBaseDamageAbsorption;
        PlayerPerfomingAction.playerStatsManager.blockingEterAbsorption = weapon.eterBaseDamageAbsorption;
    }
}
