using System.Collections.Generic;
using UnityEngine;

public class OrcStrikeCollider : DamageCollider
{
    [SerializeField] AIOrcCharacterManager orcCharacterManager;

    protected override void Awake()
    {
        base.Awake();

        orcCharacterManager = GetComponentInParent<AIOrcCharacterManager>();
    }

    public void StrikeAttack()
    {
        GameObject strikeVFX = Instantiate(orcCharacterManager.orcCombatManager.orcImpactVFX, transform);

        Collider[] colliders = Physics.OverlapSphere(transform.position, orcCharacterManager.orcCombatManager.strikeAttackAOERadius, WorldUtilityManager.Instance.GetCharacterLayers());
        List<CharacterManager> charactersDamaged = new List<CharacterManager>();
        float strikeDamage = orcCharacterManager.orcCombatManager.baseDamage * orcCharacterManager.orcCombatManager.strongAttackDamageModifier;

        foreach (var collider in colliders)
        {
            CharacterManager character = collider.GetComponentInParent<CharacterManager>();

            if (character != null)
            {
                if (charactersDamaged.Contains(character))
                    continue;

                if (character == orcCharacterManager)
                    continue;

                charactersDamaged.Add(character);

                if (character.IsOwner)
                {
                    TakeDamageEffect damageEffect = Instantiate(WorldCharacterEffectsManager.instance.takeDamageEffect);
                    damageEffect.physicalDamage = strikeDamage;
                    damageEffect.poiseDamage = strikeDamage;
                    character.characterEffectsManager.ProcessInstantEffect(damageEffect);
                }
            }
        }
    }
}
