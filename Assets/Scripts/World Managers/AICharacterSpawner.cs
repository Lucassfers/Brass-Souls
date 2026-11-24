using UnityEngine;
using Unity.Netcode;

public class AICharacterSpawner : MonoBehaviour
{
    [Header("Character")]
    [SerializeField] GameObject characterGameObject;
    [SerializeField] GameObject instantiatedGameObject;

    [Header("Drop")]
    [SerializeField] GameObject dropAoMorrer;   // prefab de rede largado quando este inimigo morre (ex.: a lanterna do acendedor)

    private void Awake()
    {
    }

    private void Start()
    {
        WorldAIManager.instance.SpawnCharacter(this);
        gameObject.SetActive(false);
    }

    public void AttemptToSpawnCharacter()
    {
        if (characterGameObject != null)
        {
            instantiatedGameObject = Instantiate(characterGameObject);
            instantiatedGameObject.transform.position = transform.position;
            instantiatedGameObject.transform.rotation = transform.rotation;
            instantiatedGameObject.GetComponent<NetworkObject>().Spawn();
            AICharacterManager aiCharacter = instantiatedGameObject.GetComponent<AICharacterManager>();
            aiCharacter.dropAoMorrer = dropAoMorrer;
            WorldAIManager.instance.AddCharacterToSpawnedCharactersList(aiCharacter);
        }
    }
}
