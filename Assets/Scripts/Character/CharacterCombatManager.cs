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
    // ALCANCE GENEROSO COMO NO ELDEN RING; ForceMoveEnemyCharacterToRipostePosition ENCAIXA A POSIÇÃO DEPOIS.
    [SerializeField] float criticalAttackDistanceCheck = 2.5f;
    [SerializeField] float criticalAttackAngle = 75f;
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

        // ÁREA À FRENTE EM VEZ DE UM RAIO FINO: NÃO PRECISA COLAR NO INIMIGO.
        Collider[] colliders = Physics.OverlapSphere(character.transform.position, criticalAttackDistanceCheck,
            WorldUtilityManager.Instance.GetCharacterLayers(), QueryTriggerInteraction.Ignore);

        CharacterManager bestTarget = null;
        float bestDistance = float.MaxValue;
        foreach (Collider collider in colliders)
        {
            CharacterManager target = collider.GetComponentInParent<CharacterManager>();
            if (target == null || target == character || target == bestTarget || target.isDead.Value)
                continue;

            if (!WorldUtilityManager.Instance.CanIDamageThisTarget(character.characterGroup, target.characterGroup))
                continue;

            if (!target.characterNetworkManager.isRipostable.Value)
                continue;

            Vector3 toTarget = target.transform.position - character.transform.position;
            toTarget.y = 0;
            float distance = toTarget.magnitude;
            if (distance > criticalAttackDistanceCheck)
                continue;
            if (distance > 0.01f && Vector3.Angle(character.transform.forward, toTarget) > criticalAttackAngle)
                continue;

            Vector3 directionFromCharacterToTarget = character.transform.position - target.transform.position;
            float targetViewableAngle = Vector3.SignedAngle(directionFromCharacterToTarget, target.transform.forward, Vector3.up);
            if (targetViewableAngle < -60 || targetViewableAngle > 60)
                continue; // TODO: CHECAR BACKSTAB

            // O ALVO TRAVADO TEM PRIORIDADE; SENÃO, O MAIS PRÓXIMO.
            if (target == currentTarget)
            {
                bestTarget = target;
                break;
            }
            if (distance < bestDistance)
            {
                bestDistance = distance;
                bestTarget = target;
            }
        }

        if (bestTarget != null)
            AttemptRiposte(bestTarget);
    }

    public virtual void AttemptRiposte(CharacterManager target)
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

        // DESLIZA ATÉ O ENCAIXE EM VEZ DE TELEPORTAR NUM QUADRO; A ESTOCADA DO Riposte_01 SÓ AVANÇA DEPOIS DISSO.
        const float snapDuration = 0.15f;
        Vector3 attackerStartPosition = enemyCharacter != null ? enemyCharacter.transform.position : Vector3.zero;
        Quaternion victimStartRotation = transform.rotation;

        float timer = 0;
        while (timer < 0.5f)
        {
            if (enemyCharacter == null || !enemyCharacter.IsSpawned || !character.IsSpawned)
                yield break;

            float blend = Mathf.SmoothStep(0, 1, timer / snapDuration);

            // CADA DONO PUBLICA SOMENTE A TRANSFORMAÇÃO DO SEU PERSONAGEM.
            if (character.IsOwner)
            {
                transform.rotation = Quaternion.Slerp(victimStartRotation, Quaternion.LookRotation(-enemyCharacter.transform.forward), blend);
                character.characterNetworkManager.networkRotation.Value = transform.rotation;
            }

            riposteReceiverTransform.localPosition = ripostePosition;
            if (enemyCharacter.IsOwner)
            {
                CharacterController controller = enemyCharacter.characterController;
                bool wasEnabled = controller != null && controller.enabled;
                if (wasEnabled)
                    controller.enabled = false;

                enemyCharacter.transform.position = Vector3.Lerp(attackerStartPosition, riposteReceiverTransform.position, blend);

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
