using UnityEngine;
using Unity.Netcode;
using UnityEngine.SceneManagement;
using System.Collections;
using System.Collections.Generic;
using System.Linq;

public class WorldAIManager : MonoBehaviour
{
    public static WorldAIManager instance;

    [Header("Characters")]
    [SerializeField] List<AICharacterSpawner> aiCharacterSpawners;
    [SerializeField] List<AICharacterManager> spawnedInCharacters;
    [SerializeField] List<AIBossCharacterManager> spawnedInBosses;

    private void Awake()
    {
        if (instance == null)
        {
            instance = this;
            // As listas são preenchidas em runtime. Uma referência salva no prefab (ex.: o asset Enemy.prefab)
            // passava pelo null-check e o GetComponent nela derrubava a build ao descansar ou renascer.
            spawnedInCharacters.Clear();
            spawnedInBosses.Clear();
        }
        else
        {
            Destroy(gameObject);
        }
    }

    public void AddCharacterToSpawnedCharactersList(AICharacterManager character)
    {
        if (spawnedInCharacters.Contains(character))
            return;

        spawnedInCharacters.Add(character);

        AIBossCharacterManager bossCharacter = character as AIBossCharacterManager;

        if (bossCharacter != null)
        {
            if (spawnedInBosses.Contains(bossCharacter))
                return;
            
            spawnedInBosses.Add(bossCharacter);
        }
    }

    public AIBossCharacterManager GetBossCharacterByID(int ID)
    {
        return spawnedInBosses.FirstOrDefault(boss => boss.bossID == ID);
    }

    public void ResetAllCharacters()
    {
        DespawnAllCharacters();
        
        foreach (var spawner in aiCharacterSpawners)
        {
            spawner.AttemptToSpawnCharacter();
        }
    }

    public void SpawnCharacter(AICharacterSpawner aiCharacterSpawner)
    {
        if (NetworkManager.Singleton.IsServer)
        {            
            aiCharacterSpawners.Add(aiCharacterSpawner);
            aiCharacterSpawner.AttemptToSpawnCharacter();
        }
    }

    private void DespawnAllCharacters()
    {
        foreach (var character in spawnedInCharacters)
        {
            // A lista serializada no prefab pode conter referências antigas inválidas.
            if (character == null) continue;
            var netObj = character.GetComponent<NetworkObject>();
            if (netObj != null && netObj.IsSpawned) netObj.Despawn();
        }

        spawnedInCharacters.Clear();
        spawnedInBosses.Clear();
    }

    private void DisableAllCharacters()
    {
        
    }

}
