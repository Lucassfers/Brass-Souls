using UnityEngine;
using Unity.Netcode;

public class CharacterAnimatorManager : MonoBehaviour
{
    CharacterManager character;

    int vertical;
    int horizontal;

    protected virtual void Awake()
    {
        character = GetComponent<CharacterManager>();

        vertical = Animator.StringToHash("Vertical");
        horizontal = Animator.StringToHash("Horizontal");
    } 
    public void UpdateAnimatorMovementParameters(float horizontalMovement, float verticalMovement, bool isSprinting = false)
    {
        // atualize os parâmetros do animator com base nos valores de horizontal e vertical
        // você pode usar esses valores para controlar as animações de movimento do personagem
        float horizontalAmount = horizontalMovement;
        float verticalAmount = verticalMovement;

        if (isSprinting)
        {
            verticalAmount = 2;
        }
            character.animator.SetFloat(horizontal, horizontalAmount, 0.1f, Time.deltaTime);
            character.animator.SetFloat(vertical, verticalAmount, 0.1f, Time.deltaTime);
       
    }

    public virtual void PlayTargetActionAnimation(
        string targetAnimation, 
        bool isPerformingAction, 
        bool applyRootMotion = true, 
        bool canRotate = false, 
        bool canMove = false)

        
    {
        character.applyRootMotion = applyRootMotion;
        character.animator.CrossFade(targetAnimation, 0.2f);
        // PODE SER USADO PARA PARAR O MOVIMENTO DO PERSONAGEM QUANDO ELE ESTIVER REALIZANDO UMA AÇÃO
        // EX: SE VOCE RECEBER DANO, E COMEÇAR A FAZER UMA ANIMAÇÃO DE DANO
        // ESSA FLAG VAI FICAR TRUE SE VOCÊ ESTIVER STUNADO 
        // NOS PODEMOS CHECAR ISSO ANTES DE PERMITIR QUE O PERSONAGEM SE MOVA
        character.isPerformingAction = isPerformingAction;
        character.canRotate = canRotate;
        character.canMove = canMove;

        character.characterNetworkManager.NotifyTheServerOFActionAnimationServerRpc(NetworkManager.Singleton.LocalClientId, targetAnimation, applyRootMotion);

        
    }

      public virtual void PlayTargetAttackActionAnimation(AttackType attackType,
        string targetAnimation, 
        bool isPerformingAction, 
        bool applyRootMotion = true, 
        bool canRotate = false, 
        bool canMove = false)
    {
        character.characterCombatManager.currentAttackType = attackType;
        character.applyRootMotion = applyRootMotion;
        character.animator.CrossFade(targetAnimation, 0.2f);
        character.isPerformingAction = isPerformingAction;
        character.canRotate = canRotate;
        character.canMove = canMove;

        character.characterNetworkManager.NotifyTheServerOFAttackActionAnimationServerRpc(NetworkManager.Singleton.LocalClientId, targetAnimation, applyRootMotion);

        
    }
}
