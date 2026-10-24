// ROTACAO PROCEDURAL (2026-10-11)
// O que mudou:
// - Novo Update: fora de acao, com o inimigo parado, ele gira suavemente para o alvo
//   (Quaternion.RotateTowards no plano XZ, limitado por idleTurnSpeed). Isso substitui
//   as animacoes Turn 45/90/180 chamadas por AICharacterCombatManager.PivotTowardsTarget.
// - Na janela canRotate do ataque (evento EnableCanRotate), o mesmo giro limitado usa
//   attackTurnSpeed. Isso substitui o Slerp de AICharacterCombatManager.RotateTowardsTargetWhilstAttacking.
// - Fontes de rotacao: andando -> RotateTowardsAgent (NavMesh, sem alteracao);
//   parado -> HandleIdleTurn; janela do ataque -> HandleAttackWindowTurn.
// Como voltar para a logica antiga:
// 1. Neste arquivo, comente o bloco inteiro entre "MÉTODO NOVO - INÍCIO" e "MÉTODO NOVO - FIM".
//    Nada fora dele depende desses campos/metodos; o arquivo compila com ou sem o bloco.
//    (Alternativa rapida: comentar so a linha "HandleProceduralRotation();" dentro de Update.)
// 2. Em AICharacterCombatManager.cs, siga as instrucoes do comentario no topo daquele arquivo.

using UnityEngine;

public class AICharacterLocomotionManager : CharacterLocomotionManager
{
    // NOVO - GIRO/COLISAO (2026-10-07): velocidade angular, em graus por segundo.
    [Header("Pursuit Rotation")]
    [SerializeField, Min(0)] private float pursuitRotationSpeed = 360f;

    // ===== MÉTODO NOVO - INÍCIO =====
    [Header("Procedural Turn (parado, fora de acao)")]
    [Tooltip("Graus por segundo ao se reajustar para o alvo. Faixa de teste: 90 a 180.")]
    [SerializeField, Range(30f, 360f)] private float idleTurnSpeed = 120f;
    [Tooltip("Abaixo deste angulo (graus) ele considera que ja esta de frente e nao gira.")]
    [SerializeField, Range(0f, 30f)] private float turnDeadAngle = 5f;

    [Header("Procedural Turn (janela canRotate do ataque)")]
    [Tooltip("Graus por segundo enquanto o evento de animacao permite girar durante o ataque.")]
    [SerializeField, Range(0f, 360f)] private float attackTurnSpeed = 90f;

    private AICharacterManager aiCharacter;

    protected override void Awake()
    {
        base.Awake();

        aiCharacter = GetComponent<AICharacterManager>();
    }

    protected override void Update()
    {
        base.Update();

        // LOGICA ANTIGA RESTAURADA (2026-10-20): giro procedural desligado; o giro volta a ser pelas
        // animacoes Turn_* e pelo Slerp do ataque (AICharacterCombatManager).
        // HandleProceduralRotation();
    }

    private void HandleProceduralRotation()
    {
        if (aiCharacter == null || !aiCharacter.IsOwner || aiCharacter.isDead.Value)
            return;

        if (aiCharacter.isPerformingAction)
            HandleAttackWindowTurn();
        else
            HandleIdleTurn();
    }

    // Parado e livre: acompanha o alvo com velocidade limitada.
    private void HandleIdleTurn()
    {
        // Andando, quem orienta o corpo e o RotateTowardsAgent (NavMesh).
        if (aiCharacter.aiCharacterNetworkManager.isMoving.Value)
            return;

        // Se alguma animacao Turn antiga ainda estiver tocando, o OnAnimatorMove controla.
        AICharacterAnimatorManager aiAnimator = aiCharacter.characterAnimatorManager as AICharacterAnimatorManager;
        if (aiAnimator != null && aiAnimator.IsPivoting)
            return;

        if (!canRotate)
            return;

        RotateTowardsTarget(idleTurnSpeed);
    }

    // Durante uma acao: so gira quando o evento de animacao abriu a janela canRotate.
    private void HandleAttackWindowTurn()
    {
        if (!canRotate)
            return;

        RotateTowardsTarget(attackTurnSpeed);
    }

    private void RotateTowardsTarget(float degreesPerSecond)
    {
        CharacterManager target = aiCharacter.aiCharacterCombatManager.currentTarget;
        if (target == null)
            return;

        Vector3 direction = target.transform.position - aiCharacter.transform.position;
        direction.y = 0;
        if (direction.sqrMagnitude < 0.0001f)
            return;

        Vector3 forward = aiCharacter.transform.forward;
        forward.y = 0;
        if (Vector3.Angle(forward, direction) <= turnDeadAngle)
            return;

        aiCharacter.transform.rotation = Quaternion.RotateTowards(
            aiCharacter.transform.rotation, Quaternion.LookRotation(direction),
            degreesPerSecond * Time.deltaTime);
    }
    // ===== MÉTODO NOVO - FIM =====

    // ANTES - GIRO/COLISAO (2026-10-07): copiava o giro do NavMeshAgent (120 graus/s no prefab).
    /*
    public void RotateTowardsAgent(AICharacterManager aiCharacter)
    {
        if (aiCharacter.aiCharacterNetworkManager.isMoving.Value)
        {
            aiCharacter.transform.rotation = aiCharacter.navMeshAgent.transform.rotation;
        }
    }
    */

    public void RotateTowardsAgent(AICharacterManager aiCharacter)
    {
        if (!aiCharacter.IsOwner || aiCharacter.isPerformingAction || !aiCharacter.aiCharacterLocomotionManager.canRotate ||
            !aiCharacter.aiCharacterNetworkManager.isMoving.Value ||
            !aiCharacter.navMeshAgent.enabled || !aiCharacter.navMeshAgent.isOnNavMesh)
            return;

        // Segue a direcao do caminho, preservando o desvio de obstaculos do NavMesh.
        Vector3 direction = aiCharacter.navMeshAgent.desiredVelocity;
        direction.y = 0;
        if (direction.sqrMagnitude < 0.0001f)
            return;

        aiCharacter.transform.rotation = Quaternion.RotateTowards(
            aiCharacter.transform.rotation, Quaternion.LookRotation(direction),
            pursuitRotationSpeed * Time.deltaTime);
    }
}
