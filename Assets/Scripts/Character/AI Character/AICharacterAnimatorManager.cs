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
