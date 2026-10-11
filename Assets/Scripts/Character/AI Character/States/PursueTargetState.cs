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
        if (aiCharacter.characterCombatManager.currentTarget == null)
            return SwitchState(aiCharacter, aiCharacter.idle);

        // ANTES - PERSEGUICAO CONTINUA (2026-10-07): cada mudanca de direcao do alvo
        // podia iniciar outro giro antes de calcular o caminho, impedindo a aproximacao.
        /*
        // Girar parado antes de deixar o NavMeshAgent orientar a perseguição.
        if (!aiCharacter.aiCharacterNetworkManager.isMoving.Value)
        {
            aiCharacter.aiCharacterCombatManager.PivotTowardsTarget(aiCharacter);
            if (aiCharacter.isPerformingAction)
                return this;
        }
        */

        // NOVO - PERSEGUICAO CONTINUA: na perseguicao, RotateTowardsAgent orienta
        // o corpo enquanto ele anda. O giro parado fica a cargo do CombatStanceState.

        // CERTIFICA DE QUE NOSSO AGENTE NAVMESH ESTÁ ATIVO, SE NÃO ESTIVER, ATIVE-O
        if (!aiCharacter.navMeshAgent.enabled)
            aiCharacter.navMeshAgent.enabled = true;

        aiCharacter.aiCharacterLocomotionManager.RotateTowardsAgent(aiCharacter);

        if (aiCharacter.aiCharacterCombatManager.distanceFromTarget <= aiCharacter.navMeshAgent.stoppingDistance)
            return SwitchState(aiCharacter, aiCharacter.combatStance);

        NavMeshPath path = new NavMeshPath();
        aiCharacter.navMeshAgent.CalculatePath(aiCharacter.characterCombatManager.currentTarget.transform.position, path);
        aiCharacter.navMeshAgent.SetPath(path);

        return this;
    }
}
