using UnityEngine;

[CreateAssetMenu(menuName = "Character Effects/Instant Effects/Take Damage")]
public class TakeDamageEffect : InstantCharacterEffect
{
    [Header("Character Causing Damage")]
    public CharacterManager characterCausingDamage; // Se o dano for causado pelo ataque de outro personagem(Character), ele será armazenado aqui 

    [Header("Damage")]
    public float physicalDamage = 0; // (No futuro será dividido em "Padrão"(Standard), "Golpe"(Strike), "Corte"(Slash) e "Perfurante"(Pierce))
    [UnityEngine.Serialization.FormerlySerializedAs("magicalDamage")]
    public float magicDamage = 0;
    public float fireDamage = 0;
    public float lightningDamage = 0;
    public float eterDamage = 0;

    [Header("Final Damage")]
    private int finalDamageDealt = 0; // O dano que o personagem recebe depois de TODOS os cálculos terem sido feitos

    [Header("Poise")]
    public float poiseDamage = 0;
    public bool poiseIsBroken = false;      // Se a poise de um personagem for quebrada, ele será "Atordoado" e tocará uma animação de dano

    // (TO DO) BUILD UPS
    // build up effect amounts

    [Header("Animation")]
    public bool playDamageAnimation = true;
    public bool manuallySelectDamageAnimation = false;
    public string damageAnimation;

    [Header("Sound FX")]
    public bool willPlayDamageSFX = true;
    public AudioClip elementalDamageSFX;    // USADO ALÉM DO SFX REGULAR SE HOUVER DANO ELEMENTAL PRESENTE (Mágico/Fogo/Relâmpago/Sagrado)

    [Header("Direction Damage Taken From")]
    public float angleHitFrom;              // Usado para determinar qual animação de dano tocar (Mover para trás, para a esquerda, para a direita, etc.)
    public Vector3 contactPoint;            //Usado para determinar onde o efeito de sangue será instanciado

    public override void ProcessEffect(CharacterManager character)
    {
        base.ProcessEffect(character);

        // SE O CHARACTER ESTÁ MORTO, NÃO PRECISA DE EFEITOS ADICIONAS DE DANO
        if (character.isDead.Value)
        {
            return;
        }
        // CHEK FOR "IVULNERABILITY"

        CalculateDamage(character);
        // CHECA A DIREÇÃO DE ONDE O DANO VEIO
        // TOCA A ANIMAÇÃO DE DANO
        // CHECA POR BUILD UPS (VENENO, SANGRAMENTO ETC)
        playDamageSFX(character);
        PlayDamageVFX(character);

        // Se o personagem que está recebendo dano for um inimigo, ele irá checar se o personagem que causou o dano está presente e irá mudar seu alvo para ele.
        
    }

    private void CalculateDamage(CharacterManager character)
    {
        if (!character.IsOwner)
            return;
     
        if (characterCausingDamage != null)
        {
            // CHECA POR MODIFICADORES DE DANO E MODIFICA O DANO BASE (BUFF DE DANO FÍSICO/ELEMENTAL)
        }

        // CHECA O PERSONAGEM PARA DEFESAS PLANAS E SUBTRAI-OS DO DANO
         
        // CHECA O PERSONAGEM PARA ABSORÇÕES DE ARMADURA E SUBTRAI A PERCENTAGEM DO DANO

        // ADICIONE TODOS OS TIPOS DE DANO JUNTOS E APLIQUE O DANO FINAL
        finalDamageDealt = Mathf.RoundToInt(physicalDamage + magicDamage + fireDamage + lightningDamage + eterDamage);

        if (finalDamageDealt <= 0)
        {
            finalDamageDealt = 1; 
        }

        Debug.Log("Final Damage Dealt: " + finalDamageDealt);
        character.characterNetworkManager.currentHealth.Value -= finalDamageDealt;

        // CALCULA O DANO DE POISE PARA DETERMINAR SE O PERSONAGEM SERÁ ATORDOADO
    }

    private void PlayDamageVFX(CharacterManager character)
    {
        character.characterEffectsManager.PlayBloodSplatterVFX(contactPoint);
    }

    private void PlayDamageSFX(CharacterManager character)
    {
        AudioClip physicalDamageSFX = WorldSoundFXManager.instance.ChooseRandomSFXFromArray(WorldSoundFXManager.instance.physicalDamageSFX);

        character.characterSoundFXManager.PlaySoundFX(physicalDamageSFX);
    }
}
