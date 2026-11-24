using UnityEngine;
using Unity.Netcode;

public class CharacterCombatManager : NetworkBehaviour
{
    protected CharacterManager character;

    [Header("Last Attack Animation Performed")]
    public string lastAttackAnimationPerformed;

    [Header("Attack Target")]
    public CharacterManager currentTarget;

    [Header("Attack Type")]
    public AttackType currentAttackType;

    [Header("Lock On Transform")]
    public Transform lockOnTransform;
    [Header("Attack Flags")]
    public bool canPerformRollingAttack = false;
    public bool canPerformBackstepAttack = false;
    public bool canBlock = true;

    // NOVO - POISE (2026-11-16): antes nao existia; todo golpe atordoava (ver TakeDamageEffect).
    // shortcut: conta golpes, nao dano de poise (WeaponItem.poiseDamage nao chega ao TakeDamageEffect);
    // trocar por dano de poise quando ele for ligado na arma.
    [Header("Poise")]
    public int hitsToStagger = 1;                 // 1 = todo golpe atordoa (comportamento antigo)
    [SerializeField] float staggerResetTime = 5f; // sem apanhar por esse tempo, a contagem zera
    int hitsTaken;
    float lastHitTime;

    // NOVO - POISE (2026-11-16): retorna true quando este golpe deve atordoar o personagem.
    public bool TryBreakPoise()
    {
        if (Time.time - lastHitTime > staggerResetTime)
            hitsTaken = 0;

        lastHitTime = Time.time;

        if (++hitsTaken < hitsToStagger)
            return false;

        hitsTaken = 0;
        return true;
    }

    protected virtual void Awake()
    {
        character = GetComponent<CharacterManager>();
    }

    public virtual void SetTarget(CharacterManager newTarget)
    {
        if (character.IsOwner)
        {
            if (newTarget != null)
            {
                currentTarget = newTarget;
                character.characterNetworkManager.currentTargetNetworkObjectID.Value = newTarget.GetComponent<NetworkObject>().NetworkObjectId;
            }
            else
            {
                currentTarget = null;

            }
        }
    }

    public void EnableIsInvulnerable()
    {
        if (character.IsOwner)
            character.characterNetworkManager.isInvulnerable.Value = true;
    }

    public void DisableIsInvulnerable()
    {
        if (character.IsOwner)
            character.characterNetworkManager.isInvulnerable.Value = false;
    }

      public void EnableCanDoRollingAttack()
    {
            canPerformRollingAttack = true;
    }

      public void DisableCanDoRollingAttack()
    {
            canPerformRollingAttack = false;
    }

          public void EnableCanDoBackstepAttack()
    {
            canPerformBackstepAttack = true;
    }

      public void DisableCanDoBackstepAttack()
    {
            canPerformBackstepAttack = false;
    }
}
