using UnityEditor.Experimental.GraphView;
using UnityEngine;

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
    [SerializeField] float minimumPivot = -30; // O PONTO MAIS BAIXO PARA OLHAR PRA BAIXO
    [SerializeField] float maximumPivot = 60; // O PONTO ALTO BAIXO PARA OLHAR PRA CIMA

    [Header("Valores da camera")]
    private Vector3 cameraVelocity;
    [SerializeField] float leftAndRightLookAngle;
    [SerializeField] float upAndDownLookAngle;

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
    }

    public void HandleAllCameraActions()
    {
        if (player != null)
        {
            HandleFollowTarget();
            HandleRotations();
            // COLIDIR COM OBJETOS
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

        // NORMAL ROTATIONS
        // GIRA PRA ESQUERDA E DIREITA BASEADO NO MOVIMENTO DO MOUSE
        leftAndRightLookAngle += (PlayerInputManager.instance.cameraHorizontalInput * leftAndRightRotationSpeed) * Time.deltaTime;
        // GIRA PRA CIMA E BAIXO BASEADO NO MOVIMENTO DO MOUSE
        upAndDownLookAngle -= (PlayerInputManager.instance.cameraVerticalInput * upAndDownRotationSpeed) * Time.deltaTime;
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
