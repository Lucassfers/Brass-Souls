using UnityEngine;

[CreateAssetMenu(menuName = "Character Effects/Instant Effects/Take Blocked Damage")]
public class TakeBlockedDamageEffect : InstantCharacterEffect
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

    [Header("Stamina Damage")]
    [UnityEngine.Serialization.FormerlySerializedAs("baseStaminaDamage")]
    public float staminaDamage = 0;
    public float finalStaminaDamage = 0;
    public float minimumStaminaDamage = 5; // TODO GOLPE DEFENDIDO CUSTA ALGO, MESMO SEM DANO DE POISE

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
        if (character.characterNetworkManager.isInvulnerable.Value)
            return;
        base.ProcessEffect(character);

        Debug.Log("HIT WAS BLOCKED!");
        if (character.isDead.Value)
            return;

        CalculateDamage(character);
        CalculateStaminaDamage(character);
        //PlayDirectionalBasedDamageAnimation(character);
        PlayDamageSFX(character);
        PlayDamageVFX(character);

        CheckForGuardBreak(character);
    }

    private void CalculateDamage(CharacterManager character)
    {
        if (!character.IsOwner)
            return;

        if (characterCausingDamage != null)
        {

        }

        Debug.Log("ORIGINAL PHYSICAL DAMAGE: " + physicalDamage);
        
        physicalDamage -= (physicalDamage * (character.characterStatsManager.blockingPhysicalAbsorption / 100));
        magicDamage -= (magicDamage * (character.characterStatsManager.blockingMagicAbsorption / 100));
        fireDamage -= (fireDamage * (character.characterStatsManager.blockingFireAbsorption / 100));
        lightningDamage -= (lightningDamage * (character.characterStatsManager.blockingLightningAbsorption / 100));
        eterDamage -= (eterDamage * (character.characterStatsManager.blockingEterAbsorption / 100));

        finalDamageDealt = Mathf.RoundToInt(physicalDamage + magicDamage + fireDamage + lightningDamage + eterDamage);

        if (finalDamageDealt <= 0)
        {
            finalDamageDealt = 0;
        }

        Debug.Log("FINAL PHYSICAL DAMAGE: " + physicalDamage);
        character.characterNetworkManager.currentHealth.Value -= finalDamageDealt;


    }

    private void CalculateStaminaDamage(CharacterManager character)
    {
        if (!character.IsOwner)
            return;

        finalStaminaDamage = staminaDamage;

        float staminaDamageAbsorption = finalStaminaDamage * (character.characterStatsManager.blockingStability / 100);
        float staminaDamageAfterAbsorption = Mathf.Max(minimumStaminaDamage, finalStaminaDamage - staminaDamageAbsorption);

        character.characterNetworkManager.currentStamina.Value -= staminaDamageAfterAbsorption;
    }

    private void CheckForGuardBreak(CharacterManager character)
    {
        //if (character.characterNetworkManager.currentStamina.Value <= 0)
        // SFX Q NAO TEM

        if (!character.IsOwner)
            return;

        if (character.characterNetworkManager.currentStamina.Value <= 0)
        {
            character.characterAnimatorManager.PlayTargetActionAnimation("Guard_Break_01", true);
            AudioDoJogo.TocarEm(AudioDoJogo.Sons ? AudioDoJogo.Sons.quebraDeGuarda : null, character.transform.position + Vector3.up, 1f, .03f);
            character.characterNetworkManager.isBlocking.Value = false;
        }
    }

    private void PlayDamageVFX(CharacterManager character)
    {
        character.characterEffectsManager.PlayBlockSparksVFX(contactPoint);
    }

    private void PlayDamageSFX(CharacterManager character)
    {
        // golpe aparado: metal no escudo, no ponto do contato
        AudioDoJogo.TocarEm(AudioDoJogo.Sortear(AudioDoJogo.Sons ? AudioDoJogo.Sons.bloqueioEscudo : null), contactPoint, 1f);
    }

    private void PlayDirectionalBasedDamageAnimation(CharacterManager character)
    {
        if (!character.IsOwner)
            return;

        if (character.isDead.Value)
            return;

        DamageIntensity damageIntensity = WorldUtilityManager.Instance.GetDamageIntensityBasedOnPoiseDamage(poiseDamage);

        switch (damageIntensity)
        {
            case DamageIntensity.Ping:
                damageAnimation = "Block_Ping_01";
                break;
            case DamageIntensity.Light:
                damageAnimation = "Block_Light_01";
                break;
            case DamageIntensity.Medium:
                damageAnimation = "Block_Medium_01";
                break;
            case DamageIntensity.Heavy:
                damageAnimation = "Block_Heavy_01";
                break;
            case DamageIntensity.Colossal:
                damageAnimation = "Block_Colossal_01";
                break;
        }
            character.characterAnimatorManager.lastDamageAnimationPlayed = damageAnimation;
            character.characterAnimatorManager.PlayTargetActionAnimation(damageAnimation, true);
        }
    }


