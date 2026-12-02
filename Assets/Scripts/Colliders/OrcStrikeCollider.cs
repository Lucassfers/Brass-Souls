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

    // ESTE COLLIDER SÓ CAUSA DANO PELO StrikeAttack() (OverlapSphere NO MOMENTO DO GOLPE).
    // SEM ISSO, SE ELE FICAR NUM OBJETO COM COLLIDER (EX.: O MACHADO), O OnTriggerEnter DO DamageCollider
    // TAMBÉM DISPARARIA JUNTO COM O OrcAxDamageCollider E APLICARIA UM SEGUNDO DANO (ZERADO) NO PLAYER.
    protected override void OnTriggerEnter(Collider other)
    {

    }

    public void StrikeAttack()
    {
        // CÓDIGO ANTIGO:
        //     GameObject strikeVFX = Instantiate(orcCharacterManager.orcCombatManager.orcImpactVFX, transform);
        // CRIAVA O FX COMO FILHO DESTE TRANSFORM: ELE HERDAVA A ROTAÇÃO E SEGUIA O MACHADO QUANDO ELE SUBIA.
        //
        // CÓDIGO NOVO: O FX NASCE SOLTO NO MUNDO, NA POSIÇÃO DESTE OBJETO (Axe_Impact_Point, NA LÂMINA),
        // COM A ALTURA TRAVADA NO CHÃO (PÉS DO ORC) E SEM ROTAÇÃO, OU SEJA, DEITADO E PARADO NO LOCAL DO IMPACTO.
        Vector3 impactPoint = transform.position;
        impactPoint.y = orcCharacterManager.transform.position.y;
        GameObject strikeVFX = Instantiate(orcCharacterManager.orcCombatManager.orcImpactVFX, impactPoint, Quaternion.identity);
        if (WorldCharacterEffectsManager.instance != null)
            CharacterEffectsManager.PlayOneShotVFX(WorldCharacterEffectsManager.instance.heavyGroundHitVFX, impactPoint, WorldCharacterEffectsManager.instance.heavyGroundHitScale);

        // NOVO - TREMOR DE IMPACTO (2026-11-16): antes a explosao so tinha VFX e dano.
        if (PlayerCamera.instance != null)
            PlayerCamera.instance.Shake(impactPoint, 0.3f, 0.4f);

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
