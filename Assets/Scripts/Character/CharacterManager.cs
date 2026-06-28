using Unity.VisualScripting;
using UnityEngine;
using Unity.Netcode;
using UnityEngine.TextCore.Text;

public class CharacterManager : NetworkBehaviour
{
    [Header("Status")]
    public NetworkVariable<bool> isDead = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    
    [HideInInspector] public CharacterController characterController;
    [HideInInspector] public Animator animator;
    [HideInInspector] public CharacterNetworkManager characterNetworkManager;
    [HideInInspector] public CharacterEffectsManager characterEffectsManager;



    [Header("FLAGS")]
    public bool isPerformingAction = false;
    public bool applyRootMotion = false;
    public bool canRotate = true;
    public bool canMove = true;
    public bool isJumping = false;
    public bool isGrounded = true;

    protected virtual void Awake()
    {
        DontDestroyOnLoad(this);

        characterController = GetComponent<CharacterController>();
        animator = GetComponent<Animator>();
        characterNetworkManager = GetComponent<CharacterNetworkManager>();
        characterEffectsManager = GetComponent<CharacterEffectsManager>();
    }

    protected virtual void Update()
    {
        animator.SetBool("isGrounded", isGrounded);
        // SE O CHARACTER ESTA SENDO CONTROLADO POR NÓS, ENTÃO ATUALIZAMOS A POSIÇÃO DELE PARA OS OUTROS, 
        if (IsOwner)
        {
            characterNetworkManager.networkPostion.Value = transform.position;
            characterNetworkManager.networkRotation.Value = transform.rotation;
        }
        else
        // SE NÃO, ENTÃO ATUALIZAMOS A POSIÇÃO DELE PARA NÓS MESMOS, USANDO O VALOR QUE ESTÁ SENDO ENVIADO PELO DONO DO PERSONAGEM
        {
            // POSITION
            transform.position = Vector3.SmoothDamp
                (transform.position, 
                characterNetworkManager.networkPostion.Value, 
                ref characterNetworkManager.networkPositionVelocity, 
                characterNetworkManager.networkPositionSmoothTime);
            // ROTATION
            transform.rotation = Quaternion.Slerp
                (transform.rotation, 
                characterNetworkManager.networkRotation.Value, 
                characterNetworkManager.networkRotationSmoothTime);

        }
    }

    protected virtual void LateUpdate()
    {
        
    }
}
