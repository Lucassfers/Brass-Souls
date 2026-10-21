// ROTACAO PROCEDURAL (2026-10-11)
// O que mudou:
// - PivotTowardsTarget: deixou de tocar as animacoes Turn 45/90/180. Continua atualizando
//   targetsDirection/viewableAngle. O reajuste agora e feito por AICharacterLocomotionManager.
// - RotateTowardsTargetWhilstAttacking: o Slerp (attackRotationSpeed) foi desativado. O giro na
//   janela canRotate agora e feito por AICharacterLocomotionManager (attackTurnSpeed, graus/s).
// Como voltar para a logica antiga:
// 1. Neste arquivo, nos dois metodos acima, descomente os blocos "LÓGICA ANTIGA"
//    (os blocos "MÉTODO NOVO" aqui so tem comentarios; podem ficar como estao).
// 2. Em AICharacterLocomotionManager.cs, comente o bloco "MÉTODO NOVO" inteiro,
//    para nao ter duas fontes girando o inimigo ao mesmo tempo.

using UnityEngine;
using UnityEngine.Serialization;

public class AICharacterCombatManager : CharacterCombatManager
{
    protected AICharacterManager aiCharacter;
    [Header("Action Recovery")]
    public float actionRevoryTimer = 0f;

    [Header("Pivot")]
    public bool enablePivot = true;

    [Header("Target Information")]
    public float distanceFromTarget;
    public float viewableAngle;
    public Vector3 targetsDirection;

    [Header("Detection")]
    [SerializeField] float detectionRadius = 15f;
    [FormerlySerializedAs("minimumDetectionAngle")] public float minimumFOV = -35f;
    [FormerlySerializedAs("maximumDetectionAngle")] public float maximumFOV = 35f;

    [Header("Attack Rotation Speed")]
    public float attackRotationSpeed = 25f;

    protected override void Awake()
    {
        base.Awake();

        aiCharacter = GetComponent<AICharacterManager>();
        lockOnTransform = GetComponentInChildren<LockOnTransform>().transform;
    }

    public void FindATargetViaLineOfSight(AICharacterManager aiCharacter)
    {
        if (currentTarget != null)
            return;

        Collider[] colliders = Physics.OverlapSphere(aiCharacter.transform.position, detectionRadius, WorldUtilityManager.Instance.GetCharacterLayers());

        for (int i = 0; i < colliders.Length; i++)
        {
            CharacterManager targetCharacter = colliders[i].transform.GetComponent<CharacterManager>();

            if (targetCharacter == null)
                continue;

            if (targetCharacter == aiCharacter)
                continue;
            
            if (targetCharacter.isDead.Value)
                continue;
            
            if (WorldUtilityManager.Instance.CanIDamageThisTarget(character.characterGroup, targetCharacter.characterGroup))
            {
                Vector3 targetDirection = targetCharacter.transform.position - aiCharacter.transform.position;
                float angleOfPotentialTarget = Vector3.Angle(targetDirection, aiCharacter.transform.forward);

                if (angleOfPotentialTarget > minimumFOV && angleOfPotentialTarget < maximumFOV)
                {
                    if (Physics.Linecast(
                        aiCharacter.characterCombatManager.lockOnTransform.position, 
                        targetCharacter.characterCombatManager.lockOnTransform.position, 
                        WorldUtilityManager.Instance.GetEnviroLayers()))
                    {
                        Debug.DrawLine(aiCharacter.characterCombatManager.lockOnTransform.position, targetCharacter.characterCombatManager.lockOnTransform.position);
                    }
                    else
                    {
                        targetsDirection = targetCharacter.transform.position - transform.position;
                        viewableAngle = WorldUtilityManager.Instance.GetAngleOfTarget(transform, targetsDirection);
                        aiCharacter.characterCombatManager.SetTarget(targetCharacter);

                        if (enablePivot)
                            PivotTowardsTarget(aiCharacter);
                    }
                }
            }
        }
    }

    public void PivotTowardsTarget(AICharacterManager aiCharacter)
    {
        if (!aiCharacter.IsOwner || aiCharacter.isPerformingAction || currentTarget == null)
            return;

        // Atualizar aqui também atende alvos definidos manualmente no Inspector.
        targetsDirection = currentTarget.transform.position - aiCharacter.transform.position;
        viewableAngle = WorldUtilityManager.Instance.GetAngleOfTarget(aiCharacter.transform, targetsDirection);

        // ===== LÓGICA ANTIGA - INÍCIO =====
        // if (viewableAngle >= 20 && viewableAngle <= 60)
        // {
        //     aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Right_45", true);
        // }
        // else if (viewableAngle <= -20 && viewableAngle >= -60)
        // {
        //     aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Left_45", true);
        // }
        // else if (viewableAngle > 60 && viewableAngle <= 110)
        // {
        //     aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Right_90", true);
        // }
        // else if (viewableAngle < -60 && viewableAngle >= -110)
        // {
        //     aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Left_90", true);
        // }
        // else if (viewableAngle > 110)
        // {
        //     aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Right_180", true);
        // }
        // else if (viewableAngle < -110)
        // {
        //     aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Left_180", true);
        // }
        // ===== LÓGICA ANTIGA - FIM =====

        // ===== MÉTODO NOVO - INÍCIO =====
        // Nenhuma animacao de giro e disparada aqui. O reajuste para o alvo e feito todo frame,
        // de forma suave, por AICharacterLocomotionManager.HandleIdleTurn (idleTurnSpeed).
        // ===== MÉTODO NOVO - FIM =====
    }

    public void RotateTowardsAgent(AICharacterManager aiCharacter)
    {
        if (aiCharacter.aiCharacterNetworkManager.isMoving.Value)
        {
            aiCharacter.transform.rotation = aiCharacter.navMeshAgent.transform.rotation;
        }
    }
    
    public void RotateTowardsTargetWhilstAttacking(AICharacterManager aiCharacter)
    {
        // ===== LÓGICA ANTIGA - INÍCIO =====
        // if (currentTarget == null)
        //     return;
        //
        // if (!aiCharacter.aiCharacterLocomotionManager.canRotate)
        //     return;
        //
        // if (!aiCharacter.isPerformingAction)
        //     return;
        //
        // Vector3 targetDirection = currentTarget.transform.position - aiCharacter.transform.position;
        // targetDirection.y = 0;
        // targetDirection.Normalize();
        // if (targetDirection == Vector3.zero)
        //     targetDirection = aiCharacter.transform.forward;
        //
        // Quaternion targetRotation = Quaternion.LookRotation(targetDirection);
        //
        // aiCharacter.transform.rotation = Quaternion.Slerp(aiCharacter.transform.rotation, targetRotation, attackRotationSpeed * Time.deltaTime);
        // ===== LÓGICA ANTIGA - FIM =====

        // ===== MÉTODO NOVO - INÍCIO =====
        // O AttackState continua chamando este metodo, mas o giro na janela canRotate agora e feito
        // todo frame por AICharacterLocomotionManager.HandleAttackWindowTurn (attackTurnSpeed, em graus/s).
        // ===== MÉTODO NOVO - FIM =====
    }
    
    public void HandleActionRecovery()
    {
        if (actionRevoryTimer > 0)
        {
            if (!character.isPerformingAction)
            {
                actionRevoryTimer -= Time.deltaTime;
            }
        }
    }
}
