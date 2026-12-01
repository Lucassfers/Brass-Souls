using System.Collections.Generic;
using UnityEngine;

public class BrassSoulsItem : Item
{

    [Header("Brass Souls Information")]
    public WeaponClass[] usableWeaponClasses;
    [Header("Costs")]
    public int focusPointsCost = 20;
    public int staminaCost = 20;

    public virtual void AttemptToPerformAction(PlayerManager PlayerPerfomingAction)
    {
        Debug.Log("PERFORMED!");
    }

    public virtual bool CanIUseThisAbility(PlayerManager PlayerPerfomingAction)
    {
        return false;   
    }

    protected virtual void DeductStaminaCost(PlayerManager p)
    {
        p.playerNetworkManager.currentStamina.Value -= staminaCost;
    }

    protected virtual void DeductFocusPointsCost(PlayerManager p)
    {
        // AINDA NAO TEMOS FP.
    }
}
