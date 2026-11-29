using UnityEngine;

// Fica no osso do pé: quando o pé encosta no chão toca um passo, sincronizado com a animação.
// Só volta a tocar depois que o pé sobe de novo (folga), para não repetir no mesmo apoio.
public class CharacterFootStepSFXMaker : MonoBehaviour
{
    CharacterManager character;

    [SerializeField] float distanceToGround = 0.05f;   // altura do osso acima do chão que conta como "pisou"
    [SerializeField] float liftToRearm = 0.05f;        // quanto o pé precisa subir para o próximo passo valer
    [SerializeField] float minInterval = 0.18f;        // dois passos do mesmo pé nunca saem mais perto que isso

    bool planted;
    float lastStep = -1f;

    private void Awake()
    {
        character = GetComponentInParent<CharacterManager>();
    }

    private void FixedUpdate()
    {
        if (character == null || character.characterNetworkManager == null)
            return;

        // parado não pisa (idle mexe os pés um pouco)
        if (!character.characterNetworkManager.isMoving.Value)
        {
            planted = true;
            return;
        }

        Vector3 origem = transform.position + Vector3.up * 0.3f;
        bool hit = Physics.Raycast(origem, Vector3.down, out RaycastHit chao, 0.3f + distanceToGround + liftToRearm,
            WorldUtilityManager.Instance.GetEnviroLayers(), QueryTriggerInteraction.Ignore);
        float altura = hit ? chao.distance - 0.3f : float.MaxValue;

        if (!planted && altura <= distanceToGround)
        {
            planted = true;
            if (Time.time - lastStep >= minInterval)
            {
                lastStep = Time.time;
                character.characterSoundFXManager.PlayFootStepSoundFX(chao.collider);
            }
        }
        else if (planted && altura > distanceToGround + liftToRearm)
        {
            planted = false;
        }
    }
}
