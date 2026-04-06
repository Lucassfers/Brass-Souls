using UnityEngine;
using UnityEngine.SceneManagement;

public class PlayerInputManager : MonoBehaviour
{
    public static PlayerInputManager instance;
    PlayerControls playerControls;

    [SerializeField] Vector2 movementInput;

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

        // QUANDO UMA CENA MUDA, ESSE CODIGO RODA
        SceneManager.activeSceneChanged += OnSceneChange;
        
        instance.enabled = false;
    }

    // QUANDO UMA CENA MUDA ESSA FUNÇÃO RODA
    private void OnSceneChange(Scene oldScene, Scene newScene)
    {
        // SE A NOVA CENA FOR A CENA DO MUNDO, O SCRIPT DO CONTROLE DO PLAYER É HABILITADO
        if (newScene.buildIndex == WorldSaveGameManager.instance.GetWorldSceneIndex())
        {
            instance.enabled = true;
        }
        // SE A NOVA CENA NÃO FOR A CENA DO MUNDO, O SCRIPT DO CONTROLE DO PLAYER É DESABILITADO
        // ISSO É IMPORTANTE PARA QUE O CONTROLE DO PLAYER NÃO INTERFIRA NAS OUTRAS CENAS, COMO O MENU PRINCIPAL
        else
        {
            instance.enabled = false;
        }
    }

    private void OnEnable()
    {
        if (playerControls == null)
        {
            playerControls = new PlayerControls();

            playerControls.PlayerMovement.Movement.performed += i => movementInput = i.ReadValue<Vector2>();
        }

        playerControls.Enable();
    }

    private void OnDestroy()
    {
        // A CENA ANTIGA É DESTRUIDA, IMPORTANTE PARA NÃO HAVER EXCESSO DE MEMORIA
        SceneManager.activeSceneChanged -= OnSceneChange;
    }
}
