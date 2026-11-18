using UnityEngine;
using System.Collections.Generic;
using UnityEngine.AI;

[CreateAssetMenu(menuName = "A.I/States/Combat Stance")]
public class CombatStanceState : AIState
{
   [Header("Attacks")]
   public List<AICharacterAttackAction> aiCharacterAttacks;
   [SerializeField] protected List<AICharacterAttackAction> potentialAttacks;
   [SerializeField] private AICharacterAttackAction choosenAttack;
   [SerializeField] private AICharacterAttackAction previousAttack;
   protected bool hasAttack = false;

   [Header("Combo")]
   [SerializeField] protected bool canPerformCombo = false;
   [SerializeField] protected int chanceToPerformCombo = 25;
   protected bool hasRolledForComboChance = false;

   // NOVO - PRESSAO NA RECUPERACAO (2026-11-16): desligado = comportamento antigo.
   [Header("Recovery")]
   [SerializeField] bool chooseAttackAfterRecovery = false;

   [Header("Engagement Distance")]
   [SerializeField] public float maximumEngagementDistance = 5f;


    public override AIState Tick(AICharacterManager aiCharacter)
    {
        if (aiCharacter.isPerformingAction)
            return this;

        // NOVO - PERSEGUICAO CONTINUA (2026-10-07): validar o alvo antes de medir a distancia.
        if (aiCharacter.aiCharacterCombatManager.currentTarget == null)
            return SwitchState(aiCharacter, aiCharacter.idle);

        if (aiCharacter.aiCharacterCombatManager.enablePivot)
        {
            if (!aiCharacter.aiCharacterNetworkManager.isMoving.Value)
            {
                if (aiCharacter.aiCharacterCombatManager.viewableAngle < -30 || aiCharacter.aiCharacterCombatManager.viewableAngle > 30)
                    aiCharacter.aiCharacterCombatManager.PivotTowardsTarget(aiCharacter);
            }
        }

        if (!aiCharacter.navMeshAgent.enabled)
            aiCharacter.navMeshAgent.enabled = true;

        // ANTES - PERSEGUICAO CONTINUA (2026-10-07): estar parado bastava para iniciar
        // outro giro, mesmo quando o player ja tinha se afastado e era preciso andar.
        // if (!aiCharacter.aiCharacterNetworkManager.isMoving.Value)
        Vector3 directionToTarget = aiCharacter.aiCharacterCombatManager.currentTarget.transform.position - aiCharacter.transform.position;
        directionToTarget.y = 0;
        bool isWithinStoppingDistance = directionToTarget.sqrMagnitude <=
            aiCharacter.navMeshAgent.stoppingDistance * aiCharacter.navMeshAgent.stoppingDistance;

        if (isWithinStoppingDistance && !aiCharacter.aiCharacterNetworkManager.isMoving.Value)
        {
            if (aiCharacter.aiCharacterCombatManager.viewableAngle < -30 || aiCharacter.aiCharacterCombatManager.viewableAngle > 30)
                aiCharacter.aiCharacterCombatManager.PivotTowardsTarget(aiCharacter);

            // NOVO - GIRO/COLISAO (2026-10-07): antes continuava ate a navegacao/ataque
            // no mesmo Tick em que o giro era iniciado. Remover este bloco restaura isso.
            if (aiCharacter.isPerformingAction)
                return this;
        }

        aiCharacter.aiCharacterLocomotionManager.RotateTowardsAgent(aiCharacter);

        // ANTES - PERSEGUICAO CONTINUA (2026-10-07): verificacao movida para o inicio do Tick.
        // if (aiCharacter.aiCharacterCombatManager.currentTarget == null)
        //     return SwitchState(aiCharacter, aiCharacter.idle);

        // ANTES - PRESSAO NA RECUPERACAO (2026-11-16): escolhia o ataque na hora; o AttackState esperava o
        // actionRevoryTimer parado e atacava depois com distancia/angulo antigos (golpe no vazio).
        // if (!hasAttack)
        // {
        //     GetNewAttack(aiCharacter);
        // }
        // else
        // {
        //     aiCharacter.attack.currentAttack = choosenAttack;
        //
        //     return SwitchState(aiCharacter, aiCharacter.attack);
        // }
        // NOVO - PRESSAO NA RECUPERACAO (2026-11-16): com a flag ligada, so escolhe o ataque quando a
        // recuperacao acaba; ate la segue andando/girando para o alvo pelo resto deste Tick.
        bool isRecovering = chooseAttackAfterRecovery && aiCharacter.aiCharacterCombatManager.actionRevoryTimer > 0;

        if (!isRecovering)
        {
            if (!hasAttack)
            {
                GetNewAttack(aiCharacter);
            }
            else
            {
                aiCharacter.attack.currentAttack = choosenAttack;

                return SwitchState(aiCharacter, aiCharacter.attack);
            }
        }

        if (aiCharacter.aiCharacterCombatManager.distanceFromTarget > maximumEngagementDistance)
            return SwitchState(aiCharacter, aiCharacter.pursueTarget);
    
        NavMeshPath path = new NavMeshPath();
        aiCharacter.navMeshAgent.CalculatePath(aiCharacter.characterCombatManager.currentTarget.transform.position, path);
        aiCharacter.navMeshAgent.SetPath(path);

        return this;
    }

    protected virtual void GetNewAttack(AICharacterManager aiCharacter)
    {
        potentialAttacks = new List<AICharacterAttackAction>();

        foreach (var potentialAttack in aiCharacterAttacks)
        {
            // MUITO PERTO
            if (potentialAttack.minimumAttackDistance > aiCharacter.aiCharacterCombatManager.distanceFromTarget)
                continue;

            // MUITO LONGE
            if (potentialAttack.maximumAttackDistance < aiCharacter.aiCharacterCombatManager.distanceFromTarget)
                continue;

            // ALVO FORA DO ANGULO DE ATAQUE
            if (potentialAttack.minimumAttackAngle > aiCharacter.aiCharacterCombatManager.viewableAngle)
                continue;

            // ALVO FORA DO ANGULO DE ATAQUE
            if (potentialAttack.maximumAttackAngle < aiCharacter.aiCharacterCombatManager.viewableAngle)
                continue;

            potentialAttacks.Add(potentialAttack);
        }

        if (potentialAttacks.Count <= 0)
            return;

        var totalWeight = 0;

        foreach (var attack in potentialAttacks)
        {
            totalWeight += attack.attackWeight;
        }

        var randomWeightValue = Random.Range(1, totalWeight +1);
        var processedWeight = 0;

        foreach (var attack in potentialAttacks)
        {
            processedWeight += attack.attackWeight;

            if (randomWeightValue <= processedWeight)
            {
                choosenAttack = attack;
                previousAttack = choosenAttack;
                hasAttack = true;
                return;
            }
        }
    }

    protected virtual bool RollForOutcomeChance(int outcomeChance)
    {
        bool outcomeWillBePerformed = false;

        int randomPorcentage = Random.Range(0, 100);

        if (randomPorcentage < outcomeChance) 
            outcomeWillBePerformed = true;

        return outcomeWillBePerformed;
    }

    protected override void ResetStateFlags(AICharacterManager aiCharacter)
    {
        base.ResetStateFlags(aiCharacter);

        hasAttack = false;
        hasRolledForComboChance = false;
    }
}
