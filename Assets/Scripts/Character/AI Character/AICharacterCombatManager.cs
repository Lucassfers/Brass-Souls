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
//
// LOGICA ANTIGA RESTAURADA (2026-10-20): os blocos "LÓGICA ANTIGA" voltaram a valer, com o
// giro de 135 graus somado aos de 45/90/180.
//
// GIRO SOULS-LIKE (2026-10-22): em RotateTowardsTargetWhilstAttacking o Slerp virou RotateTowards
// (velocidade constante). attackRotationSpeed agora e em graus/s (prefabs: Orc 90, Enemy 150; antes 25).
// Para voltar: descomente a linha do Slerp, comente a do RotateTowards e volte os prefabs para 25.

using UnityEngine;
using UnityEngine.Serialization;

public class AICharacterCombatManager : CharacterCombatManager
{
    protected AICharacterManager aiCharacter;

    [Header("Stance")]
    public float maxStance = 150;
    public float currentStance = 150;
    [SerializeField] float stanceRegeneratedPerSecond = 15;
    [SerializeField] bool ignoreStanceBreak = false;

    [Header("Stance Timer")]
    [SerializeField] float stanceRegenerationTimer = 0;
    private float stanceTickTimer = 0;
    [SerializeField] float defaultTimeUntilStanceRegenerationBegins = 15;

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
    [SerializeField] float targetScanInterval = 0.2f;
    private float nextTargetScanTime;
    private static readonly Collider[] targetScanResults = new Collider[32];

    // GIRO SOULS-LIKE (2026-10-22): graus por segundo na janela canRotate do ataque (antes era fator do Slerp, 25).
    [Header("Attack Rotation Speed")]
    public float attackRotationSpeed = 90f;

    protected override void Awake()
    {
        base.Awake();

        aiCharacter = GetComponent<AICharacterManager>();
        lockOnTransform = GetComponentInChildren<LockOnTransform>().transform;
    }

    protected virtual void FixedUpdate()
    {
        HandleStanceBreak();
    }

    private void HandleStanceBreak()
    {
        if (!aiCharacter.IsOwner || aiCharacter.isDead.Value)
            return;

        // RESOLVE A QUEBRA ANTES QUE UM TICK DE REGENERAÇÃO POSSA ESCONDÊ-LA.
        if (currentStance <= 0)
        {
            if (WorldUtilityManager.Instance.GetDamageIntensityBasedOnPoiseDamage(previousPoiseDamageTaken) == DamageIntensity.Colossal ||
                aiCharacter.characterNetworkManager.isBeingCriticallyDamaged.Value)
            {
                currentStance = 1;
                return;
            }

            currentStance = maxStance;
            if (ignoreStanceBreak)
                return;

            aiCharacter.characterAnimatorManager.PlayTargetActionAnimationInstantly("Stance_Break_01", true);
        }

        if (stanceRegenerationTimer > 0)
        {
            stanceRegenerationTimer = Mathf.Max(0, stanceRegenerationTimer - Time.deltaTime);
        }
        else
        {
            stanceRegenerationTimer = 0;
            stanceTickTimer += Time.deltaTime;
            if (stanceTickTimer >= 1)
            {
                stanceTickTimer -= 1;
                currentStance = Mathf.Min(maxStance, currentStance + stanceRegeneratedPerSecond);
            }
        }
    }

    public void DamageStance(int stanceDamage)
    {
        if (!aiCharacter.IsOwner || aiCharacter.isDead.Value || aiCharacter.characterNetworkManager.isBeingCriticallyDamaged.Value)
            return;

        // CADA GOLPE REINICIA O TIMER; ATAQUES CONSTANTES IMPEDEM A REGENERAÇÃO.
        stanceRegenerationTimer = defaultTimeUntilStanceRegenerationBegins;
        stanceTickTimer = 0;
        currentStance -= stanceDamage;
    }

    public void FindATargetViaLineOfSight(AICharacterManager aiCharacter)
    {
        if (currentTarget != null)
            return;

        // DESEMPENHO: RODAVA EM TODO FixedUpdate (50 Hz) POR INIMIGO PARADO, ALOCANDO UM ARRAY NOVO A CADA VEZ
        if (Time.time < nextTargetScanTime)
            return;
        nextTargetScanTime = Time.time + targetScanInterval;

        int found = Physics.OverlapSphereNonAlloc(aiCharacter.transform.position, detectionRadius, targetScanResults, WorldUtilityManager.Instance.GetCharacterLayers());
        Collider[] colliders = targetScanResults;

        for (int i = 0; i < found; i++)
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

    public virtual void PivotTowardsTarget(AICharacterManager aiCharacter)
    {
        if (!aiCharacter.IsOwner || aiCharacter.isPerformingAction || currentTarget == null)
            return;

        if (viewableAngle >= 20 && viewableAngle <= 60)
        {
            aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Right_45", true);
        }
        else if (viewableAngle <= -20 && viewableAngle >= -60)
        {
            aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Left_45", true);
        }
        else if (viewableAngle >= 61 && viewableAngle <= 110)
        {
            aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Right_90", true);
        }
        else if (viewableAngle <= -61 && viewableAngle >= -110)
        {
            aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Left_90", true);
        }
        else if (viewableAngle >= 110 && viewableAngle <= 145)
        {
            aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Right_135", true);
        }
        else if (viewableAngle <= -110 && viewableAngle >= -145)
        {
            aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Left_135", true);
        }
        else if (viewableAngle >= 146 && viewableAngle <= 180)
        {
            aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Right_180", true);
        }
        else if (viewableAngle <= -146 && viewableAngle >= -180)
        {
            aiCharacter.characterAnimatorManager.PlayTargetActionAnimation("Turn_Left_180", true);
        }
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
        if (currentTarget == null)
            return;

        if (!aiCharacter.aiCharacterLocomotionManager.canRotate)
            return;

        if (!aiCharacter.isPerformingAction)
            return;

        Vector3 targetDirection = currentTarget.transform.position - aiCharacter.transform.position;
        targetDirection.y = 0;
        targetDirection.Normalize();
        if (targetDirection == Vector3.zero)
            targetDirection = aiCharacter.transform.forward;

        Quaternion targetRotation = Quaternion.LookRotation(targetDirection);

        // ANTES - GIRO SOULS-LIKE (2026-10-22): Slerp fechava metade do angulo restante a cada FixedUpdate (snap).
        // aiCharacter.transform.rotation = Quaternion.Slerp(aiCharacter.transform.rotation, targetRotation, attackRotationSpeed * Time.deltaTime);
        aiCharacter.transform.rotation = Quaternion.RotateTowards(aiCharacter.transform.rotation, targetRotation, attackRotationSpeed * Time.deltaTime);
        // ===== LÓGICA ANTIGA - FIM =====

        // ===== MÉTODO NOVO - INÍCIO (desativado em 2026-10-20) =====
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

    // STUN POR GOLPE (2026-12-01): quando uma animação de dano interrompe um ataque, o evento de animação
    // que fecharia o colisor da arma nunca dispara. Chamado pela reação de dano em TODOS os clientes.
    public virtual void CloseAllDamageColliders()
    {
    }
}
