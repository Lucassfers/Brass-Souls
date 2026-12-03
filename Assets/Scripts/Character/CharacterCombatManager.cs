using System.Collections;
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

    [Header("Previous Poise Damage Taken")]
    public float previousPoiseDamageTaken;

    [Header("Critical Attack")]
    [SerializeField] float criticalAttackDistanceCheck = 0.7f;
    public int pendingCriticalDamage;
    private Transform riposteReceiverTransform;

    protected virtual void Awake()
    {
        character = GetComponent<CharacterManager>();
    }

    public virtual void AttemptCriticalAttack()
    {
        if (!character.IsOwner || character.isPerformingAction || character.isDead.Value ||
            character.characterNetworkManager.currentStamina.Value <= 0 || lockOnTransform == null)
            return;

        RaycastHit[] hits = Physics.RaycastAll(lockOnTransform.position,
            character.transform.TransformDirection(Vector3.forward), criticalAttackDistanceCheck,
            WorldUtilityManager.Instance.GetCharacterLayers());

        foreach (RaycastHit hit in hits)
        {
            CharacterManager target = hit.collider.GetComponentInParent<CharacterManager>();
            if (target == null || target == character || target.isDead.Value)
                continue;

            if (!WorldUtilityManager.Instance.CanIDamageThisTarget(character.characterGroup, target.characterGroup))
                continue;

            Vector3 directionFromCharacterToTarget = character.transform.position - target.transform.position;
            float targetViewableAngle = Vector3.SignedAngle(directionFromCharacterToTarget, target.transform.forward, Vector3.up);

            if (target.characterNetworkManager.isRipostable.Value && targetViewableAngle >= -60 && targetViewableAngle <= 60)
            {
                AttemptRiposte(hit);
                return;
            }

            // TODO: CHECAR BACKSTAB
        }
    }

    public virtual void AttemptRiposte(RaycastHit hit)
    {
    }

    public void EnableIsRipostable()
    {
        if (character.IsOwner)
            character.characterNetworkManager.isRipostable.Value = true;
    }

    public virtual void ApplyCriticalDamage()
    {
        character.characterEffectsManager.PlayCriticalBloodSplatterVFX(lockOnTransform != null ? lockOnTransform.position : transform.position);
        character.characterSoundFXManager.PlayCriticalStrikeSoundFX();
        // tranco da cravada: sem ele o crítico só tinha sangue e som, sem peso
        PlayerCamera.instance?.Shake(transform.position, 0.3f, 0.3f);

        if (character.IsOwner)
        {
            int damage = pendingCriticalDamage;
            pendingCriticalDamage = 0;
            character.characterNetworkManager.currentHealth.Value -= damage;
        }
    }

    public IEnumerator ForceMoveEnemyCharacterToRipostePosition(CharacterManager enemyCharacter, Vector3 ripostePosition)
    {
        if (riposteReceiverTransform == null)
        {
            riposteReceiverTransform = new GameObject("Riposte Transform").transform;
            riposteReceiverTransform.SetParent(transform, false);
            riposteReceiverTransform.localPosition = Vector3.zero;
        }

        float timer = 0;
        while (timer < 0.5f)
        {
            if (enemyCharacter == null || !enemyCharacter.IsSpawned || !character.IsSpawned)
                yield break;

            // CADA DONO PUBLICA SOMENTE A TRANSFORMAÇÃO DO SEU PERSONAGEM.
            if (character.IsOwner)
            {
                transform.rotation = Quaternion.LookRotation(-enemyCharacter.transform.forward);
                character.characterNetworkManager.networkRotation.Value = transform.rotation;
            }

            riposteReceiverTransform.localPosition = ripostePosition;
            if (enemyCharacter.IsOwner)
            {
                CharacterController controller = enemyCharacter.characterController;
                bool wasEnabled = controller != null && controller.enabled;
                if (wasEnabled)
                    controller.enabled = false;

                enemyCharacter.transform.position = riposteReceiverTransform.position;

                if (wasEnabled)
                    controller.enabled = true;

                enemyCharacter.characterNetworkManager.networkPostion.Value = enemyCharacter.transform.position;
            }

            timer += Time.deltaTime;
            yield return null;
        }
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
