using UnityEngine;
using UnityEngine.InputSystem;

public class PlayerManager : CharacterManager // HERDA DE CHARACTER MANAGER
{
    [HideInInspector] public PlayerAnimatorManager playerAnimatorManager;
    [HideInInspector] public PlayerLocomotionManager playerLocomotionManager;
    [HideInInspector] public PlayerNetworkManager playerNetworkManager;
    
    protected override void Awake()
    {
        base.Awake();

        // FAZER MAIS COISAS APENAS PARA O PLAYER AQUI

        playerLocomotionManager = GetComponent<PlayerLocomotionManager>();
        playerAnimatorManager = GetComponent<PlayerAnimatorManager>();
        playerNetworkManager = GetComponent<PlayerNetworkManager>();
    }

    protected override void Update()
    {
        base.Update();

        if (!IsOwner) return;

        // PEGA TODO O MOVIMENTO DO PLAYER AQUI
        playerLocomotionManager.HandleAllMovement();
    }

    protected override void LateUpdate()
    {
        if (!IsOwner) return;

        base.LateUpdate();

        PlayerCamera.instance.HandleAllCameraActions();
    }

    public override void OnNetworkSpawn()
    {
        base.OnNetworkSpawn();

        // SE ESSE É O PLAYER OBJECT CONTROLADO POR ESSE CLIENT
        if (IsOwner)
        {
            PlayerCamera.instance.player = this;
            PlayerInputManager.instance.player = this;
        }
    }
}
