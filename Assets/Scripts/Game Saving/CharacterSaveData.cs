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

    // FICHA INICIAL DE UM PERSONAGEM NOVO
    //
    // COMO ERA:
    //     public int currentHealth;
    //     public float currentStamina;
    //     public int vitality;
    //     public int endurance;
    // SEM VALOR INICIAL, ESSES CAMPOS NASCIAM COM O PADRÃO DO C#, QUE É 0.
    //
    // O PROBLEMA:
    // AO INICIAR UM JOGO NOVO, O WorldSaveGameManager.AttemptToCreateNewGame() CRIA UM "new CharacterSaveData()"
    // E CARREGA O MUNDO. O PlayerManager.LoadGameDataFromCurrentCharacterData() ENTÃO COPIA ESSES VALORES PARA O JOGADOR,
    // SOBRESCREVENDO O QUE ESTIVER NO PREFAB DO PLAYER. COM TUDO EM 0: VITALIDADE 0 -> VIDA MÁXIMA 0 (0 x 15),
    // VIDA ATUAL 0 -> O CheckHP() DETECTAVA VIDA <= 0 E O PERSONAGEM COMEÇAVA O JOGO MORTO.
    //
    // O QUE MUDOU:
    // OS CAMPOS AGORA NASCEM COM UMA FICHA INICIAL VÁLIDA (VITALIDADE 10, RESISTÊNCIA 10, VIDA E ESTAMINA CHEIAS).
    // NENHUM MÉTODO FOI ALTERADO: O FLUXO DE NOVO JOGO E DE CARREGAMENTO CONTINUA O MESMO, SÓ RECEBE VALORES VÁLIDOS.
    //
    // O QUE NÃO MUDA:
    // O FORMATO DO JSON É O MESMO (MESMOS CAMPOS E TIPOS). SAVES EXISTENTES NÃO SÃO AFETADOS, POIS O JSON JÁ TRAZ
    // ESSES CAMPOS E ELES SUBSTITUEM ESTES VALORES INICIAIS AO CARREGAR.
    //
    // ATENÇÃO:
    // A VIDA E A ESTAMINA INICIAIS PRECISAM ACOMPANHAR A FÓRMULA DO CharacterStatsManager
    // (VIDA = VITALIDADE x 15, ESTAMINA = RESISTÊNCIA x 10). SE MUDAR A VITALIDADE OU A RESISTÊNCIA INICIAL, ATUALIZE OS DOIS.
    [Header("Resources")]
    public int currentHealth = 150;      // VITALIDADE 10 x 15
    public float currentStamina = 100;   // RESISTÊNCIA 10 x 10

    [Header("Stats")]
    public int vitality = 10;
    public int endurance = 10;

    [Header("Caldeiras Da Ordem")]
    public SerializableDictionary<int, bool> caldeirasDaOrdemActivated;    // O INT É O ID DA CALDEIRA, O BOOL É O STATUS DE ATIVADO
    public int ultimaCaldeiraDaOrdemID = -1;    // ONDE O JOGADOR RENASCE AO MORRER (-1 = NENHUMA AINDA, RENASCE ONDE COMEÇOU)
    
    [Header("Bosses")]
    public SerializableDictionary<int, bool> bossesAwakened;    // O INT É O ID DO BOSS, O BOOL É O STATUS DE DESPERTADO
    public SerializableDictionary<int, bool> bossesDefeated;    // O INT É O ID DO BOSS, O BOOL É O STATUS DE DERROTADO

    public CharacterSaveData()
    {
        caldeirasDaOrdemActivated = new SerializableDictionary<int, bool>();
        bossesAwakened = new SerializableDictionary<int, bool>();
        bossesDefeated = new SerializableDictionary<int, bool>();
    }

}
