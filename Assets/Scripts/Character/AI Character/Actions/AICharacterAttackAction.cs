using UnityEngine;
using System.Collections.Generic;

[CreateAssetMenu(menuName = "A.I/Actions/Attack")]
public class AICharacterAttackAction : ScriptableObject
{
    [Header("Combo Action")]
    [SerializeField] private string attackAnimation;

    [Header("Combo Action")]
    public AICharacterAttackAction comboAction;

    [Header("Action Values")]
    [SerializeField] AttackType attackType;
    public int attackWeight = 50;

    public float actionRecoveryTime = 1.5f;
    public float minimumAttackAngle = -35f;
    public float maximumAttackAngle = 35f;
    public float minimumAttackDistance = 0f;
    public float maximumAttackDistance = 3f;

    [Header("Parry")]
    public bool isParryable = true;

    public void AttemptToPerformAction(AICharacterManager aiCharacter)
    {
        if (aiCharacter.IsOwner)
            aiCharacter.characterNetworkManager.isParryable.Value = isParryable;

        aiCharacter.characterAnimatorManager.PlayTargetAttackActionAnimation(null, attackType, attackAnimation, true);
    }
    
}
