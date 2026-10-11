using UnityEngine;
using UnityEngine.TextCore.Text;

public class PlayerAnimatorManager : CharacterAnimatorManager
{

    PlayerManager player;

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

        player.characterController.Move(displacement);
        player.transform.rotation *= player.animator.deltaRotation;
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
