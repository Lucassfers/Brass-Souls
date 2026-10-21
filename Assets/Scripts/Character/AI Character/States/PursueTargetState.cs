using UnityEngine;
using UnityEngine.AI;

[CreateAssetMenu(menuName = "A.I/States/Pursue Target")]
public class PursueTargetState : AIState
{
    public override AIState Tick(AICharacterManager aiCharacter)
    {
        // VERIFICAR SE ESTAMOS EXECUTANDO UMA AÇÃO (SE SIM, NÃO FAÇA NADA ATÉ QUE A AÇÃO SEJA CONCLUÍDA)
        if (aiCharacter.isPerformingAction)
            return this;

        // VERIFICAR SE O ALVO É NULO, SE NÃO TIVERMOS UM ALVO, RETORNAR PARA O ESTADO DE IDLE
        if (aiCharacter.aiCharacterCombatManager.currentTarget == null)
            return SwitchState(aiCharacter, aiCharacter.idle);

        // CERTIFICA DE QUE NOSSO AGENTE NAVMESH ESTÁ ATIVO, SE NÃO ESTIVER, ATIVE-O
        if (!aiCharacter.navMeshAgent.enabled)
            aiCharacter.navMeshAgent.enabled = true;

        // SE O ALVO SAIR DO CAMPO DE VISÃO (F.O.V) DO PERSONAGEM, GIRAR PARA ENCARÁ-LO
        if (aiCharacter.aiCharacterCombatManager.enablePivot)
        {
            if (aiCharacter.aiCharacterCombatManager.viewableAngle < aiCharacter.aiCharacterCombatManager.minimumFOV
                || aiCharacter.aiCharacterCombatManager.viewableAngle > aiCharacter.aiCharacterCombatManager.maximumFOV)
                aiCharacter.aiCharacterCombatManager.PivotTowardsTarget(aiCharacter);
            
        }

        aiCharacter.aiCharacterLocomotionManager.RotateTowardsAgent(aiCharacter);

        //  OPÇÃO 01
        //if (aiCharacter.aiCharacterCombatManager.distanceFromTarget <= aiCharacter.combatStance.maximumEngagementDistance)
        //return SwitchState(aiCharacter, aiCharacter.combatStance);

        //  OPÇÃO 02
        if (aiCharacter.aiCharacterCombatManager.distanceFromTarget <= aiCharacter.navMeshAgent.stoppingDistance)
            return SwitchState(aiCharacter, aiCharacter.combatStance);

        //  SE O ALVO NÃO FOR ALCANÇÁVEL E ESTIVER LONGE, VOLTAR PARA CASA

        NavMeshPath path = new NavMeshPath();
        aiCharacter.navMeshAgent.CalculatePath(aiCharacter.aiCharacterCombatManager.currentTarget.transform.position, path);
        aiCharacter.navMeshAgent.SetPath(path);

        return this;
    }
}
