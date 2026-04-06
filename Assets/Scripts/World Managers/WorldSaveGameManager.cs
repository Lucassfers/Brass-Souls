using UnityEngine;
using UnityEngine.SceneManagement;
using System.Collections;

public class WorldSaveGameManager : MonoBehaviour
{
    public static WorldSaveGameManager instance;

    [SerializeField] int worldSceneIndex = 1;
    private void Awake()
    {
        // SÓ PODE TER UMA INSTANCIA DO SCRIPT AO MESMO TEMPO, SE EXISTIR MAIS DE UMA, A NOVA INSTANCIA É DESTRUÍDA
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

    public IEnumerator LoadNewGame()
    {
        AsyncOperation loadOperation = SceneManager.LoadSceneAsync(worldSceneIndex);
        
        yield return null;
    }

    public int GetWorldSceneIndex()
    {
        return worldSceneIndex;
    }

}
