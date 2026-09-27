using System;
using UnityEngine;
using UnityEngine.InputSystem;

public class PlayerCamera : MonoBehaviour
{
    public static PlayerCamera instance;
    public PlayerManager player;
    public Camera cameraObject;
    [SerializeField] Transform cameraPivotTransform;

    // MUDAR AQUI MUDA O JEITINHO DA CAMERA 
    [Header("Configurações da camera")]
    private float cameraSmoothSpeed = 1;    // QUANTO MAIOR ESSE NUMERO, MAIOR O TEMPO PARA A CAMERA CHEGAR A POSIÇÃO DURANTE O MOVIMENTO
    [SerializeField] float leftAndRightRotationSpeed = 220;
    [SerializeField] float upAndDownRotationSpeed = 220;
    [SerializeField] float mouseSensitivityMultiplier = 0.0005f;
    [SerializeField] float minimumPivot = -30; // O PONTO MAIS BAIXO PARA OLHAR PRA BAIXO
    [SerializeField] float maximumPivot = 60; // O PONTO ALTO BAIXO PARA OLHAR PRA CIMA
    [SerializeField] float cameraCollisionRadius = 0.2f; // O RAIO DO SPHERECAST PARA DETECTAR COLISÕES
    [SerializeField] LayerMask collideWithLayers; // AS LAYERS QUE O SPHERECAST VAI DETECTAR PARA COLISÕES


    [Header("Valores da camera")]
    private Vector3 cameraVelocity;
    private Vector3 cameraObjectPosition; // USADO PARA CAMERA COLLISION (MOVE O OBJETO TA CAMERA PARA ESSA POSIÇÃO)
    [SerializeField] float leftAndRightLookAngle;
    [SerializeField] float upAndDownLookAngle;
    private float cameraZPosition;
    private float targetCameraZPosition;

    [Header("Lock On Target")]
    [SerializeField] private float lockOnRadius = 26f;
    [SerializeField] private float minimumViewableAngle = -60f;
    [SerializeField] private float maximumViewableAngle = 60f;
    [SerializeField] private float maximumLockOnDistance = 26f;

    private void Awake()
    {
        if (instance == null)
        {
            instance = this;
        }
        else
        {
            Destroy(gameObject);
        }
    }

    private void Start()
    {
        DontDestroyOnLoad(gameObject);
        cameraZPosition = cameraObject.transform.localPosition.z;
    }

    public void HandleAllCameraActions()
    {
        if (player != null)
        {
            HandleFollowTarget();
            HandleRotations();
            HandleCollisions();
        }
    }

    private void HandleFollowTarget()
    {
        Vector3 targetCameraPosition = Vector3.SmoothDamp(transform.position, player.transform.position, ref cameraVelocity, cameraSmoothSpeed * Time.deltaTime);
        transform.position = targetCameraPosition;
    }

    private void HandleRotations()
    {
        // SE TRAVAR A CAMERA EM ALGO, FORÇAR A ROTAÇÃO PARA O ALVO
        // SE NÃO GIRAR NORMALMENTE

        // Mouse ja vem como delta por frame e recebe um multiplicador dedicado para ajuste fino.
        float inputMultiplier = PlayerInputManager.instance.IsCurrentDeviceMouse ? mouseSensitivityMultiplier : Time.deltaTime;

        // NORMAL ROTATIONS
        // GIRA PRA ESQUERDA E DIREITA BASEADO NO MOVIMENTO DO MOUSE
        leftAndRightLookAngle += (PlayerInputManager.instance.cameraHorizontalInput * leftAndRightRotationSpeed) * inputMultiplier;
        // GIRA PRA CIMA E BAIXO BASEADO NO MOVIMENTO DO MOUSE
        upAndDownLookAngle -= (PlayerInputManager.instance.cameraVerticalInput * upAndDownRotationSpeed) * inputMultiplier;
        // CLAMP SERVE PRA "LIMITAR" OS LUMEROS
        upAndDownLookAngle = Mathf.Clamp(upAndDownLookAngle, minimumPivot, maximumPivot);
        
        Vector3 cameraRotation = Vector3.zero;
        Quaternion targetRotation;

        // GIRA ESSE GAMEOBJECT PRA DIREITA E ESQUERDA
        cameraRotation.y = leftAndRightLookAngle;
        targetRotation = Quaternion.Euler(cameraRotation);
        transform.rotation = targetRotation;

        // GIRA ESSE GAMEOBJECT PRA CIMA E BAIXO
        cameraRotation = Vector3.zero;
        cameraRotation.x = upAndDownLookAngle;
        targetRotation = Quaternion.Euler(cameraRotation);
        cameraPivotTransform.localRotation = targetRotation;
    }

    private void HandleCollisions()
    {
        targetCameraZPosition = cameraZPosition;

        RaycastHit hit;
        // DIREÇÃO DA CAMERA PARA O PIVOT
        Vector3 direction = cameraObject.transform.position - cameraPivotTransform.position;
        direction.Normalize();

        // VERIFICA SE TEM UM OBJETO NA FRENTE DA CAMERA, SE TIVER, A CAMERA SE APROXIMA DO PIVOT PRA EVITAR QUE O OBJETO FIQUE ENTRE A CAMERA E O PIVOT
        if (Physics.SphereCast(cameraPivotTransform.position, cameraCollisionRadius, direction, out hit, Mathf.Abs(targetCameraZPosition), collideWithLayers))
        {
            // SE TIVER UM OBJETO NA FRENTE DA CAMERA, CALCULA A DISTANCIA ENTRE O PIVOT E O PONTO DE COLISÃO, E AJUSTA A POSIÇÃO Z DA CAMERA PARA FICAR UM POUCO ANTES DO PONTO DE COLISÃO, EVITANDO QUE O OBJETO FIQUE ENTRE A CAMERA E O PIVOT
            float distanceFromHitObject = Vector3.Distance(cameraPivotTransform.position, hit.point);
            targetCameraZPosition = -(distanceFromHitObject - cameraCollisionRadius);
        }
        
        // SE A DISTANCIA ENTRE O PIVOT E O PONTO DE COLISÃO FOR MENOR QUE O RAIO DO SPHERECAST, AJUSTA A POSIÇÃO Z DA CAMERA PARA FICAR NO RAIO DO SPHERECAST, EVITANDO QUE A CAMERA FIQUE DENTRO DO OBJETO DE COLISÃO
        if (Mathf.Abs(targetCameraZPosition) < cameraCollisionRadius)
        {
            targetCameraZPosition = -cameraCollisionRadius;
        }

        // ENTÃO APLICA A POSIÇÃO FIANL USANDO LERP POR UM TEMPO DE 0.2 SEGUNDOS
        // LERP SERVE PARA FAZER A CAMERA SE MOVER SUAVEMENTE PARA A POSIÇÃO DE COLISÃO, AO INVÉS DE SE MOVER INSTANTANEAMENTE
        cameraObjectPosition.z = Mathf.Lerp(cameraObject.transform.localPosition.z, targetCameraZPosition, 0.2f);
        cameraObject.transform.localPosition = cameraObjectPosition;
    }

    public void HandleLocatingLockOnTargets()
    {
        float shortestDistance = Mathf.Infinity;
        float shortestDistanceOfRightTarget = Mathf.Infinity;
        float shortestDistanteOfLeftTarget = -Mathf.Infinity;

        Collider[] colliders = Physics.OverlapSphere(player.transform.position, lockOnRadius, WorldUtilityManager.Instance.GetCharacterLayers());

        for (int i = 0; i < colliders.Length; i++)
        {
            CharacterManager lockOnTarget = colliders[i].GetComponent<CharacterManager>();

            if (lockOnTarget != null)
            {
                Vector3 lockOnTargetsDirection = lockOnTarget.transform.position - player.transform.position;
                float distanceFromTarget = Vector3.Distance(player.transform.position, lockOnTarget.transform.position);
                float viewableAngle = Vector3.Angle(lockOnTargetsDirection, cameraObject.transform.forward);

                if (lockOnTarget.isDead.Value)
                    continue;

                if (lockOnTarget.transform.root == player.transform.root)
                    continue;

                if (distanceFromTarget > maximumLockOnDistance)
                    continue;

                if (viewableAngle > minimumViewableAngle && viewableAngle < maximumViewableAngle)
                {
                    if (distanceFromTarget < shortestDistance)
                    {
                        RaycastHit hit;

                        if (Physics.Linecast(player.playerCombatManager.lockOnTransform.position, 
                            lockOnTarget.characterCombatManager.lockOnTransform.position, 
                            out hit, WorldUtilityManager.Instance.GetEnviroLayers()))
                        {
                            continue;
                        }
                        else
                        {
                            Debug.Log("Lock On Target Found" + lockOnTarget.name);
                        }
                    }
                }
            }
        }
    }
}
