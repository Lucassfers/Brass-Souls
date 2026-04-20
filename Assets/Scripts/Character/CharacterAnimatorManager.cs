using UnityEngine;

public class CharacterAnimatorManager : MonoBehaviour
{
    CharacterManager character;

    float vertical;
    float horizontal;

    protected virtual void Awake()
    {
        character = GetComponent<CharacterManager>();
    } 
    public void UpdateAnimatorMovementParameters(float horizontalValue, float verticalValue)
    {
        // atualize os parâmetros do animator com base nos valores de horizontal e vertical
        // você pode usar esses valores para controlar as animações de movimento do personagem
        
        character.animator.SetFloat("Horizontal", horizontalValue, 0.1f, Time.deltaTime);
        character.animator.SetFloat("Vertical", verticalValue, 0.1f, Time.deltaTime);
    }
}
