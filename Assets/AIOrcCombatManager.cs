using UnityEngine;

public class AIOrcCombatManager : AICharacterCombatManager
{
    [Header("Damage Collider")]
    [SerializeField] OrcAxDamageCollider orcAxDamageCollider;

    [Header("Damage")]
    [SerializeField] int baseDamage = 25;
    [SerializeField] float attack01DamageModifier = 1f;
    [SerializeField] float attack02DamageModifier = 1.4f;
    [SerializeField] float attack03DamageModifier = 1.8f;

    public void SetAttack01Damage()
    {
        orcAxDamageCollider.physicalDamage = baseDamage * attack01DamageModifier;
    }

    public void SetAttack02Damage()
    {
        orcAxDamageCollider.physicalDamage = baseDamage * attack02DamageModifier;
    }

    public void SetAttack03Damage()
    {
        orcAxDamageCollider.physicalDamage = baseDamage * attack03DamageModifier;
    }

    public void OpenAxDamageCollider()
    {
        aiCharacter.characterSoundFXManager.PlayAttackGrunt();
        orcAxDamageCollider.EnableDamageCollider();
    }

    public void CloseAxDamageCollider()
    {
        orcAxDamageCollider.DisableDamageCollider();
    }

    public void StrongAxeStrike()
    {
        
    }
}
