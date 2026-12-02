using System;
using UnityEngine;
using UnityEngine.InputSystem;
using System.Collections.Generic;
using System.Collections;


public class PlayerCamera : MonoBehaviour
{
    public static PlayerCamera instance;
    public PlayerManager player;
    public Camera cameraObject;
    [SerializeField] Transform cameraPivotTransform;

    // MUDAR AQUI MUDA O JEITINHO DA CAMERA 
    [Header("Configurações da camera")]
    [SerializeField] float cameraSmoothSpeed = 1;    // QUANTO MAIOR ESSE NUMERO, MAIOR O TEMPO PARA A CAMERA CHEGAR A POSIÇÃO DURANTE O MOVIMENTO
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

    // NOVO - TREMOR DE IMPACTO (2026-11-16): antes nao existia tremor de camera.
    private float shakeIntensity;
    private float shakeDuration;
    private float shakeTimeLeft;

    [Header("Lock On Target")]
    [SerializeField] private float lockOnRadius = 13f;
    [SerializeField] private float minimumViewableAngle = -60f;
    [SerializeField] private float maximumViewableAngle = 60f;
    [SerializeField] float lockOnTargetFollowSpeed = 0.2f;
    [SerializeField] float setCameraHeightSpeed = 0.05f;
    [SerializeField] float unlockedCameraHeight = 1.7f;
    [SerializeField] float lockedCameraHeight = 2f;
    private Coroutine cameraLockOnHeightCoroutine;
    private List<CharacterManager> availableTargets = new List<CharacterManager>();
    public CharacterManager nearestLockOnTarget;
    public CharacterManager leftLockOnTarget;
    public CharacterManager rightLockOnTarget;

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
        if (GetComponent<LockOnMarker>() == null) gameObject.AddComponent<LockOnMarker>();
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
        //Vector3 targetCameraPosition = Vector3.SmoothDamp(transform.position, player.transform.position, ref cameraVelocity, cameraSmoothSpeed * Time.deltaTime);
        Vector3 targetCameraPosition = Vector3.SmoothDamp(transform.position, player.transform.position, ref cameraVelocity, cameraSmoothSpeed);
        transform.position = targetCameraPosition;
    }

    private void HandleRotations()
    {
        // SE TRAVAR A CAMERA EM ALGO, FORÇAR A ROTAÇÃO PARA O ALVO
        // ANTES: if (player.playerNetworkManager.isLockedOn.Value)
        // O alvo pode ter sido destruído (inimigos são despawnados ao renascer/descansar) com o lock-on ainda ligado:
        // o acesso ao alvo lançava exceção todo frame e o mouse deixava de girar a câmera.
        if (player.playerNetworkManager.isLockedOn.Value && player.playerCombatManager.currentTarget != null)
        {
            // ISSO ROTACIONA O GAME OBJECT
            Vector3 rotationDirection = player.playerCombatManager.currentTarget.characterCombatManager.lockOnTransform.position - transform.position;
            rotationDirection.Normalize();
            rotationDirection.y = 0;

            Quaternion targetRotation = Quaternion.LookRotation(rotationDirection);
            transform.rotation = Quaternion.Slerp(transform.rotation, targetRotation, lockOnTargetFollowSpeed);

            // ISSO ROTACIONA O PIVOT DA CAMERA
            rotationDirection = player.playerCombatManager.currentTarget.characterCombatManager.lockOnTransform.position - cameraPivotTransform.position;
            rotationDirection.Normalize();

            targetRotation = Quaternion.LookRotation(rotationDirection);
            cameraPivotTransform.transform.rotation = Quaternion.Slerp(cameraPivotTransform.rotation, targetRotation, lockOnTargetFollowSpeed);

            // SALVA A ROTAÇÃO ATUAL PARA OS ANGULOS DE OLHAR, PARA QUE QUANDO DESATIVAR O LOCK ON, NÃO FAÇA UM SNAP MUITO LONGE
            leftAndRightLookAngle = transform.eulerAngles.y;
            upAndDownLookAngle = transform.eulerAngles.x;
        }
        else
        { 
        // Mouse ja vem como delta por frame e recebe um multiplicador dedicado para ajuste fino.
        float inputMultiplier = PlayerInputManager.instance.IsCurrentDeviceMouse ? mouseSensitivityMultiplier : Time.deltaTime;
        inputMultiplier *= ConfiguracoesDoJogo.Sensibilidade; // escolhida nas Configurações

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
    }

    // NOVO - TREMOR DE IMPACTO (2026-11-16): a intensidade cai com a distancia ate a origem do impacto (zera em 20 m).
    public void Shake(Vector3 source, float intensity, float duration)
    {
        // ANTES - GAME FEEL (2026-11-16): todo tremor substituia o que estava em andamento, mesmo sendo mais fraco.
        // shakeIntensity = intensity * Mathf.Clamp01(1f - Vector3.Distance(transform.position, source) / 20f);
        // shakeDuration = shakeTimeLeft = duration;
        // NOVO - GAME FEEL (2026-11-16): com golpes e passos tambem tremendo, um tremor fraco nao apaga um mais forte em andamento.
        float newIntensity = intensity * Mathf.Clamp01(1f - Vector3.Distance(transform.position, source) / 20f);

        if (shakeTimeLeft > 0 && newIntensity < shakeIntensity * (shakeTimeLeft / shakeDuration))
            return;

        shakeIntensity = newIntensity;
        shakeDuration = shakeTimeLeft = duration;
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
        // ANTES - TREMOR DE IMPACTO (2026-11-16):
        // cameraObject.transform.localPosition = cameraObjectPosition;
        // NOVO - TREMOR DE IMPACTO (2026-11-16): soma um deslocamento X/Y que diminui ate zerar (Z segue a colisao).
        Vector3 shakeOffset = Vector3.zero;
        if (shakeTimeLeft > 0)
        {
            shakeTimeLeft -= Time.deltaTime;
            shakeOffset = (Vector3)UnityEngine.Random.insideUnitCircle * shakeIntensity * Mathf.Max(0, shakeTimeLeft / shakeDuration);
        }
        cameraObject.transform.localPosition = cameraObjectPosition + shakeOffset;
    }

    public void HandleLocatingLockOnTargets()
    {
        // Cada busca precisa usar apenas os candidatos que ainda estao validos.
        ClearLockOnTargets();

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
                            availableTargets.Add(lockOnTarget);
                        }
                    }
                }
            }
        }
        
        for (int k = 0; k < availableTargets.Count; k++)
        {
            if (availableTargets[k] != null)
            {
                float distanceFromTarget = Vector3.Distance(player.transform.position, availableTargets[k].transform.position);
                Vector3 lockOnTargetsDirection = availableTargets[k].transform.position - player.transform.position;

                if (distanceFromTarget < shortestDistance)
                {
                    shortestDistance = distanceFromTarget;
                    nearestLockOnTarget = availableTargets[k];
                }

                if (player.playerNetworkManager.isLockedOn.Value)
                {
                    // METODO ANTIGO: media os lados pela rotacao do personagem.
                    // Vector3 relativeEnemyPosition = player.transform.InverseTransformPoint(availableTargets[k].transform.position);
                    if (player.playerCombatManager.currentTarget == null)
                        continue;

                    Vector3 targetScreenPosition = cameraObject.WorldToViewportPoint(availableTargets[k].characterCombatManager.lockOnTransform.position);
                    Vector3 currentTargetScreenPosition = cameraObject.WorldToViewportPoint(player.playerCombatManager.currentTarget.characterCombatManager.lockOnTransform.position);
                    if (targetScreenPosition.z <= 0f)
                        continue;

                    Vector3 relativeEnemyPosition = targetScreenPosition - currentTargetScreenPosition;
                    var distanceFromLeftTarget = relativeEnemyPosition.x;
                    var distanceFromRightTarget = relativeEnemyPosition.x;

                    // METODO ANTIGO: descartava todos os alvos diferentes do atual.
                    // if (availableTargets[k] != player.playerCombatManager.currentTarget)
                    //     continue;
                    if (availableTargets[k] == player.playerCombatManager.currentTarget)
                        continue;

                    // LADO ESQUERDO
                    // METODO ANTIGO: if (relativeEnemyPosition.x <= 0.00 && distanceFromLeftTarget > shortestDistanteOfLeftTarget)
                    if (relativeEnemyPosition.x < 0.00 && distanceFromLeftTarget > shortestDistanteOfLeftTarget)
                    {
                        shortestDistanteOfLeftTarget = distanceFromLeftTarget;
                        leftLockOnTarget = availableTargets[k];
                    }
                    // LADO DIREITO
                    // METODO ANTIGO: else if (relativeEnemyPosition.x >= 0.00 && distanceFromRightTarget < shortestDistanceOfRightTarget)
                    else if (relativeEnemyPosition.x > 0.00 && distanceFromRightTarget < shortestDistanceOfRightTarget)
                    {
                        shortestDistanceOfRightTarget = distanceFromRightTarget;
                        rightLockOnTarget = availableTargets[k];
                    }
                }
            }
            else
            {
                ClearLockOnTargets();
                player.playerNetworkManager.isLockedOn.Value = false;
            }  
        }
    }

    public void SetLockCameraHeight()
    {
        if (cameraLockOnHeightCoroutine != null)
        {
            StopCoroutine(cameraLockOnHeightCoroutine);
        }

        cameraLockOnHeightCoroutine = StartCoroutine(SetCameraHeight());
    }

    public void ClearLockOnTargets()
    {
        nearestLockOnTarget = null;
        leftLockOnTarget = null;
        rightLockOnTarget = null;
        availableTargets.Clear();
    }

    public IEnumerator WaitThenFindNewTarget()
    {
        while (player.isPerformingAction)
        {
            yield return null;
        }

        ClearLockOnTargets();
        HandleLocatingLockOnTargets();

        if (nearestLockOnTarget != null)
        {
            player.playerCombatManager.SetTarget(nearestLockOnTarget);
            player.playerNetworkManager.isLockedOn.Value = true;
        }

        yield return null;
    }

    public IEnumerator SetCameraHeight()
    {
        float duration = 1;
        float timer = 0;

        Vector3 velocity = Vector3.zero;
        Vector3 newLockedCameraHeight = new Vector3 (cameraPivotTransform.transform.localPosition.x, lockedCameraHeight);
        Vector3 newUnlockedCameraHeight = new Vector3(cameraPivotTransform.transform.localPosition.x, unlockedCameraHeight);

        while (timer < duration)
        {
            timer += Time.deltaTime;

            if (player != null)
            {
                if (player.playerCombatManager.currentTarget != null)
                {
                    cameraPivotTransform.transform.localPosition = Vector3.SmoothDamp(cameraPivotTransform.transform.localPosition, newLockedCameraHeight, ref velocity, setCameraHeightSpeed);
                    // METODO ANTIGO: disputava a rotacao do pivo com HandleRotations durante o lock-on.
                    // cameraPivotTransform.transform.localRotation = Quaternion.Slerp(cameraPivotTransform.transform.localRotation, Quaternion.Euler(0, 0, 0), lockOnTargetFollowSpeed);
                }
                else
                {
                    cameraPivotTransform.transform.localPosition = Vector3.SmoothDamp(cameraPivotTransform.transform.localPosition, newUnlockedCameraHeight, ref velocity, setCameraHeightSpeed);
                        
                }
            }

            yield return null;
        }

        if (player != null)
        {
            if (player.playerCombatManager.currentTarget != null)
            {
                cameraPivotTransform.transform.localPosition = newLockedCameraHeight;
                // METODO ANTIGO: zerava a rotacao apos 1 segundo e causava o salto da camera.
                // cameraPivotTransform.transform.localRotation = Quaternion.Euler(0, 0, 0);
            }
            else
            {
                cameraPivotTransform.transform.localPosition = newUnlockedCameraHeight;
            }
        }

        yield return null;
    }
}
