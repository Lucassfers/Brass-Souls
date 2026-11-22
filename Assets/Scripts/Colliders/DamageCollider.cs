using System.Collections.Generic;
using UnityEngine;

public class DamageCollider : MonoBehaviour
{
    [Header("Collider")]
    [SerializeField] protected Collider damageCollider;

    [Header("Damage")]
    public float physicalDamage = 0; // (No futuro será dividido em "Padrão"(Standard), "Golpe"(Strike), "Corte"(Slash) e "Perfurante"(Pierce))
    [UnityEngine.Serialization.FormerlySerializedAs("magicalDamage")]
    public float magicDamage = 0;
    public float fireDamage = 0;
    public float lightningDamage = 0;
    public float eterDamage = 0;

    [Header("Contact Point")]
    protected Vector3 contactPoint;

    [Header("Characters Damaged")]
    protected List<CharacterManager> charactersDamaged = new List<CharacterManager>();

    [Header("Block")]
    protected Vector3 directionFromAttackToDamageTarget;
    protected float dotValueFromAttackToDamageTarget;


    protected virtual void Awake()
    {

    }

    protected virtual void OnTriggerEnter(Collider other)
    {
        CharacterManager damageTarget = other.GetComponentInParent<CharacterManager>();

        if (damageTarget != null)
        {
            contactPoint = other.gameObject.GetComponent<Collider>().ClosestPointOnBounds(transform.position);

            // CHECA SE PODEMOS DANO A ESTE ALVO COM BASE NO FOGO AMIGO

            // CHECA SE O ALVO ESTÁ BLOQUEANDO

            if (damageTarget.characterNetworkManager.isInvulnerable.Value)
                return;

            CheckForBlock(damageTarget);
            DamageTarget(damageTarget);
        }
    }

    protected virtual void CheckForBlock(CharacterManager damageTarget)
    {
        if (charactersDamaged.Contains(damageTarget))
            return;

        GetBlockingDotValue(damageTarget);

        // DEBUG TEMPORÁRIO: REMOVER DEPOIS DE DIAGNOSTICAR O BLOQUEIO
        Debug.Log("[CheckForBlock] " + GetType().Name + " -> " + damageTarget.name +
            " | isBlocking: " + damageTarget.characterNetworkManager.isBlocking.Value +
            " | dot: " + dotValueFromAttackToDamageTarget +
            " | IsOwner: " + damageTarget.IsOwner);

        // O ALVO ESTÁ BLOQUEANDO, REDUZIR DANO OU CANCELAR DANO
        // IMPLEMENTAR LÓGICA DE BLOQUEIO AQUI
        if (damageTarget.characterNetworkManager.isBlocking.Value && dotValueFromAttackToDamageTarget > 0.3f)
        {
            charactersDamaged.Add(damageTarget);
            TakeBlockedDamageEffect damageEffect = Instantiate(WorldCharacterEffectsManager.instance.takeBlockedDamageEffect);

            damageEffect.physicalDamage = physicalDamage;
            damageEffect.magicDamage = magicDamage;
            damageEffect.fireDamage = fireDamage;
            damageEffect.eterDamage = eterDamage;
            damageEffect.contactPoint = contactPoint;
            
            damageTarget.characterEffectsManager.ProcessInstantEffect(damageEffect);
        }
    }

    protected virtual void GetBlockingDotValue(CharacterManager damageTarget)
    {
        directionFromAttackToDamageTarget = transform.position - damageTarget.transform.position;
        dotValueFromAttackToDamageTarget = Vector3.Dot(directionFromAttackToDamageTarget, damageTarget.transform.forward);
    }

    protected virtual void DamageTarget(CharacterManager damageTarget)
    {

        if (charactersDamaged.Contains(damageTarget))
            return;

        charactersDamaged.Add(damageTarget);

        TakeDamageEffect damageEffect = Instantiate(WorldCharacterEffectsManager.instance.takeDamageEffect);
        damageEffect.physicalDamage = physicalDamage;
        damageEffect.magicDamage = magicDamage;
        damageEffect.fireDamage = fireDamage;
        damageEffect.eterDamage = eterDamage;
        damageEffect.contactPoint = contactPoint;

        damageTarget.characterEffectsManager.ProcessInstantEffect(damageEffect);
    }
    public virtual void EnableDamageCollider()
    {
        // SE O ATAQUE ANTERIOR FOI INTERROMPIDO ANTES DE FECHAR O COLISOR, A LISTA AINDA TERIA OS ALVOS DELE
        // E ESTE ATAQUE NÃO CONSEGUIRIA ACERTAR NINGUÉM QUE JÁ TIVESSE SIDO ATINGIDO
        charactersDamaged.Clear();
        damageCollider.enabled = true;
    }

    public virtual void DisableDamageCollider()
    {
        damageCollider.enabled = false;
        charactersDamaged.Clear(); // Possibilita causar dano a um mesmo alvo em ataques diferentes, mas não no mesmo ataque
    }
}
