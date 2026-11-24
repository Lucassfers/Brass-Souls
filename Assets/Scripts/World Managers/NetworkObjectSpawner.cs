using UnityEngine;
using Unity.Netcode;

public class NetworkObjectSpawner : MonoBehaviour
{
    [Header("Character")]
    [SerializeField] GameObject networkGameObject;
    [SerializeField] GameObject instantiatedGameObject;

    private void Awake()
    {
    }

    private void Start()
    {
        WorldObjectManager.instance.SpawnObject(this);
        gameObject.SetActive(false);
    }

    public void AttemptToSpawnCharacter()
    {
        if (networkGameObject != null)
        {
            instantiatedGameObject = Instantiate(networkGameObject);
            instantiatedGameObject.transform.position = transform.position;
            instantiatedGameObject.transform.rotation = transform.rotation;
            instantiatedGameObject.transform.localScale = transform.localScale;   // o Netcode replica a escala no spawn
            instantiatedGameObject.GetComponent<NetworkObject>().Spawn();
        }
    }
}
