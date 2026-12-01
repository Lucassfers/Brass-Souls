using UnityEngine;

[CreateAssetMenu(menuName = "Character Effects/Instant Effects/Take Critical Damage")]
public class TakeCriticalDamageEffect : TakeDamageEffect
{
    public override void ProcessEffect(CharacterManager character)
    {
        if (character.characterNetworkManager.isInvulnerable.Value || character.isDead.Value)
            return;

        CalculateDamage(character);
    }

    protected override void CalculateDamage(CharacterManager character)
    {
        if (!character.IsOwner)
            return;

        // APLICA OS MESMOS CÁLCULOS DO DANO NORMAL, SEM REDUZIR A VIDA AGORA.
        finalDamageDealt = Mathf.RoundToInt(physicalDamage + magicDamage + fireDamage + eterDamage);
        if (finalDamageDealt <= 0)
            finalDamageDealt = 1;

        character.characterCombatManager.pendingCriticalDamage = finalDamageDealt;

        character.characterStatsManager.totalPoiseDamage -= poiseDamage;
        character.characterCombatManager.previousPoiseDamageTaken = poiseDamage;

        float remainingPoise = character.characterStatsManager.basePoiseDefense +
            character.characterStatsManager.offensivePoiseBonus + character.characterStatsManager.totalPoiseDamage;
        if (remainingPoise <= 0)
        {
            poiseIsBroken = true;
            character.characterStatsManager.totalPoiseDamage = 0;
        }

        character.characterStatsManager.poiseResetTimer = character.characterStatsManager.defaultPoiseResetTime;
    }
}
