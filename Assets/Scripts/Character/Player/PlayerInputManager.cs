using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.InputSystem;

public class PlayerInputManager : MonoBehaviour
{
    public static PlayerInputManager instance;
    public PlayerManager player;
    PlayerControls playerControls;

    [Header("CAMERA MOVEMENT INPUT")]
    [SerializeField] Vector2 cameraInput;
    public float cameraHorizontalInput;
    public float cameraVerticalInput;
    public bool IsCurrentDeviceMouse { get; private set; }

    [Header("MOVEMENT INPUT")]
    [SerializeField] Vector2 movementInput;
    public float horizontalInput;
    public float verticalInput;
    public float moveAmount;

    // TOLERÂNCIA PARA PARAR: TEMPO QUE O INPUT PRECISA FICAR ZERADO ANTES DE DESLIGAR O isMoving
    // EVITA QUE O PLAYER "TRAVE" NA ANIMAÇÃO AO TROCAR RÁPIDO DE DIREÇÃO (EX: SOLTAR A E APERTAR D)
    [SerializeField] float stopMovingDelay = 0.1f;
    private float stopMovingTimer = 0f;

    [Header("PLAYER ACTION INPUT")]
    [SerializeField] bool dodgeInput = false;
    [SerializeField] bool sprintInput = false;
    [SerializeField] bool jumpInput = false;
    [SerializeField] bool M1_Input = false;
    [SerializeField] bool switch_Right_Weapon_Input = false;
    [SerializeField] bool switch_Left_Weapon_Input = false;
    [SerializeField] bool interaction_Input = false;

    // Responsividade no estilo Elden Ring: o último comando de ação (esquiva, ataque leve ou pesado) fica guardado
    // e sai no primeiro momento possível (fim do golpe, janela de combo, fim do rolamento). Um comando novo
    // substitui o anterior. 0,9 s cobre um aperto logo no começo do golpe (a recuperação abre em ~0,9 s).
    const float JanelaDoBuffer = 0.9f;
    private float dodgeBufferTimer = 0f;

    // Defesa por botão segurado: entra sozinha quando a ação acaba. Um clique rápido mantém a guarda por um instante.
    const float DuracaoDoToqueDeDefesa = 0.25f;
    private bool defesaSegurada = false;
    private float defesaToqueAte = 0f;
    private bool parryInput = false;

    [Header("LOCK ON INPUT")]
    [SerializeField] bool lockOn_Input = false;
    [SerializeField] bool lockOn_Left_Input = false;
    [SerializeField] bool lockOn_Right_Input = false;
    private Coroutine lockOnCoroutine;

    [Header("MOUSE LOCK ON SWITCHING")]
    [Tooltip("Delta horizontal minimo por frame para trocar de alvo.")]
    [SerializeField, Min(1f)] float mouseLockOnThreshold = 40f;
    [Tooltip("O mouse precisa cair abaixo deste delta para permitir outra puxada.")]
    [SerializeField, Min(0f)] float mouseLockOnResetThreshold = 10f;
    [SerializeField, Min(0f)] float mouseLockOnCooldown = 0.25f;
    private Vector2 mouseLockOnDelta;
    private bool mouseLockOnReady = true;
    private float nextMouseLockOnSwitchTime;

    [Header("HEAVY ATTACK INPUT")]
    [SerializeField] bool M1Heavy_Input = false;
    [SerializeField] bool Hold_M1Heavy_Input = false;

    [Header("QUED INPUTS")]
    private bool input_Que_Is_Active = false;
    [SerializeField] float que_Input_Timer = 0;
    [SerializeField] bool que_M1_Input = false;
    [SerializeField] bool que_M1Heavy_Input = false;


    private void Awake()
    {
        if (instance == null)
        {
            instance = this;
        }
        else
        {
            Destroy(gameObject);
        }

    }

    private void Start()
    {
        DontDestroyOnLoad(gameObject);

        // QUANDO UMA CENA MUDA, ESSE CODIGO RODA
        SceneManager.activeSceneChanged += OnSceneChange;
        
        instance.enabled = false;

        if (playerControls != null)
        {
            playerControls.Disable();
        }
    }

    // QUANDO UMA CENA MUDA ESSA FUNÇÃO RODA
    private void OnSceneChange(Scene oldScene, Scene newScene)
    {
        // SE A NOVA CENA FOR A CENA DO MUNDO, O SCRIPT DO CONTROLE DO PLAYER É HABILITADO
        if (WorldSaveGameManager.instance.IsWorldScene(newScene.buildIndex))
        {
            instance.enabled = true;

            if (playerControls != null)
            {
                playerControls.Enable();
            }
        }
        // SE A NOVA CENA NÃO FOR A CENA DO MUNDO, O SCRIPT DO CONTROLE DO PLAYER É DESABILITADO
        // ISSO É IMPORTANTE PARA QUE O CONTROLE DO PLAYER NÃO INTERFIRA NAS OUTRAS CENAS, COMO O MENU PRINCIPAL
        else
        {
            instance.enabled = false;

            if (playerControls != null)
            {
                playerControls.Disable();
            }
        }
    }

    private void OnEnable()
    {
        if (playerControls == null)
        {
            playerControls = new PlayerControls();

            playerControls.PlayerMovement.Movement.performed += i => movementInput = i.ReadValue<Vector2>();
            playerControls.PlayerCamera.Camera.performed += OnCameraInput;
            playerControls.PlayerCamera.Camera.canceled += OnCameraInput;

            playerControls.PlayerActions.Dodge.performed += i =>
            {
                dodgeInput = true;
                LimparFilaDeAtaques();   // o último comando vale
            };
            // PULO DESATIVADO: deixava o player pular por cima de cercas e obstáculos. Para religar, descomente.
            // playerControls.PlayerActions.Jump.performed += i => jumpInput = true;
            playerControls.PlayerActions.SwitchRightWeapon.performed += i => switch_Right_Weapon_Input = true;
            playerControls.PlayerActions.SwitchLeftWeapon.performed += i => switch_Left_Weapon_Input = true;
            playerControls.PlayerActions.Interact.performed += i => interaction_Input = true;

            // ATACK INPUTS
            // Atacar descarta uma esquiva guardada: o último comando vale.
            playerControls.PlayerActions.M1.performed += i => { M1_Input = true; dodgeBufferTimer = 0f; };
            playerControls.PlayerActions.M1Heavy.performed += i => { M1Heavy_Input = true; dodgeBufferTimer = 0f; };
            playerControls.PlayerActions.HoldM1Heavy.performed += i => Hold_M1Heavy_Input = true;
            playerControls.PlayerActions.HoldM1Heavy.canceled += i => Hold_M1Heavy_Input = false;
            playerControls.PlayerActions.M2.performed += i =>
            {
                parryInput = true;
                defesaSegurada = true;
                defesaToqueAte = Time.time + DuracaoDoToqueDeDefesa;
            };
            // Soltar não abaixa a guarda aqui: o HandleM2Input faz isso, respeitando o tempo mínimo do clique.
            playerControls.PlayerActions.M2.canceled += i => defesaSegurada = false;

            // LOCK ON INPUT
            playerControls.PlayerActions.LockOn.performed += i => lockOn_Input = true;
            // METODO ANTIGO: as duas actions de Mouse Delta acionavam ambos os lados.
            // playerControls.PlayerActions.SeekLeftLockOnTarget.performed += i => lockOn_Left_Input = true;
            // playerControls.PlayerActions.SeekRightLockOnTarget.performed += i => lockOn_Right_Input = true;
            playerControls.PlayerActions.SeekLeftLockOnTarget.performed += i => OnLockOnSeekInput(i, true);
            playerControls.PlayerActions.SeekLeftLockOnTarget.canceled += i => OnLockOnSeekInput(i, true);
            playerControls.PlayerActions.SeekRightLockOnTarget.performed += i => OnLockOnSeekInput(i, false);
            playerControls.PlayerActions.SeekRightLockOnTarget.canceled += i => OnLockOnSeekInput(i, false);

            // SEGURAR O BOTÃO DE SPRINT VAI DEIXAR O SPRINT INPUT COMO TRUE, E SOLTAR O BOTÃO VAI DEIXAR O SPRINT INPUT COMO FALSE
            playerControls.PlayerActions.Sprint.performed += i => sprintInput = true;
            playerControls.PlayerActions.Sprint.canceled += i => sprintInput = false;

            // QUEUED INPUTS
            playerControls.PlayerActions.QueM1.performed += i => QueInput(ref que_M1_Input);
            playerControls.PlayerActions.QueM1Heavy.performed += i => QueInput(ref que_M1Heavy_Input);
        }

        playerControls.Enable();
    }

    private void OnDisable()
    {
        playerControls?.Disable();
        ResetInputs();
    }

    private void OnDestroy()
    {
        // A CENA ANTIGA É DESTRUIDA, IMPORTANTE PARA NÃO HAVER EXCESSO DE MEMORIA
        SceneManager.activeSceneChanged -= OnSceneChange;
        playerControls?.Disable();
        playerControls?.Dispose();
        playerControls = null;

        if (instance == this)
            instance = null;
    }

    // SE MINIMIZAR O JOGO PARA DE LER OS INPUTS
    private void OnApplicationFocus(bool focus)
    {
        if (enabled && playerControls != null)
        {
            if (focus)
            {
                playerControls.Enable();
            }
            else
            {
                playerControls.Disable();
                ResetInputs();
            }
        }
    }
    private void Update()
    {
        
        HandleAllInputs();
    }

    private void HandleAllInputs()
    {
        // A cena pode ativar o input antes do spawn, ou depois que a sessao termina.
        // Somente o jogador local conectado pode consumir inputs e escrever na rede.
        if (player == null || !player.IsSpawned || !player.IsOwner || player.playerNetworkManager == null)
        {
            ResetInputs();
            return;
        }

        HandleLockOnInput();
        HandleLockOnSwitchTargetInput();
        HandleMovementInput();
        HandleCameraMovementInput();
        HandleDodgeInput();
        HandleSprinting();
        HandleJumpInput();
        HandleM1Input();
        HandleHeavyAttackInput();
        HandleChargeHeavyAttackInput();
        HandleSwitchRightWeaponInput();
        HandleSwitchLeftWeaponInput();
        HandleQuedInputs();
        HandleInteractionInput();
        HandleParryInput();
        HandleM2Input();
    }

    private void ResetInputs()
    {
        // Nao execute comandos acumulados no menu/carregamento no proximo spawn.
        movementInput = cameraInput = mouseLockOnDelta = Vector2.zero;
        horizontalInput = verticalInput = moveAmount = 0f;
        stopMovingTimer = 0f;
        cameraHorizontalInput = cameraVerticalInput = 0f;
        dodgeInput = sprintInput = jumpInput = M1_Input = false;
        // NOVO - BUFFER DE ESQUIVA (2026-11-16)
        dodgeBufferTimer = 0f;
        defesaSegurada = false;
        defesaToqueAte = 0f;
        parryInput = false;
        LimparFilaDeAtaques();
        M1Heavy_Input = Hold_M1Heavy_Input = false;
        switch_Right_Weapon_Input = switch_Left_Weapon_Input = false;
        lockOn_Input = lockOn_Left_Input = lockOn_Right_Input = false;
        mouseLockOnReady = true;
        nextMouseLockOnSwitchTime = 0f;

        if (lockOnCoroutine != null)
        {
            StopCoroutine(lockOnCoroutine);
            lockOnCoroutine = null;
        }
    }

    private void HandleLockOnInput()
    {
        if (player.playerNetworkManager.isLockedOn.Value)
        {
            // ANTES: if (currentTarget == null) return;  -> com o alvo despawnado o lock-on ficava ligado para sempre
            // (nem o botão de lock-on desligava, porque o return vinha antes) e a câmera não girava mais.
            if (player.playerCombatManager.currentTarget == null)
            {
                PlayerCamera.instance.ClearLockOnTargets();
                player.playerNetworkManager.isLockedOn.Value = false;
                lockOn_Input = false;
                return;
            }

            if (player.playerCombatManager.currentTarget.isDead.Value)
            {
                player.playerNetworkManager.isLockedOn.Value = false;

                if (lockOnCoroutine != null)
                    StopCoroutine(lockOnCoroutine);

                lockOnCoroutine = StartCoroutine(PlayerCamera.instance.WaitThenFindNewTarget());
            }

            // METODO ANTIGO: voltava ao alvo mais proximo a cada frame, desfazendo a troca.
            // if (lockOnCoroutine != null)
            //     StopCoroutine(lockOnCoroutine);
            // lockOnCoroutine = StartCoroutine(PlayerCamera.instance.WaitThenFindNewTarget());
        }

        if (lockOn_Input && player.playerNetworkManager.isLockedOn.Value)
        {
            lockOn_Input = false;  // DESATIVA O LOCK ON
            PlayerCamera.instance.ClearLockOnTargets();
            player.playerNetworkManager.isLockedOn.Value = false;
            return;
        }

        if (lockOn_Input && !player.playerNetworkManager.isLockedOn.Value)
        {
            lockOn_Input = false;
            
            PlayerCamera.instance.HandleLocatingLockOnTargets();

            if (PlayerCamera.instance.nearestLockOnTarget != null)
            {
                player.playerCombatManager.SetTarget(PlayerCamera.instance.nearestLockOnTarget);
                player.playerNetworkManager.isLockedOn.Value = true;
            }
        }
    }

    private void HandleLockOnSwitchTargetInput()
    {
        HandleMouseLockOnSwitchInput();

        if (lockOn_Left_Input)
        {
            lockOn_Left_Input = false;

            if (player.playerNetworkManager.isLockedOn.Value)
            {
                PlayerCamera.instance.HandleLocatingLockOnTargets();

                if (PlayerCamera.instance.leftLockOnTarget != null)
                {
                    player.playerCombatManager.SetTarget(PlayerCamera.instance.leftLockOnTarget);
                }
            }
        }

        if (lockOn_Right_Input)
        {
            lockOn_Right_Input = false;

            if (player.playerNetworkManager.isLockedOn.Value)
            {
                PlayerCamera.instance.HandleLocatingLockOnTargets();

                if (PlayerCamera.instance.rightLockOnTarget != null)
                {
                    player.playerCombatManager.SetTarget(PlayerCamera.instance.rightLockOnTarget);
                }
            }
        }
    }

    private void OnLockOnSeekInput(InputAction.CallbackContext context, bool seekLeft)
    {
        if (context.control.device is Mouse)
        {
            // Delta acumula no Input System: guarde o valor final, sem somar os callbacks.
            // O cancelamento tambem atualiza para zero quando o mouse para.
            mouseLockOnDelta = context.ReadValue<Vector2>();
            return;
        }

        // Preserva o caminho das actions direcionais para controles que nao sejam mouse.
        if (context.performed)
        {
            if (seekLeft)
                lockOn_Left_Input = true;
            else
                lockOn_Right_Input = true;
        }
    }

    private void HandleMouseLockOnSwitchInput()
    {
        if (!player.playerNetworkManager.isLockedOn.Value || player.playerCombatManager.currentTarget == null)
        {
            mouseLockOnReady = true;
            return;
        }

        float horizontalDelta = Mathf.Abs(mouseLockOnDelta.x);
        float verticalDelta = Mathf.Abs(mouseLockOnDelta.y);
        float resetThreshold = Mathf.Min(mouseLockOnResetThreshold, mouseLockOnThreshold * 0.5f);

        // Avalia uma vez por Update: o reset automatico do delta entre frames
        // nao deve rearmar a troca dentro dos callbacks do Input System.
        if (Mathf.Max(horizontalDelta, verticalDelta) <= resetThreshold)
        {
            mouseLockOnReady = true;
            return;
        }

        if (!mouseLockOnReady || horizontalDelta <= mouseLockOnThreshold || horizontalDelta <= verticalDelta)
            return;

        // Consome a puxada mesmo durante o cooldown, evitando uma troca atrasada.
        mouseLockOnReady = false;
        if (Time.unscaledTime < nextMouseLockOnSwitchTime)
            return;

        nextMouseLockOnSwitchTime = Time.unscaledTime + mouseLockOnCooldown;
        lockOn_Left_Input = mouseLockOnDelta.x < 0f;
        lockOn_Right_Input = mouseLockOnDelta.x > 0f;
    }

    // MOVEMENT
    private void HandleMovementInput()
    {
        verticalInput = movementInput.y;
        horizontalInput = movementInput.x;

        // Clamp01 é usado para limitar o valor entre 0 e 1 E FICA MAIS PARECIDO COM DARK SOULS E ELDEN RING
        // Mathf.Abs é usado para pegar o valor absoluto, ou seja, transformar valores negativos em positivos, isso é importante para que o moveAmount seja sempre positivo, mesmo quando o player estiver se movendo para trás ou para os lados    
        moveAmount = Mathf.Clamp01(Mathf.Abs(verticalInput) + Mathf.Abs(horizontalInput));

        if (moveAmount <= 0.5 && moveAmount > 0)
        {
            moveAmount = 0.5f;
        }
        else if (moveAmount > 0.5 && moveAmount <= 1)
        {
            moveAmount = 1f;
        }

        // PASSAMOS 0 NA HORIZONTAL, PORQUE APENAS QUEREMOS CONTROLAR A ANIMAÇÃO DE MOVIMENTO PARA FRENTE E PARA TRÁS, NÃO PARA OS LADOS, PORQUE AS ANIMAÇÕES DE MOVIMENTO PARA OS LADOS SÃO CONTROLADAS PELA ROTAÇÃO DO PERSONAGEM, ENTÃO O HORIZONTAL VAI FICAR SEMPRE 0, E O VERTICAL VAI CONTROLAR AS ANIMAÇÕES DE MOVIMENTO PARA FRENTE E PARA TRÁS
        // USAMOS O HORIZONTAL QUANDO O PERSONAGEM ESTA SE MOVENDO PARA OS LADOS OU LOCKADO

        if (player == null) 
            return;

        UpdateIsMoving();

        
        // SE NÃO ESTIVERMOS LOCKADO, EVAI USAR APENAS O MOVE AMOUNT

        if (!player.playerNetworkManager.isLockedOn.Value || player.playerNetworkManager.isSprinting.Value)
        {
            player.playerAnimatorManager.UpdateAnimatorMovementParameters(0, moveAmount, player.playerNetworkManager.isSprinting.Value);
        }
        else
        {
            player.playerAnimatorManager.UpdateAnimatorMovementParameters(horizontalInput, verticalInput, player.playerNetworkManager.isSprinting.Value); 
        }

        // SE ESTIVERMOS LOCKADOS, EVAI USAR O HORIZONTAL E O VERTICAL PARA CONTROLAR AS ANIMAÇÕES DE MOVIMENTO PARA OS LADOS E PARA FRENTE E PARA TRÁS
    }

    // ATUALIZA O isMoving (QUE O ANIMATOR USA PARA TROCAR ENTRE "Idle" E "Locomotion") COM UMA TOLERÂNCIA PARA PARAR
    //
    // O PROBLEMA: AO TROCAR RÁPIDO DE DIREÇÃO (SOLTAR A E APERTAR D), O INPUT FICA (0, 0) POR 1 OU 2 FRAMES,
    // SEJA PELO INTERVALO ENTRE SOLTAR UMA TECLA E APERTAR A OUTRA, SEJA PORQUE A + D JUNTOS SE ANULAM.
    // SE O isMoving DESLIGASSE NESSE FRAME, O ANIMATOR COMEÇARIA A TRANSIÇÃO PARA O IDLE (0.25s, SEM PODER SER INTERROMPIDA)
    // E O PLAYER "PARARIA" A ANIMAÇÃO DE CORRER POR UM INSTANTE, MESMO JÁ ESTANDO COM A NOVA TECLA APERTADA.
    //
    // A SOLUÇÃO:
    // - SE TEM INPUT: LIGA O isMoving NA HORA E ZERA O CONTADOR
    // - SE NÃO TEM INPUT: SÓ DESLIGA O isMoving DEPOIS QUE O INPUT FICAR ZERADO POR "stopMovingDelay" SEGUNDOS SEGUIDOS
    // ASSIM UM "PISCO" DE POUCOS FRAMES É IGNORADO, MAS SOLTAR O DIRECIONAL DE VERDADE CONTINUA PARANDO O PLAYER
    private void UpdateIsMoving()
    {
        if (moveAmount != 0)
        {
            // TEM INPUT: COMEÇAR A ANDAR CONTINUA INSTANTÂNEO
            stopMovingTimer = 0f;
            player.playerNetworkManager.isMoving.Value = true;
            return;
        }

        // SEM INPUT: CONTA QUANTO TEMPO O INPUT ESTÁ ZERADO
        stopMovingTimer += Time.deltaTime;

        // SÓ CONSIDERA QUE O PLAYER PAROU QUANDO PASSAR DA TOLERÂNCIA
        if (stopMovingTimer >= stopMovingDelay)
        {
            player.playerNetworkManager.isMoving.Value = false;
        }
    }

    private void HandleCameraMovementInput()
    {
        cameraVerticalInput = cameraInput.y;
        cameraHorizontalInput = cameraInput.x;
    }

    private void OnCameraInput(InputAction.CallbackContext context)
    {
        cameraInput = context.ReadValue<Vector2>();
        IsCurrentDeviceMouse = context.control != null && context.control.device is Mouse;
    }

    // ACTION
    private void HandleDodgeInput()
    {
        // ANTES - BUFFER DE ESQUIVA (2026-11-16): apertar no meio de uma acao perdia o comando.
        // if (dodgeInput)
        // {
        //     dodgeInput = false;
        //
        //     player.playerLocomotionManager.AttemptToPerformDodge();
        // }
        // NOVO - BUFFER DE ESQUIVA (2026-11-16): guarda o aperto e esquiva assim que a acao atual terminar.
        if (dodgeInput)
        {
            dodgeInput = false;
            dodgeBufferTimer = JanelaDoBuffer;
        }

        if (dodgeBufferTimer <= 0)
            return;

        dodgeBufferTimer -= Time.deltaTime;

        // Sai na hora se estiver livre, ou cortando a recuperação do ataque / o fim do rolamento.
        if (player.playerLocomotionManager.AttemptToPerformDodge())
            dodgeBufferTimer = 0;
    }

    private void HandleSprinting()
    {
        if (sprintInput)
        {
            player.playerLocomotionManager.HandleSprinting();
        }
        else
        {
            player.playerNetworkManager.isSprinting.Value = false;
        }
    }

    private void HandleJumpInput()
    {
        if (jumpInput)
        {
            jumpInput = false;
            //
            player.playerLocomotionManager.AttemptToPerformJump();
        }
    }
    
    private void HandleM1Input()
    {
        if (M1_Input)
        {
            M1_Input = false;

            WeaponItem weapon = player.playerInventoryManager.currentRightHandWeapon;
            if (weapon == null || weapon.oh_M1_Action == null)
                return;

            player.playerNetworkManager.SetCharacterActionHand(true);

            player.playerCombatManager.PerformWeaponBasedAction(weapon.oh_M1_Action, weapon);
        }
    }

    private void HandleParryInput()
    {
        if (!parryInput)
            return;

        parryInput = false;
        WeaponItem weapon = player.playerInventoryManager.currentLeftHandWeapon;
        if (weapon == null || weapon.BrassSoulsAction == null)
            return;

        player.playerNetworkManager.SetCharacterActionHand(false);
        weapon.BrassSoulsAction.AttemptToPerformAction(player);
    }

     private void HandleM2Input()
    {
        // METODO ANTIGO: o Mouse 2 executava o BrassSoulsAction (Parry) da arma da mão esquerda.
        // WeaponItem weaponPerformingBrassSouls = player.playerCombatManager.SelectWeaponForBrassSouls();
        // if (weaponPerformingBrassSouls == null || weaponPerformingBrassSouls.BrassSoulsAction == null)
        //     return;
        //
        // weaponPerformingBrassSouls.BrassSoulsAction.AttemptToPerformAction(player);

        // DEFESA POR BOTÃO SEGURADO (estilo Elden Ring): avaliada todo frame, não só no clique.
        var rede = player.playerNetworkManager;
        bool querDefender = defesaSegurada || Time.time < defesaToqueAte;

        if (!querDefender)
        {
            if (rede.isBlocking.Value)
                rede.isBlocking.Value = false;
            return;
        }

        if (rede.isBlocking.Value)
        {
            // Atacar ou rolar abaixa a guarda; ela volta sozinha quando a ação acabar.
            if (player.playerAnimatorManager.EstaAtacando || (player.isPerformingAction && player.playerLocomotionManager.isRolling))
                rede.isBlocking.Value = false;
            return;
        }

        if (player.isPerformingAction)
        {
            // A guarda só corta a recuperação do ataque; no resto (rolamento, dano, interação) espera a ação acabar.
            if (!player.playerCombatManager.canComboWithMainHandWeapon)
                return;

            player.playerLocomotionManager.EncerrarRecuperacaoDoAtaque();
            player.playerAnimatorManager.PlayTargetActionAnimation("Action Override.Empty", false);
        }

        // MOUSE 2 (LB) EXECUTA A ACTION DA MÃO ESQUERDA (EX: OFF HAND MELEE ACTION = BLOQUEIO)
        WeaponItem weapon = player.playerInventoryManager.currentLeftHandWeapon;
        if (weapon == null || weapon.oh_M2_Action == null)
            return;

        player.playerNetworkManager.SetCharacterActionHand(false);
        player.playerCombatManager.PerformWeaponBasedAction(weapon.oh_M2_Action, weapon);
    }

    private void HandleHeavyAttackInput()
    {
        if (M1Heavy_Input)
        {
            M1Heavy_Input = false;

            WeaponItem weapon = player.playerInventoryManager.currentRightHandWeapon;
            if (weapon == null || weapon.oh_M1Heavy_Action == null)
                return;

            player.playerNetworkManager.SetCharacterActionHand(true);

            // SHIFT + CLIQUE DURANTE A CORRIDA VIRA ATAQUE CORRENDO (ACTION LEVE DECIDE A ANIMAÇÃO)
            if (player.playerNetworkManager.isSprinting.Value && weapon.oh_M1_Action != null)
            {
                player.playerCombatManager.PerformWeaponBasedAction(weapon.oh_M1_Action, weapon);
                return;
            }

            player.playerCombatManager.PerformWeaponBasedAction(weapon.oh_M1Heavy_Action, weapon);
        }
    }

    private void HandleChargeHeavyAttackInput()
    {
        if (player.isPerformingAction)
        {
            if (player.playerNetworkManager.isUsingRightHand.Value)
            {
                player.playerNetworkManager.isChargingAttack.Value = Hold_M1Heavy_Input;
            }
        }
    }

    private void HandleSwitchRightWeaponInput()
    {
        if (switch_Right_Weapon_Input)
        {
            switch_Right_Weapon_Input = false;
            player.playerEquipmentManager.SwitchRightWeapon();
        }
    }

    private void HandleSwitchLeftWeaponInput()
    {
        if (switch_Left_Weapon_Input)
        {
            switch_Left_Weapon_Input = false;
            player.playerEquipmentManager.SwitchLeftWeapon();
        }
    }

    private void HandleInteractionInput()
    {
        if (interaction_Input)
        {
            interaction_Input = false;

            player.playerInteractionManager.Interact();
        }
    }

    private void QueInput(ref bool quedInput) // PASSAR UMA REFERÊNCIA SIGNIFICA QUE PASSAMOS UM BOOL ESPECÍFICO, E NÃO O VALOR DESSE BOOL
    {
        que_M1_Input = false;
        que_M1Heavy_Input = false;

        if (player.isPerformingAction || player.playerNetworkManager.isJumping.Value)
        {
            quedInput = true;
            que_Input_Timer = JanelaDoBuffer;
            input_Que_Is_Active = true;
        }
    }

    private void LimparFilaDeAtaques()
    {
        que_M1_Input = false;
        que_M1Heavy_Input = false;
        input_Que_Is_Active = false;
        que_Input_Timer = 0;
    }

    private void ProcessQuedInput()
    {
        if (player.isDead.Value)
            return;

        if (que_M1_Input)
            M1_Input = true;
       
        if (que_M1Heavy_Input)
            M1Heavy_Input = true;
    }

    private void HandleQuedInputs()
    {
        if (input_Que_Is_Active)
        {
            if (que_Input_Timer > 0)
            {
                que_Input_Timer -= Time.deltaTime;

                // Só tenta quando o ataque pode sair de fato (evita mandar a ação para a rede a cada frame).
                var combate = player.playerCombatManager;
                bool podeAtacar = (!player.isPerformingAction || combate.canComboWithMainHandWeapon
                    || combate.canPerformRollingAttack || combate.canPerformBackstepAttack)
                    && player.playerNetworkManager.currentStamina.Value > 0;
                if (!podeAtacar)
                    return;

                // Tenta o ataque guardado neste frame; se ele começou, a fila foi consumida (senão viraria um golpe extra).
                int antes = player.playerAnimatorManager.AtaquesIniciados;
                ProcessQuedInput();
                HandleM1Input();
                HandleHeavyAttackInput();
                if (player.playerAnimatorManager.AtaquesIniciados != antes)
                    LimparFilaDeAtaques();
            }
            else
            {
                que_M1_Input = false;
                que_M1Heavy_Input = false;

                input_Que_Is_Active = false;
                que_Input_Timer = 0;
            }
        }
    }
}
