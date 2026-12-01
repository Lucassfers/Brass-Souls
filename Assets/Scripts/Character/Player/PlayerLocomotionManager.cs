using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;


public class PlayerLocomotionManager : CharacterLocomotionManager
{
    PlayerManager player;

    // Esses valores estão sendo pegos do PlayerInputManager
    [HideInInspector] public float verticalMovement;
    [HideInInspector] public float horizontalMovement;
    [HideInInspector] public float moveAmount;

    [Header("MOVEMENT SETTINGS")]
    private Vector3 moveDirection;
    private Vector3 targetRotationDirection;
    // VELOCIDADES IGUAIS AOS PÉS DAS ANIMAÇÕES (core_oh_walk 1.35, run 3.78, sprint 5.32 x 1.07); SPRINT ~1.5x A CORRIDA COMO NO ELDEN RING
    [SerializeField] float walkingSpeed = 1.35f;
    [SerializeField] float runningSpeed = 3.8f;
    [SerializeField] float sprintingSpeed = 5.7f;
    [SerializeField] float blockingSpeed = 1.25f; // GUARDA ANDANDO (straight_sword_off_walk_guard 1.23)
    [SerializeField] float rotationSpeed = 15;
    [SerializeField] float sprintingStaminaCost = 2;

    [Header("Jump")]
    [SerializeField] float jumpStaminaCost = 5;
    [SerializeField] float jumpHeight = 4;
    [SerializeField] float jumpForwardSpeed = 5;
    [SerializeField] float freeFallSpeed = 2;
    private Vector3 jumpDirection;

    [Header("DODGE")]
    [SerializeField] float dodgeStaminaCost = 25;

    private Vector3 rollDirection;
    [SerializeField] float rollSpeed = 4.5f;
    [SerializeField] float backstepSpeed = 3f;
    private float currentActionMoveSpeed;

    [Header("Quebráveis")]
    // FOLGA ALÉM DO RAIO DO CHARACTER CONTROLLER: ELE PARA ENCOSTADO NO BARRIL, ENTÃO A CÁPSULA PRECISA PASSAR UM POUCO DELE
    [SerializeField] float rollBreakMargin = 0.3f;
    private static readonly Collider[] rollBreakResults = new Collider[16];

    // override é usado para sobrescrever a função virtual da classe pai, nesse caso a função Awake da CharacterLocomotionManager
    protected override void Awake()
    {
        base.Awake();

        player = GetComponent<PlayerManager>();
        currentActionMoveSpeed = rollSpeed;
    }

    protected override void Update()
    {
        if (player.IsOwner)
        {
            if (!WorldSaveGameManager.instance.IsWorldScene(SceneManager.GetActiveScene().buildIndex))
                return;
            base.Update();

            player.characterNetworkManager.verticalMovement.Value = verticalMovement;
            player.characterNetworkManager.horizontalMovement.Value = horizontalMovement;
            player.characterNetworkManager.moveAmount.Value = moveAmount;

            // ROLAMENTO (Roll_Forward_01, NÃO O BACKSTEP) QUEBRA BARRIS E CAIXAS NO CAMINHO
            if (isRolling && player.isPerformingAction)
                HandleRollBreakables();
        }
        else
        {
            verticalMovement = player.characterNetworkManager.verticalMovement.Value;
            horizontalMovement = player.characterNetworkManager.horizontalMovement.Value;
            moveAmount = player.characterNetworkManager.moveAmount.Value;

            if (!player.playerNetworkManager.isLockedOn.Value || player.playerNetworkManager.isSprinting.Value)
            {
                player.playerAnimatorManager.UpdateAnimatorMovementParameters(0, moveAmount, player.playerNetworkManager.isSprinting.Value);
            }
            else
            {
                player.playerAnimatorManager.UpdateAnimatorMovementParameters(horizontalMovement, verticalMovement, player.playerNetworkManager.isSprinting.Value);
            }
        }
    }
    // protected override void Update()
    // {
    //     base.Update();

    //     if (player.IsOwner)
    //     {
    //         player.characterNetworkManager.verticalMovement.Value = verticalMovement;
    //         player.characterNetworkManager.horizontalMovement.Value = horizontalMovement;
    //         player.characterNetworkManager.moveAmount.Value = moveAmount;
    //     }
    //     else
    //     {
    //         verticalMovement = player.characterNetworkManager.verticalMovement.Value;
    //         horizontalMovement = player.characterNetworkManager.horizontalMovement.Value;
    //         moveAmount = player.characterNetworkManager.moveAmount.Value;

    //         // SE NÃO ESTIVERMOS LOCKADO, VAI USAR APENAS O MOVE AMOUNT
    //         player.playerAnimatorManager.UpdateAnimatorMovementParameters(0, moveAmount, player.playerNetworkManager.isSprinting.Value);

    //         // SE ESTIVERMOS LOCKADOS, VAI USAR O HORIZONTAL E O VERTICAL PARA CONTROLAR AS ANIMAÇÕES DE MOVIMENTO PARA OS LADOS E PARA FRENTE E PARA TRÁS
    //     }

    // }
    private void HandleRollBreakables()
    {
        CharacterController cc = player.characterController;
        if (cc == null)
            return;

        Vector3 centro = transform.TransformPoint(cc.center) + transform.forward * 0.2f;
        float meiaAltura = Mathf.Max(0f, cc.height * 0.5f - cc.radius);
        Vector3 pontaDeCima = centro + Vector3.up * meiaAltura;
        Vector3 pontaDeBaixo = centro - Vector3.up * meiaAltura;

        int quantidade = Physics.OverlapCapsuleNonAlloc(pontaDeBaixo, pontaDeCima, cc.radius + rollBreakMargin,
            rollBreakResults, ~0, QueryTriggerInteraction.Ignore);

        for (int i = 0; i < quantidade; i++)
        {
            if (BreakableObject.TryGetFromCollider(rollBreakResults[i], out BreakableObject breakable))
                breakable.RequestBreak(player, transform.position, BreakableObject.BreakSource.Roll);
        }
    }

    public void HandleAllMovement()
    {

        HandleGroundedMovement();
        HandleRotation();
        HandleJumpingMovement();
        HandleFreeFallMovement();
    }

    private void GetMovementValues()
    {
        verticalMovement = PlayerInputManager.instance.verticalInput;
        horizontalMovement = PlayerInputManager.instance.horizontalInput;
        moveAmount = PlayerInputManager.instance.moveAmount;


    }

    // HandleGroundedMovement é a função que vai lidar com o movimento do player quando ele estiver no chão, como andar, correr, pular, etc
    private void HandleGroundedMovement()
    {
        if (!canMove)
        {
            //HandleActionMovement();
            return;
        }

        GetMovementValues();

        // O movimento é baseado na direção da camera e nos inputs do player, 
        // então o player sempre vai se mover para a direção que a camera estiver olhando, 
        // e os inputs do player vão determinar a velocidade do movimento
        moveDirection = PlayerCamera.instance.transform.forward * verticalMovement;
        moveDirection = moveDirection + PlayerCamera.instance.transform.right * horizontalMovement;
        moveDirection.Normalize(); // Isso é para evitar que o player se mova mais rápido quando ele estiver se movendo na diagonal, porque a soma dos vetores forward e right pode resultar em um vetor com magnitude maior que 1
        moveDirection.y = 0; // Isso é para evitar que o player se mova para cima ou para baixo quando a câmera estiver inclinada para cima ou para baixo

        // DE GUARDA SÓ DÁ PARA ANDAR, COMO NO ELDEN RING (A ÁRVORE DE BLOQUEIO SÓ TEM A CAMINHADA DE GUARDA)
        if (player.playerNetworkManager.isBlocking.Value)
        {
            player.characterController.Move(moveDirection * blockingSpeed * Time.deltaTime);
            return;
        }

        if (player.playerNetworkManager.isSprinting.Value)
        {
            player.characterController.Move(moveDirection * sprintingSpeed * Time.deltaTime);
        }
        else
        {

            if (PlayerInputManager.instance.moveAmount > 0.5f)
            {
                // CORRE
                // Time.deltaTime é usado para tornar o movimento independente do frame rate, 
                // ou seja, o player vai se mover a mesma velocidade em qualquer máquina, 
                // mesmo que a máquina tenha um frame rate mais baixo ou mais alto
                player.characterController.Move(moveDirection * runningSpeed * Time.deltaTime);
            }
            else if (PlayerInputManager.instance.moveAmount <= 0.5f)
            {
                // CAMINHA
                player.characterController.Move(moveDirection * walkingSpeed * Time.deltaTime);

            }

        }

    }

    private void HandleJumpingMovement()
    {
        if (player.playerNetworkManager.isJumping.Value)
        {
            player.characterController.Move(jumpDirection * jumpForwardSpeed * Time.deltaTime);
        }
    }

    private void HandleFreeFallMovement()
    {
        if (!isGrounded)
        {
            Vector3 freeFallDirection;
            freeFallDirection = PlayerCamera.instance.transform.forward * PlayerInputManager.instance.verticalInput;
            freeFallDirection = freeFallDirection + PlayerCamera.instance.transform.right * PlayerInputManager.instance.horizontalInput;
            freeFallDirection.y = 0;
            player.characterController.Move(freeFallDirection * freeFallSpeed * Time.deltaTime);
        }
    }

    private void HandleActionMovement()
    {
        // Enquanto o personagem estiver em uma ação (ex: roll), ele se desloca
        // apenas na direção capturada no momento do dodge.
        if (!player.isPerformingAction)
            return;

        if (rollDirection == Vector3.zero)
            return;

        player.characterController.Move(rollDirection * currentActionMoveSpeed * Time.deltaTime);
    }

    private void HandleRotation()
    {
        if (player.isDead.Value)
            return;

        if (!canRotate)
            return;

        if (player.playerNetworkManager.isLockedOn.Value)
        {
            if (player.playerNetworkManager.isSprinting.Value || player.playerLocomotionManager.isRolling)
            {
                Vector3 targetDirection = Vector3.zero;
                targetDirection = PlayerCamera.instance.cameraObject.transform.forward * verticalMovement;
                // METODO ANTIGO: substituia W/S por A/D e mantinha o personagem virado de lado nas diagonais.
                // targetDirection = PlayerCamera.instance.cameraObject.transform.right * horizontalMovement;
                targetDirection += PlayerCamera.instance.cameraObject.transform.right * horizontalMovement;
                targetDirection.Normalize();
                targetDirection.y = 0;

                if (targetDirection == Vector3.zero)
                {
                    targetDirection = transform.forward;
                }

                Quaternion targetRotation = Quaternion.LookRotation(targetDirection);
                Quaternion finalRotation = Quaternion.Slerp(transform.rotation, targetRotation, rotationSpeed * Time.deltaTime);
                transform.rotation = finalRotation;
            }
            else
            {
                if (player.playerCombatManager.currentTarget == null)
                    return;

                Vector3 targetDirection;
                targetDirection = player.playerCombatManager.currentTarget.transform.position - transform.position;
                targetDirection.y = 0;
                targetDirection.Normalize();

                Quaternion targetRotation = Quaternion.LookRotation(targetDirection);
                Quaternion finalRotation = Quaternion.Slerp(transform.rotation, targetRotation, rotationSpeed * Time.deltaTime);
                transform.rotation = finalRotation;
            }
        }
        else
        {
            targetRotationDirection = Vector3.zero;
            targetRotationDirection = PlayerCamera.instance.cameraObject.transform.forward * verticalMovement;
            targetRotationDirection = targetRotationDirection + PlayerCamera.instance.cameraObject.transform.right * horizontalMovement;
            targetRotationDirection.Normalize();
            targetRotationDirection.y = 0;


            if (targetRotationDirection == Vector3.zero)
            {
                targetRotationDirection = transform.forward;
            }

            Quaternion newRotation = Quaternion.LookRotation(targetRotationDirection);
            Quaternion targetRotation = Quaternion.Slerp(transform.rotation, newRotation, rotationSpeed * Time.deltaTime);
            transform.rotation = targetRotation;
        }

    }

    public void HandleSprinting()
    {
        if (player.isPerformingAction)
        {
            player.playerNetworkManager.isSprinting.Value = false;
        }

        if (player.playerNetworkManager.currentStamina.Value <= 0 || player.playerNetworkManager.isBlocking.Value)
        {
            player.playerNetworkManager.isSprinting.Value = false;
            return;
        }

        if (moveAmount > 0.5f)
        {
            player.playerNetworkManager.isSprinting.Value = true;
        }
        else
        {
            player.playerNetworkManager.isSprinting.Value = false;
        }

        if (player.playerNetworkManager.isSprinting.Value)
        {
            player.playerNetworkManager.currentStamina.Value -= sprintingStaminaCost * Time.deltaTime;
        }
    }

    // Como no Elden Ring: a esquiva corta a recuperação do ataque (depois do golpe, mesma janela do combo)
    // e o fim do rolamento/backstep. Atordoamento, quedas e interações não são canceláveis.
    const float FimCancelavelDaEsquiva = 0.7f;

    public bool PodeCancelarComEsquiva()
    {
        if (player.playerCombatManager.canComboWithMainHandWeapon)
            return true;

        int camada = player.animator.GetLayerIndex("Action Override");
        if (camada < 0 || player.animator.IsInTransition(camada))
            return false;

        AnimatorStateInfo estado = player.animator.GetCurrentAnimatorStateInfo(camada);
        return (estado.IsName("Roll_Forward_01") || estado.IsName("Back_Step_01")) && estado.normalizedTime >= FimCancelavelDaEsquiva;
    }

    // Encerra o ataque em recuperação antes de outra ação tomar o lugar dele.
    public void EncerrarRecuperacaoDoAtaque()
    {
        if (player.playerNetworkManager.isAttacking.Value)
        {
            player.playerEquipmentManager.CloseDamageCollider();
            player.playerNetworkManager.isAttacking.Value = false;
        }
        player.playerNetworkManager.isChargingAttack.Value = false;
        player.playerCombatManager.canComboWithMainHandWeapon = false;
    }

    public bool AttemptToPerformDodge()
    {
        if (player.isPerformingAction && !PodeCancelarComEsquiva())
            return false;

        if (player.playerNetworkManager.currentStamina.Value <= 0)
            return false;

        if (player.isPerformingAction)
        {
            EncerrarRecuperacaoDoAtaque();
            player.characterCombatManager.DisableCanDoRollingAttack();
            player.characterCombatManager.DisableCanDoBackstepAttack();
        }

        // Esquivar abaixa a guarda; ela volta sozinha no fim se o botão continuar segurado.
        player.playerNetworkManager.isBlocking.Value = false;

        // SE ESTAMOS MOVENDO ENQUANTO APERTAMOS PARA DAR UM DODGE, O PERSONAGEM VAI DAR UM ROLL
        if (PlayerInputManager.instance.moveAmount > 0)
        {
            rollDirection = PlayerCamera.instance.cameraObject.transform.forward * PlayerInputManager.instance.verticalInput;
            rollDirection += PlayerCamera.instance.cameraObject.transform.right * PlayerInputManager.instance.horizontalInput;
            rollDirection.y = 0;
            rollDirection.Normalize();

            Quaternion playerRotation = Quaternion.LookRotation(rollDirection);
            player.transform.rotation = playerRotation;

            player.playerAnimatorManager.PlayTargetActionAnimation("Roll_Forward_01", true, true);
            currentActionMoveSpeed = rollSpeed;

            player.playerLocomotionManager.isRolling = true;
        }
        // SE NÃO ESTAMOS MOVENDO ENQUANTO APERTAMOS PARA DAR UM DODGE, O PERSONAGEM VAI DAR UM BACKSTEP
        else
        {
            // Define a direção do roll para o backstep (mover para trás do próprio jogador)
            rollDirection = -transform.forward;
            rollDirection.y = 0;
            rollDirection.Normalize();
            currentActionMoveSpeed = backstepSpeed;
            isRolling = false;   // pode vir encadeado de um rolamento

            player.playerAnimatorManager.PlayTargetActionAnimation("Back_Step_01", true, true);
        }

        player.playerNetworkManager.currentStamina.Value -= dodgeStaminaCost;
        return true;
    }

    public void AttemptToPerformJump()
    {
        // Se tiver executando alguma ação, nao vai conseguir pular 
        if (player.isPerformingAction)
            return;

        if (player.playerNetworkManager.currentStamina.Value <= 0)
            return;

        if (player.playerNetworkManager.isJumping.Value)
            return;

        if (!isGrounded)
            return;
        // Se estivermos usando a arma com as duas mãos, execute a animação de salto com as duas mãos; caso contrário, execute a animação com uma mão (a fazer).
        // player.playerAnimatorManager.PlayTargetActionAnimation("Main_Jump_Lift_01", false);
        player.playerAnimatorManager.PlayTargetActionAnimation("Main_Jump_Lift_01", false, false, true, true);

        player.playerNetworkManager.isJumping.Value = true;
        ApplyJumpingVelocity();

        player.playerNetworkManager.currentStamina.Value -= jumpStaminaCost;

        jumpDirection = PlayerCamera.instance.cameraObject.transform.forward * PlayerInputManager.instance.verticalInput;
        jumpDirection += PlayerCamera.instance.cameraObject.transform.right * PlayerInputManager.instance.horizontalInput;
        jumpDirection.y = 0;

        if (jumpDirection != Vector3.zero)
        {

            if (player.playerNetworkManager.isSprinting.Value)
            {
                jumpDirection *= 1;
            }
            else if (PlayerInputManager.instance.moveAmount > 0.5f)
            {
                jumpDirection *= 0.5f;
            }
            else if (PlayerInputManager.instance.moveAmount <= 0.5f)
            {
                jumpDirection *= 0.5f;
            }
        }
    }

    public void ApplyJumpingVelocity()
    {
        // Aplicando velocidade com base na força da gravidade
        yVelocity.y = Mathf.Sqrt(jumpHeight * -2 * gravityForce);
    }

}
