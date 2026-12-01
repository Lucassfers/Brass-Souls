using System.Collections;
using Unity.VisualScripting;
using UnityEngine;
using Unity.Netcode;
using UnityEngine.TextCore.Text;
using System.Collections.Generic;

public class CharacterManager : NetworkBehaviour
{
    [Header("Status")]
    public NetworkVariable<bool> isDead = new NetworkVariable<bool>(false, NetworkVariableReadPermission.Everyone, NetworkVariableWritePermission.Owner);
    
    [HideInInspector] public CharacterController characterController;
    [HideInInspector] public Animator animator;
    [HideInInspector] public CharacterNetworkManager characterNetworkManager;
    [HideInInspector] public CharacterEffectsManager characterEffectsManager;
    [HideInInspector] public CharacterAnimatorManager characterAnimatorManager;
    [HideInInspector] public CharacterCombatManager characterCombatManager;
    [HideInInspector] public CharacterStatsManager characterStatsManager;
    [HideInInspector] public CharacterSoundFXManager characterSoundFXManager;
    [HideInInspector] public CharacterLocomotionManager characterLocomotionManager;
    [HideInInspector] public CharacterUIManager characterUIManager;

    [Header("Character Group")]
    public CharacterGroup characterGroup;


    [Header("FLAGS")]
    public bool isPerformingAction = false;

    protected virtual void Awake()
    {
        DontDestroyOnLoad(this);

        characterController = GetComponent<CharacterController>();
        animator = GetComponent<Animator>();

        characterNetworkManager = GetComponent<CharacterNetworkManager>();
        characterEffectsManager = GetComponent<CharacterEffectsManager>();
        characterAnimatorManager = GetComponent<CharacterAnimatorManager>();
        characterCombatManager = GetComponent<CharacterCombatManager>();
        characterStatsManager = GetComponent<CharacterStatsManager>();
        characterSoundFXManager = GetComponent<CharacterSoundFXManager>();
        characterLocomotionManager = GetComponent<CharacterLocomotionManager>();
        characterUIManager = GetComponent<CharacterUIManager>();
    }

    protected virtual void Start()
    {
        IgnoreMyOwnColliders();
    }

    protected virtual void Update()
    {
        animator.SetBool("isGrounded", characterLocomotionManager.isGrounded);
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

    protected virtual void FixedUpdate()
    {
           
    }

    protected virtual void LateUpdate()
    {
        
    }

    protected virtual void OnEnable()
    {
        
    }

    protected virtual void OnDisable()
    {
        
    }

    public override void OnNetworkSpawn()
    {
        base.OnNetworkSpawn();

        animator.SetBool("isMoving", characterNetworkManager.isMoving.Value);
        characterNetworkManager.OnIsDeadChanged(false, isDead.Value);
        characterNetworkManager.OnIsActiveChanged(false, characterNetworkManager.isActive.Value);

        characterNetworkManager.isMoving.OnValueChanged += characterNetworkManager.OnIsMovingChanged;
        characterNetworkManager.isActive.OnValueChanged += characterNetworkManager.OnIsActiveChanged;
        isDead.OnValueChanged += characterNetworkManager.OnIsDeadChanged;
    }

    public override void OnNetworkDespawn()
    {
        base.OnNetworkDespawn();

        characterNetworkManager.isMoving.OnValueChanged -= characterNetworkManager.OnIsMovingChanged;
        characterNetworkManager.isActive.OnValueChanged -= characterNetworkManager.OnIsActiveChanged;
        isDead.OnValueChanged -= characterNetworkManager.OnIsDeadChanged;
    }

    public virtual IEnumerator ProcessDeathEvent(bool manuallySelectDeathAnimation = false)
    {
        if (isDead.Value)
            yield break;

        characterSoundFXManager.PlayDeathSoundFX();

        if (IsOwner)
        {
            // Marcar primeiro: mudar a vida pode chamar CheckHP novamente no mesmo instante.
            isDead.Value = true;
            characterNetworkManager.currentHealth.Value = 0;

            // RESETE QUAISQUER FLAGS AQUI QUE PRECISAM SER RESETADAS
            // NADA AQUI AINDA

            // SE NÃO ESTIVERMOS NO CHÃO, TOQUE UMA ANIMAÇÃO DE MORTE AÉREA

            if (!manuallySelectDeathAnimation && !characterNetworkManager.isBeingCriticallyDamaged.Value)
            {
                characterAnimatorManager.PlayTargetActionAnimation("Dead_01", true);
            }
        }

        // TOQUE ALGUM EFEITO SONORO DE MORTE

        yield return new WaitForSeconds(5);

        // RECOMPENSE OS JOGADORES COM RUNAS

        // DESATIVA O CHARACTER
    }

    public virtual void ReviveCharacter()
    {
        
    }

    protected virtual void IgnoreMyOwnColliders()
    {
        Collider characterControllerCollider = GetComponent<Collider>();
        Collider[] damageableCharacterColliders = GetComponentsInChildren<Collider>();
        List<Collider> ignoreColliders = new List<Collider>();

        // ADICIONA TODO O DAMAGEABLE CHARACTER COLLIDERS PARA A LISTA QUE VAI SER USADA PARA IGNORAR COLISÕES
        foreach (var collider in damageableCharacterColliders)
        {
            ignoreColliders.Add(collider);
        }

        ignoreColliders.Add(characterControllerCollider);

        // PASSA POR TODO COLLIDER NA LISTA, E IGNORA A COLISÃO ENTRE CADA UM
        foreach (var collider in ignoreColliders)
        {
            foreach (var otherCollider in ignoreColliders)
            {
                Physics.IgnoreCollision(collider, otherCollider, true);
            }
        }
    }
}
