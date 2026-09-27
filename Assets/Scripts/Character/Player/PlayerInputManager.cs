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

    [Header("PLAYER ACTION INPUT")]
    [SerializeField] bool dodgeInput = false;
    [SerializeField] bool sprintInput = false;
    [SerializeField] bool jumpInput = false;
    [SerializeField] bool M1_Input  = false;

    [Header("LOCK ON INPUT")]
    [SerializeField] bool lockOn_Input = false;
    [SerializeField] bool lockOn_Left_Input = false;
    [SerializeField] bool lockOn_Right_Input = false;
    private Coroutine lockOnCoroutine;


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
        if (newScene.buildIndex == WorldSaveGameManager.instance.GetWorldSceneIndex())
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
            playerControls.PlayerActions.Dodge.performed += i => dodgeInput = true;
            playerControls.PlayerActions.Jump.performed += i => jumpInput = true;
            playerControls.PlayerActions.M1.performed += i => M1_Input = true;

            // LOCK ON INPUT
            playerControls.PlayerActions.LockOn.performed += i => lockOn_Input = true;
            playerControls.PlayerActions.SeekLeftLockOnTarget.performed += i => lockOn_Left_Input = true;
            playerControls.PlayerActions.SeekRightLockOnTarget.performed += i => lockOn_Right_Input = true;

            // SEGURAR O BOTÃO DE SPRINT VAI DEIXAR O SPRINT INPUT COMO TRUE, E SOLTAR O BOTÃO VAI DEIXAR O SPRINT INPUT COMO FALSE
            playerControls.PlayerActions.Sprint.performed += i => sprintInput = true;
            playerControls.PlayerActions.Sprint.canceled += i => sprintInput = false;
        }

        playerControls.Enable();
    }

    private void OnDestroy()
    {
        // A CENA ANTIGA É DESTRUIDA, IMPORTANTE PARA NÃO HAVER EXCESSO DE MEMORIA
        SceneManager.activeSceneChanged -= OnSceneChange;
    }

    // SE MINIMIZAR O JOGO PARA DE LER OS INPUTS
    private void OnApplicationFocus(bool focus)
    {
        if (enabled)
        {
            if (focus)
            {
                playerControls.Enable();
            }
            else
            {
                playerControls.Disable();
            }
        }
    }
    private void Update()
    {
        
        HandleAllInputs();
    }

    private void HandleAllInputs()
    {
        HandleLockOnInput();
        HandleLockOnSwitchTargetInput();
        HandleMovementInput();
        HandleCameraMovementInput();
        HandleDodgeInput();
        HandleSprinting();
        HandleJumpInput();
        HandleM1Input();
    }

    private void HandleLockOnInput()
    {
        if (player.playerNetworkManager.isLockedOn.Value)
        {
            if (player.playerCombatManager.currentTarget == null) 
                return;
            
            if (player.playerCombatManager.currentTarget.isDead.Value)
            {
                player.playerNetworkManager.isLockedOn.Value = false;
            }

            if (lockOnCoroutine != null)
                StopCoroutine(lockOnCoroutine);

            lockOnCoroutine = StartCoroutine(PlayerCamera.instance.WaitThenFindNewTarget());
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

        if (player == null) return;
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
        if (dodgeInput)
        {
            dodgeInput = false;
            

            player.playerLocomotionManager.AttemptToPerformDodge();
        }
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
}
