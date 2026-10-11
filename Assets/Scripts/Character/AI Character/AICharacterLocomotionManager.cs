using UnityEngine;

public class AICharacterLocomotionManager : CharacterLocomotionManager
{
    // NOVO - GIRO/COLISAO (2026-10-07): velocidade angular, em graus por segundo.
    [Header("Pursuit Rotation")]
    [SerializeField, Min(0)] private float pursuitRotationSpeed = 360f;

    // ANTES - GIRO/COLISAO (2026-10-07): copiava o giro do NavMeshAgent (120 graus/s no prefab).
    /*
    public void RotateTowardsAgent(AICharacterManager aiCharacter)
    {
        if (aiCharacter.aiCharacterNetworkManager.isMoving.Value)
        {
            aiCharacter.transform.rotation = aiCharacter.navMeshAgent.transform.rotation;
        }
    }
    */

    public void RotateTowardsAgent(AICharacterManager aiCharacter)
    {
        if (!aiCharacter.IsOwner || aiCharacter.isPerformingAction || !aiCharacter.aiCharacterLocomotionManager.canRotate ||
            !aiCharacter.aiCharacterNetworkManager.isMoving.Value ||
            !aiCharacter.navMeshAgent.enabled || !aiCharacter.navMeshAgent.isOnNavMesh)
            return;

        // Segue a direcao do caminho, preservando o desvio de obstaculos do NavMesh.
        Vector3 direction = aiCharacter.navMeshAgent.desiredVelocity;
        direction.y = 0;
        if (direction.sqrMagnitude < 0.0001f)
            return;

        aiCharacter.transform.rotation = Quaternion.RotateTowards(
            aiCharacter.transform.rotation, Quaternion.LookRotation(direction),
            pursuitRotationSpeed * Time.deltaTime);
    }
}
