using UnityEngine;

public class PlayerStatsManager : CharacterStatsManager
{
    PlayerManager player;
    protected override void Awake()
    {
        base.Awake();

        player = GetComponent<PlayerManager>();
    }

    protected override void Start()
    {
        base.Start();

        // POR QUE CALCULAR ISSO AQUI? 
        // QUANDO FIZERMOS UM MENU DE CRIAÇÃO DE PERSONAGEM, E DEFINIRMOS OS STATUS DEPENDENDO DA CLASSE, 
        // ISSO SERÁ CALCULADO LÁ. ATÉ ENTÃO, NO ENTANTO, OS STATUS NUNCA SÃO CALCULADOS, ENTÃO FAZEMOS ISSO AQUI NO START. 
        // SE UM ARQUIVO DE SALVAMENTO EXISTIR, ELES SERÃO SUBSTITUÍDOS AO CARREGAR EM UMA CENA.
        CalculateHealthBasedOnVitalityLevel(player.playerNetworkManager.vitality.Value);
        CalculateStaminaBasedOnEnduranceLevel(player.playerNetworkManager.endurance.Value);
    }
}
