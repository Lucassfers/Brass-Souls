using UnityEngine;

public class AIEnemyCombatManager : AICharacterCombatManager
{
    [Header("Damage Collider")]
    [SerializeField] EnemySwordDamageCollider enemySwordDamageCollider;

    [Header("Damage")]
    [SerializeField] int baseDamage = 25;
    [SerializeField] float basePoiseDamage = 20f;
    [SerializeField] float attack01DamageModifier = 1f;
    [SerializeField] float attack02DamageModifier = 1.4f;

    public void SetAttack01Damage()
    {
        enemySwordDamageCollider.physicalDamage = baseDamage * attack01DamageModifier;
        enemySwordDamageCollider.poiseDamage = basePoiseDamage * attack01DamageModifier;
    }

    public void SetAttack02Damage()
    {
        enemySwordDamageCollider.physicalDamage = baseDamage * attack02DamageModifier;
        enemySwordDamageCollider.poiseDamage = basePoiseDamage * attack02DamageModifier;
    }

    public void OpenSwordDamageCollider()
    {
        aiCharacter.characterSoundFXManager.PlayAttackGruntSoundFX();
        enemySwordDamageCollider.EnableDamageCollider();
    }

    public void CloseSwordDamageCollider()
    {
        enemySwordDamageCollider.DisableDamageCollider();
    }

    public override void CloseAllDamageColliders()
    {
        if (enemySwordDamageCollider != null)
            enemySwordDamageCollider.DisableDamageCollider();
    }
}
