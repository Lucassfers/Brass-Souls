using UnityEngine;

public class AIOrcCharacterManager : AIBossCharacterManager
{
    [HideInInspector] public AIOrcSoundFXManager orcSoundFXManager;
    [HideInInspector] public AIOrcCombatManager orcCombatManager;

    protected override void Awake()
    {
        base.Awake();

        orcSoundFXManager = GetComponent<AIOrcSoundFXManager>();
        orcCombatManager = GetComponent<AIOrcCombatManager>();
    }
}
