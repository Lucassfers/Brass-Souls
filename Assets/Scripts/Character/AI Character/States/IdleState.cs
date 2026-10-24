using UnityEngine;


[CreateAssetMenu(menuName = "A.I/States/Idle")]
public class IdleState : AIState
{
    public override AIState Tick(AICharacterManager aiCharacter)
    {
        if (aiCharacter.characterCombatManager.currentTarget != null)
        {
            aiCharacter.aiCharacterCombatManager.PivotTowardsTarget(aiCharacter);
            return SwitchState(aiCharacter, aiCharacter.pursueTarget);
        }
        else
        {
            aiCharacter.aiCharacterCombatManager.FindATargetViaLineOfSight(aiCharacter);
            return this;
        }

    }
}
