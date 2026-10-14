using UnityEngine;

[System.Serializable]
// DESTE QUE QUEREMOS REFERENCIAR ESSE SCRIPT PARA TODO SAVE FILE, ESSE SCRIPT NÃO É UM MONOBEHAVIOUR, NA VERDADE É UM SERIALIZABLE
public class CharacterSaveData
{
    [Header("SCENE INDEX")]
    public int sceneIndex = 1;

    [Header("Character Name")]
    public string characterName = "Character";
    
    [Header("Time Played")]
    public float secondsPlayed;


    // PERGUNTA: PORQUE NÃO USAR UM VECTOR3?
    // REPOSTA: PORQUE O VECTOR3 NÃO É SERIALIZABLE, ENTÃO NÃO PODE SER REFERENCIADO DENTRO DE UM SAVE FILE, ENTÃO TEMOS QUE USAR FLOATS SEPARADOS PARA CADA COORDENADA
    [Header("World Coordinates")]
    public float xPosition;
    public float yPosition;
    public float zPosition;

    [Header("Resources")]
    public int currentHealth;
    public float currentStamina;

    [Header("Stats")]
    public int vitality;
    public int endurance;
    
    [Header("Bosses")]
    public SerializableDictionary<int, bool> bossesAwakened;    // O INT É O ID DO BOSS, O BOOL É O STATUS DE DESPERTADO
    public SerializableDictionary<int, bool> bossesDefeated;    // O INT É O ID DO BOSS, O BOOL É O STATUS DE DERROTADO

    public CharacterSaveData()
    {
        bossesAwakened = new SerializableDictionary<int, bool>();
        bossesDefeated = new SerializableDictionary<int, bool>();
    }

}
