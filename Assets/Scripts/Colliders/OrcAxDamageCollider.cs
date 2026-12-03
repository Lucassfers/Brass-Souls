using UnityEngine;

public class OrcAxDamageCollider : DamageCollider
{
    [SerializeField] AIBossCharacterManager bossCharacter;

   protected override void Awake()
    {
        base.Awake();
        
        damageCollider = GetComponent<Collider>();
        bossCharacter = GetComponentInParent<AIBossCharacterManager>();
    }
    // A POSIÇÃO DO MACHADO NÃO SERVE: NO GOLPE DE CIMA ELE FICA SOBRE O JOGADOR E A DEFESA NUNCA PEGAVA. USA O CORPO DO BOSS, NO PLANO.
    protected override void GetBlockingDotValue(CharacterManager damageTarget)
    {
        directionFromAttackToDamageTarget = bossCharacter.transform.position - damageTarget.transform.position;
        directionFromAttackToDamageTarget.y = 0;
        dotValueFromAttackToDamageTarget = Vector3.Dot(directionFromAttackToDamageTarget.normalized, damageTarget.transform.forward);
    }

   protected override void DamageTarget(CharacterManager damageTarget)
    {
        if (charactersDamaged.Contains(damageTarget))
            return;
        
        charactersDamaged.Add(damageTarget);

        TakeDamageEffect damageEffect = Instantiate(WorldCharacterEffectsManager.instance.takeDamageEffect);
        damageEffect.physicalDamage = physicalDamage;
        damageEffect.magicDamage = magicDamage;
        damageEffect.fireDamage = fireDamage;
        damageEffect.eterDamage = eterDamage;
        damageEffect.poiseDamage = poiseDamage;
        damageEffect.contactPoint = contactPoint;
        damageEffect.angleHitFrom = Vector3.SignedAngle(bossCharacter.transform.forward, damageTarget.transform.forward, Vector3.up);

        if (damageTarget.IsOwner)
        {
            damageTarget.characterNetworkManager.NotifyTheServerOfCharacterDamageServerRpc(damageTarget.NetworkObjectId, 
            bossCharacter.NetworkObjectId,
            damageEffect.physicalDamage, 
            damageEffect.magicDamage, 
            damageEffect.fireDamage, 
            damageEffect.eterDamage, 
            damageEffect.poiseDamage, 
            damageEffect.angleHitFrom, 
            damageEffect.contactPoint.x, 
            damageEffect.contactPoint.y, 
            damageEffect.contactPoint.z);
        }
    }
}
