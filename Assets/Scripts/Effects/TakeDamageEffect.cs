using UnityEngine;
using Unity.Netcode;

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
    protected int finalDamageDealt = 0; // O dano que o personagem recebe depois de TODOS os cálculos terem sido feitos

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

    // NOVO - GAME FEEL (2026-11-16): antes o golpe so tinha som e sangue.
    [Header("Game Feel")]
    [SerializeField] float hitStopDuration = 0.07f;
    [SerializeField] float damagedShakeIntensity = 0.25f;  // camera de quem apanha
    [SerializeField] float attackerShakeIntensity = 0.06f; // camera de quem acerta

    // STUN POR GOLPE (2026-12-01): tempo mínimo de recuperação do mob comum depois de cada reação de dano
    [Header("Hit Reaction (mob comum)")]
    [SerializeField] float hitReactionRecoveryTime = 0.5f;

    public override void ProcessEffect(CharacterManager character)
    {
        if (character.characterNetworkManager.isInvulnerable.Value || character.characterNetworkManager.isBeingCriticallyDamaged.Value)
            return;
        base.ProcessEffect(character);

        // SE O CHARACTER ESTÁ MORTO, NÃO PRECISA DE EFEITOS ADICIONAS DE DANO
        if (character.isDead.Value)
            return;

        // NOVO - GAME FEEL (2026-11-16): hit-stop + tremor antes do dano, para o golpe que mata tambem travar.
        PlayHitFeedback(character);

        CalculateDamage(character);
        PlayDirectionalBasedDamageAnimation(character);
        // CHECA POR BUILD UPS (VENENO, SANGRAMENTO ETC)
        PlayDamageSFX(character);
        PlayDamageVFX(character);

        CalculateStanceDamage(character);

        // Se o personagem que está recebendo dano for um inimigo, ele irá checar se o personagem que causou o dano está presente e irá mudar seu alvo para ele.
        
    }

    protected virtual void CalculateDamage(CharacterManager character)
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

        character.characterNetworkManager.currentHealth.Value -= finalDamageDealt;

        // CALCULA O DANO DE POISE PARA DETERMINAR SE O PERSONAGEM SERÁ ATORDOADO

        character.characterStatsManager.totalPoiseDamage -= poiseDamage;
        character.characterCombatManager.previousPoiseDamageTaken = poiseDamage;

        float remainingPoise = character.characterStatsManager.basePoiseDefense + character.characterStatsManager.offensivePoiseBonus + character.characterStatsManager.totalPoiseDamage;

        if (remainingPoise <= 0)
        {
            poiseIsBroken = true;
            // zera o acumulado ao quebrar, senão todo golpe seguinte atordoa até o reset de 8 s (stunlock)
            character.characterStatsManager.totalPoiseDamage = 0;
        }

        character.characterStatsManager.poiseResetTimer = character.characterStatsManager.defaultPoiseResetTime; 
    }

    // NOVO - GAME FEEL (2026-11-16): roda em todos os clientes, porque o dano chega a todos por ClientRpc.
    protected virtual void PlayHitFeedback(CharacterManager character)
    {
        // HIT-STOP: congela por um instante quem apanhou e quem bateu
        character.characterAnimatorManager.HitStop(hitStopDuration);

        if (characterCausingDamage != null)
            characterCausingDamage.characterAnimatorManager.HitStop(hitStopDuration);

        if (PlayerCamera.instance == null)
            return;

        // TREMOR: forte na camera do jogador local que apanha, leve na do que acerta
        if (character == PlayerCamera.instance.player)
            PlayerCamera.instance.Shake(character.transform.position, damagedShakeIntensity, 0.3f);
        else if (characterCausingDamage != null && characterCausingDamage == PlayerCamera.instance.player)
            PlayerCamera.instance.Shake(contactPoint, attackerShakeIntensity, 0.12f);
    }

    protected virtual void CalculateStanceDamage(CharacterManager character)
    {
        if (!character.IsOwner || character.characterNetworkManager.isBeingCriticallyDamaged.Value)
            return;

        if (character is AICharacterManager aiCharacter)
            aiCharacter.aiCharacterCombatManager.DamageStance(Mathf.RoundToInt(poiseDamage));
    }

    protected virtual void PlayDamageVFX(CharacterManager character)
    {
        character.characterEffectsManager.PlayBloodSplatterVFX(contactPoint);
    }

    protected virtual void PlayDamageSFX(CharacterManager character)
    {
        // lâmina na carne, no ponto do contato (biblioteca); sem biblioteca, o som antigo no personagem
        AudioClip impacto = AudioDoJogo.Sortear(AudioDoJogo.Sons ? AudioDoJogo.Sons.impactoCarne : null);
        if (impacto) AudioDoJogo.TocarEm(impacto, contactPoint, .9f);
        else character.characterSoundFXManager.PlaySoundFX(WorldSoundFXManager.instance.ChooseRandomSFXFromArray(WorldSoundFXManager.instance.physicalDamageSFX));
        character.characterSoundFXManager.PlayDamageGruntSoundFX();
    }

    protected virtual void PlayDirectionalBasedDamageAnimation(CharacterManager character)
    {
        if(!character.IsOwner)
            return;

        if (character.isDead.Value)
            return;

        // STUN POR GOLPE (2026-12-01): o mob comum (AI que não é boss) reage a TODO golpe com a animação média,
        // interrompendo o que estiver fazendo. O boss continua só atordoando quando a poise quebra.
        bool reactsToEveryHit = character is AICharacterManager && !(character is AIBossCharacterManager);
        bool interruptsAction = poiseIsBroken || reactsToEveryHit;

        if (interruptsAction)
        {
            if (angleHitFrom >= 145 && angleHitFrom <= 180)
            {
                damageAnimation = character.characterAnimatorManager.GetRandomAnimationFromList(character.characterAnimatorManager.forward_Medium_Damage);
            }
            else if (angleHitFrom <= -145 && angleHitFrom >= -180)
            {
                damageAnimation = character.characterAnimatorManager.GetRandomAnimationFromList(character.characterAnimatorManager.forward_Medium_Damage);
            }
            else if (angleHitFrom >= -45 && angleHitFrom <= 45) // CORRIGIDO (2026-12-01): era ">= -45 && <= -145" (impossível); ~0° = golpe pelas costas
            {
                damageAnimation = character.characterAnimatorManager.GetRandomAnimationFromList(character.characterAnimatorManager.backward_Medium_Damage);
            }
            else if (angleHitFrom >= -144 && angleHitFrom <= -45)
            {
                damageAnimation = character.characterAnimatorManager.GetRandomAnimationFromList(character.characterAnimatorManager.left_Medium_Damage);
            }
            else if (angleHitFrom >= 45 && angleHitFrom <= 144)
            {
                damageAnimation = character.characterAnimatorManager.GetRandomAnimationFromList(character.characterAnimatorManager.right_Medium_Damage);
            }
            else // else temporario
            {
                damageAnimation = character.characterAnimatorManager.GetRandomAnimationFromList(character.characterAnimatorManager.forward_Medium_Damage); //teste do wall of pain 
            }
            
        }
        else
        {
            if (angleHitFrom >= 145 && angleHitFrom <= 180)
            {
                damageAnimation = character.characterAnimatorManager.GetRandomAnimationFromList(character.characterAnimatorManager.forward_Ping_Damage);
            }
            else if (angleHitFrom <= -145 && angleHitFrom >= -180)
            {
                damageAnimation = character.characterAnimatorManager.GetRandomAnimationFromList(character.characterAnimatorManager.forward_Ping_Damage);
            }
            else if (angleHitFrom >= -45 && angleHitFrom <= 45) // CORRIGIDO (2026-12-01): era ">= -45 && <= -145" (impossível); ~0° = golpe pelas costas
            {
                damageAnimation = character.characterAnimatorManager.GetRandomAnimationFromList(character.characterAnimatorManager.backward_Ping_Damage);
            }
            else if (angleHitFrom >= -144 && angleHitFrom <= -45)
            {
                damageAnimation = character.characterAnimatorManager.GetRandomAnimationFromList(character.characterAnimatorManager.left_Ping_Damage);
            }
            else if (angleHitFrom >= 45 && angleHitFrom <= 144)
            {
                damageAnimation = character.characterAnimatorManager.GetRandomAnimationFromList(character.characterAnimatorManager.right_Ping_Damage);
            }
            else // else temporario
            {
                damageAnimation = character.characterAnimatorManager.GetRandomAnimationFromList(character.characterAnimatorManager.forward_Ping_Damage); //teste do wall of pain 
            }
            
        }

        character.characterAnimatorManager.lastDamageAnimationPlayed = damageAnimation;

        if (interruptsAction)
        {
            // STUNADO
            character.characterAnimatorManager.PlayTargetActionAnimation(damageAnimation, true);

            // STUN POR GOLPE (2026-12-01): a reação corta o ataque antes do evento que fecharia o colisor da arma.
            // Fecha aqui no dono; nos outros clientes fecha em CharacterNetworkManager.PerformActionAnimationFromServer.
            AICharacterManager aiCharacter = character as AICharacterManager;
            if (aiCharacter != null)
            {
                aiCharacter.aiCharacterCombatManager.CloseAllDamageColliders();

                // pequeno respiro depois da reação, para o mob não contra-atacar no mesmo instante
                if (reactsToEveryHit)
                    aiCharacter.aiCharacterCombatManager.actionRevoryTimer = Mathf.Max(aiCharacter.aiCharacterCombatManager.actionRevoryTimer, hitReactionRecoveryTime);
            }
        }
        else
        {
            // NÃO STUNADO: só o tranco na layer Ping (cabeça/peito); não mexe nos flags para não cancelar o ataque em andamento
            character.animator.CrossFade(damageAnimation, 0.2f);
            character.characterNetworkManager.NotifyTheServerOFActionAnimationServerRpc(NetworkManager.Singleton.LocalClientId, damageAnimation, character.characterAnimatorManager.applyRootMotion);
        }
    }
}
