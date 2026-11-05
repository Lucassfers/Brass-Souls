using UnityEngine;
using Unity.Netcode;

public class PlayerUIManager : MonoBehaviour
{
    public static PlayerUIManager instance;
    [Header("NETWORK JOIN")]
    [SerializeField] bool startGameAsClient;

    [HideInInspector] public PlayerUIHudManager playerUIHudManager;
    [HideInInspector] public PlayerUIPopUpManager playerUIPopUpManager;

    [Header("UI Flags")]
    public bool menuWindowsIsOpen = false;
    public bool popUpWindowsIsOpen = false;

    private void Awake()
    {
        if (instance == null)
        {
            instance = this;
        }
        else         {
            Destroy(gameObject);
        }

        playerUIHudManager = GetComponentInChildren<PlayerUIHudManager>();
        playerUIPopUpManager = GetComponentInChildren<PlayerUIPopUpManager>();
    }

    private void Start()
    {
       DontDestroyOnLoad(gameObject);
     }

    private void Update()
    {
        if (startGameAsClient)
        {
            startGameAsClient = false;
            // DEVEMOS PRIMEIRO DESLIGAR, PORQUE NOS DEVEMOS INICIAR COMO UM HOST DURANTE A TITLE SCREEN
            NetworkManager.Singleton.Shutdown();
            // ENTÃO RESTARTAR, COMO CLIENT
            NetworkManager.Singleton.StartClient();
        }
    }
}

// using UnityEngine;
// using Unity.Netcode;

// public class PlayerUIManager : MonoBehaviour
// {
//     public static PlayerUIManager instance;

//     [Header("NETWORK JOIN")]
//     [SerializeField] private bool startGameAsClient;

//     public bool StartGameAsClient
//     {
//         get { return startGameAsClient; }
//         set
//         {
//             if (value)
//             {
//                 // DEVEMOS PRIMEIRO DESLIGAR
//                 NetworkManager.Singleton.Shutdown();

//                 // ENTÃO RESTARTAR COMO CLIENT
//                 NetworkManager.Singleton.StartClient();

//                 startGameAsClient = false; // reseta automaticamente
//                 return;
//             }

//             startGameAsClient = value;
//         }
//     }

//     private void Awake()
//     {
//         if (instance == null)
//         {
//             instance = this;
//         }
//         else
//         {
//             Destroy(gameObject);
//         }
//     }
// }