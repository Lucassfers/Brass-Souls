// PASSOS NO GIRO PROCEDURAL (2026-10-11)
// O que mudou:
// - Novo Update: mede a velocidade de giro real do inimigo e envia ao parametro "TurnDirection"
//   do Enemy.controller. Com ele parado e girando, a Base Layer toca TurnInPlace_Left/Right
//   (clip Turn90, so para as pernas). Quem gira o corpo continua sendo AICharacterLocomotionManager.
// - Enemy.controller (Base Layer): parametro TurnDirection, estados TurnInPlace_Left/Right e
//   transicoes com Idle/Locomation. Os estados Turn_* antigos (tag Pivot) nao foram alterados.
// Como voltar para a logica antiga:
// - Comente o bloco "MÉTODO NOVO" deste arquivo. Sem ele, TurnDirection fica em 0 e os estados
//   TurnInPlace nunca sao usados. Nada mais neste arquivo foi alterado.
// - Opcional: apagar no Animator os estados TurnInPlace_Left/Right e o parametro TurnDirection.

using UnityEngine;

public class AICharacterAnimatorManager : CharacterAnimatorManager
{
    AICharacterManager aiCharacter;

    // NOVO - GIRO/COLISAO (2026-10-07): compensa a rotacao perdida no blend entre estados.
    [Header("Pivot Alignment")]
    [SerializeField, Min(1)] private float pivotRotationScale = 1.25f;

    protected override void Awake()
    {
        base.Awake();

        aiCharacter = GetComponent<AICharacterManager>();
    }

    // LOGICA ANTIGA RESTAURADA (2026-10-20): bloco desligado; sem giro procedural, TurnDirection fica em 0.
    /*
    // ===== MÉTODO NOVO - INÍCIO =====
    [Header("Turn In Place (passos, so visual)")]
    [Tooltip("Velocidade de giro (graus/s) que equivale a TurnDirection = 1. Use o mesmo valor do Idle Turn Speed.")]
    [SerializeField, Min(1f)] private float turnStepFullSpeed = 120f;
    [Tooltip("Suavizacao do parametro TurnDirection, em segundos.")]
    [SerializeField, Range(0f, 0.5f)] private float turnStepDampTime = 0.1f;

    private static readonly int turnDirectionHash = Animator.StringToHash("TurnDirection");
    private float lastYaw;
    private bool hasLastYaw;

    // Mede quanto o corpo girou de verdade neste frame e envia ao Animator.
    // Roda em todos os clientes (nao precisa de rede): no remoto, a rotacao vem da sincronizacao.
    // O clip so mexe as pernas: a rotacao dele e ignorada pelo OnAnimatorMove (estados sem tag Pivot).
    private void Update()
    {
        if (aiCharacter == null || aiCharacter.animator == null)
            return;

        float yaw = aiCharacter.transform.eulerAngles.y;
        float deltaTime = Time.deltaTime;
        if (!hasLastYaw || deltaTime <= 0f)
        {
            lastYaw = yaw;
            hasLastYaw = true;
            return;
        }

        float angularSpeed = Mathf.DeltaAngle(lastYaw, yaw) / deltaTime;
        lastYaw = yaw;

        float turnDirection = 0f;
        if (!aiCharacter.isPerformingAction && !aiCharacter.aiCharacterNetworkManager.isMoving.Value)
            turnDirection = Mathf.Clamp(angularSpeed / turnStepFullSpeed, -1f, 1f);

        aiCharacter.animator.SetFloat(turnDirectionHash, turnDirection, turnStepDampTime, deltaTime);
    }
    // ===== MÉTODO NOVO - FIM =====
    */

    // ANTES - GIRO/COLISAO (2026-10-07): root motion sem limite e aplicado tambem nos clientes.
    /*
    private void OnAnimatorMove()
    {
        if (aiCharacter.IsOwner)
        {
            if (!aiCharacter.isGrounded)
                return;
            
            Vector3 velocity = aiCharacter.animator.deltaPosition;

            aiCharacter.characterController.Move(velocity);
            aiCharacter.transform.rotation *= aiCharacter.animator.deltaRotation;
        }
        else
        {
            if (!aiCharacter.isGrounded)
                return;
            
            Vector3 velocity = aiCharacter.animator.deltaPosition;

            aiCharacter.characterController.Move(velocity);
            aiCharacter.transform.position = Vector3.SmoothDamp(transform.position,
                aiCharacter.characterNetworkManager.networkPostion.Value,
                ref aiCharacter.characterNetworkManager.networkPositionVelocity,
                aiCharacter.characterNetworkManager.networkPositionSmoothTime);
            aiCharacter.transform.rotation *= aiCharacter.animator.deltaRotation;
        }
    }
    */

    // NOVO - GIRO/COLISAO (2026-10-07): os estados Turn_* usam a tag "Pivot".
    // Inclui a transicao de saida para nao misturar o fim do giro com a navegacao.
    public bool IsPivoting
    {
        get
        {
            if (aiCharacter == null || aiCharacter.animator == null)
                return false;

            for (int layer = 0; layer < aiCharacter.animator.layerCount; layer++)
            {
                if (layer > 0 && aiCharacter.animator.GetLayerWeight(layer) <= 0)
                    continue;

                if (aiCharacter.animator.GetCurrentAnimatorStateInfo(layer).IsTag("Pivot"))
                    return true;

                if (aiCharacter.animator.IsInTransition(layer) &&
                    aiCharacter.animator.GetNextAnimatorStateInfo(layer).IsTag("Pivot"))
                    return true;
            }

            return false;
        }
    }

    private void OnAnimatorMove()
    {
        // O dono calcula o movimento; CharacterManager interpola a pose nos demais clientes.
        if (!aiCharacter.IsOwner || !aiCharacter.aiCharacterLocomotionManager.isGrounded)
            return;

        if (IsPivoting)
        {
            CharacterManager target = aiCharacter.aiCharacterCombatManager.currentTarget;
            if (target == null)
                return;

            Vector3 direction = target.transform.position - aiCharacter.transform.position;
            direction.y = 0;
            if (direction.sqrMagnitude < 0.0001f)
                return;

            // Mantem o ritmo dos passos da animacao, mas para exatamente na direcao do alvo.
            // O balanço de retorno do clip nao pode fazer o inimigo passar do alvo ou oscilar.
            float turnStep = Mathf.Abs(Mathf.DeltaAngle(0, aiCharacter.animator.deltaRotation.eulerAngles.y))
                * pivotRotationScale;
            aiCharacter.transform.rotation = Quaternion.RotateTowards(
                aiCharacter.transform.rotation, Quaternion.LookRotation(direction), turnStep);
            return; // Giro parado: ignora o deslocamento lateral/vertical gravado no clip.
        }

        // O balanço do idle nao deve deslocar o corpo nem empurrar outro personagem.
        if (!applyRootMotion && !aiCharacter.aiCharacterNetworkManager.isMoving.Value)
            return;

        Vector3 displacement = aiCharacter.animator.deltaPosition;
        displacement.y = 0; // A gravidade pertence ao CharacterLocomotionManager.
        aiCharacter.characterController.Move(displacement);

        // Na locomocao, somente o gerenciador de navegacao controla a direcao.
        if (applyRootMotion)
            aiCharacter.transform.rotation *= aiCharacter.animator.deltaRotation;
    }
}
