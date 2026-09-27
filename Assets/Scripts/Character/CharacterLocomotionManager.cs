using UnityEngine;

public class CharacterLocomotionManager : MonoBehaviour
{

    CharacterManager character;

    [Header("Ground Check & Jumping")]

    [SerializeField] protected float gravityForce = -20;
    [SerializeField] LayerMask groundLayer;
    [SerializeField] float groundCheckSphereRadius = 1;
    [SerializeField] protected Vector3 yVelocity;  // Força de pulo e queda
    [SerializeField] protected float groundedYVelocity = -20; // Força que prende o boneco no chão
    [SerializeField] protected float fallStartYVelocity = -5; // Força que o personagem vai cair ao sair do chão
    protected bool fallingVelocityHasBeenSet = false;
    protected float inAirTimer = 0;

    [Header("Flags")]
    public bool isRolling = false;

    // Virtual functions são funções que podem ser sobrescritas por classes filhas, como o PlayerLocomotionManager
    protected virtual void Awake()
    {
        character = GetComponent<CharacterManager>();
    }

    protected virtual void Update()
    {
        HandleGroundCheck();
        if (character.isGrounded)
        {
            if (yVelocity.y < 0)
            {
                //character.isJumping = false;
                inAirTimer = 0;
                fallingVelocityHasBeenSet = false;
                yVelocity.y = groundedYVelocity;
            }
        }
        else
        {
            if (!character.characterNetworkManager.isJumping.Value && !fallingVelocityHasBeenSet)
            {
                fallingVelocityHasBeenSet = true;
                yVelocity.y = fallStartYVelocity;

            }
            inAirTimer += Time.deltaTime;
            character.animator.SetFloat("InAirTimer", inAirTimer);
            yVelocity.y += gravityForce * Time.deltaTime;
        }

        // A velocidade vertical precisa ser aplicada também no primeiro frame do
        // salto, quando o ground check ainda considera o personagem no chão.
        character.characterController.Move(yVelocity * Time.deltaTime);
    }

    protected void HandleGroundCheck()
    {
        character.isGrounded = Physics.CheckSphere(character.transform.position, groundCheckSphereRadius, groundLayer);
    }

    protected void OnDrawGizmosSelected()
    {
        Gizmos.color = Color.yellow;
        Gizmos.DrawWireSphere(transform.position, groundCheckSphereRadius);
    }
}
