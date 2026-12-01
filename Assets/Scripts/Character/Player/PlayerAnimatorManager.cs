using UnityEngine;
using UnityEngine.TextCore.Text;

public class PlayerAnimatorManager : CharacterAnimatorManager
{

    PlayerManager player;

    [Header("Avanço do Ataque")]
    // COLADO EM OUTRO PERSONAGEM, O AVANÇO DO ATAQUE (ROOT MOTION) FAZIA O JOGADOR DESLIZAR PELO LADO DELE
    // E O GOLPE SAÍA NO VAZIO, COM A LÂMINA PASSANDO PELO CORPO. A ESSA DISTÂNCIA O JOGADOR ATACA SEM AVANÇAR
    [SerializeField] float attackStepStopGap = 0.5f; // ESPAÇO ENTRE AS CÁPSULAS

    private bool isPerformingAttackAction = false;
    // A última ação tocada é um ataque e ainda não terminou.
    public bool EstaAtacando => isPerformingAttackAction && player.isPerformingAction;
    private static readonly Collider[] nearbyCharacterColliders = new Collider[64];

    protected override void Awake()
    {
        base.Awake();

        player = GetComponent<PlayerManager>();
    }
    // ANTES - GIRO/COLISAO (2026-10-07): aplicava tambem o sobe/desce do clip e movia copias remotas.
    /*
    private void OnAnimatorMove(){
        if (player.applyRootMotion)
        {
            Vector3 velocity = player.animator.deltaPosition;
            player.characterController.Move(velocity);
            player.transform.rotation *= player.animator.deltaRotation;
        }
    }
    */

    private void OnAnimatorMove()
    {
        if (!player.IsOwner || !applyRootMotion)
            return;

        Vector3 displacement = player.animator.deltaPosition;
        // Rolamento/ataque no chao nao deve levantar a capsula com o balanço da animacao.
        // Saltos continuam usando a velocidade vertical do PlayerLocomotionManager.
        if (player.playerLocomotionManager.isGrounded && !player.playerNetworkManager.isJumping.Value)
            displacement.y = 0;

        if (isPerformingAttackAction && player.isPerformingAction && IsCharacterTooCloseForAttackStep())
        {
            displacement.x = 0;
            displacement.z = 0;
        }

        player.characterController.Move(displacement);
        player.transform.rotation *= player.animator.deltaRotation;
    }

    private bool IsCharacterTooCloseForAttackStep()
    {
        CharacterController controller = player.characterController;
        float radius = controller.radius * Mathf.Max(Mathf.Abs(transform.lossyScale.x), Mathf.Abs(transform.lossyScale.z));
        int count = Physics.OverlapSphereNonAlloc(transform.TransformPoint(controller.center), radius + attackStepStopGap,
            nearbyCharacterColliders, WorldUtilityManager.Instance.GetCharacterLayers(), QueryTriggerInteraction.Ignore);

        for (int i = 0; i < count; i++)
        {
            // SÓ AS CÁPSULAS DOS PERSONAGENS, A LAYER TAMBÉM TEM OS COLISORES DOS OSSOS
            CharacterController otherController = nearbyCharacterColliders[i] as CharacterController;
            if (otherController == null || otherController == controller)
                continue;

            CharacterManager otherCharacter = otherController.GetComponent<CharacterManager>();
            if (otherCharacter == null || otherCharacter.isDead.Value)
                continue;

            Vector3 toCharacter = otherController.transform.position - transform.position;
            toCharacter.y = 0;
            float otherRadius = otherController.radius * Mathf.Max(Mathf.Abs(otherController.transform.lossyScale.x), Mathf.Abs(otherController.transform.lossyScale.z));
            float gap = toCharacter.magnitude - radius - otherRadius;

            if (gap <= attackStepStopGap)
                return true;
        }

        return false;
    }

    public override void PlayTargetActionAnimation(string targetAnimation, bool isPerformingAction, bool applyRootMotion = true, bool canRotate = false, bool canMove = false)
    {
        isPerformingAttackAction = false;
        base.PlayTargetActionAnimation(targetAnimation, isPerformingAction, applyRootMotion, canRotate, canMove);
    }

    public int AtaquesIniciados { get; private set; }

    public override void PlayTargetActionAnimationInstantly(string targetAnimation, bool isPerformingAction,
        bool applyRootMotion = true, bool canRotate = false, bool canMove = false)
    {
        isPerformingAttackAction = false;
        base.PlayTargetActionAnimationInstantly(targetAnimation, isPerformingAction, applyRootMotion, canRotate, canMove);
    }

    public override void PlayTargetAttackActionAnimation(WeaponItem weapon, AttackType attackType, string targetAnimation, bool isPerformingAction, bool applyRootMotion = true, bool canRotate = false, bool canMove = false)
    {
        AtaquesIniciados++;
        isPerformingAttackAction = true;
        base.PlayTargetAttackActionAnimation(weapon, attackType, targetAnimation, isPerformingAction, applyRootMotion, canRotate, canMove);
    }

    
    public override void EnableCanDoCombo()
    {
        if (player.playerNetworkManager.isUsingRightHand.Value)
        {
            player.playerCombatManager.canComboWithMainHandWeapon = true;
        }
        else
        {
            
        }
    }

    public override void DisableCanDoCombo()
    {
        player.playerCombatManager.canComboWithMainHandWeapon = false;
        
    }
}
