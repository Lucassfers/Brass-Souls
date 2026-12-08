using UnityEngine;
using Unity.Netcode;

public class PlayerCombatManager : CharacterCombatManager
{
    PlayerManager player;

    public WeaponItem currentWeaponBeingUsed;

    [Header("Flags")]
    public bool canComboWithMainHandWeapon = false;

    [Header("Parry")]
    [SerializeField] float parryWindowDuration = 0.22f;
    [SerializeField] float parryCooldown = 0.6f;
    private float parryWindowTimer;
    private float parryCooldownTimer;

    protected override void Awake()
    {
        base.Awake();

        player = GetComponent<PlayerManager>();

        if (lockOnTransform == null)
        {
            LockOnTransform targetTransform = GetComponentInChildren<LockOnTransform>(true);
            lockOnTransform = targetTransform != null ? targetTransform.transform : transform;
        }
    }

    private void Update()
    {
        if (!player.IsOwner)
            return;

        parryCooldownTimer = Mathf.Max(0f, parryCooldownTimer - Time.deltaTime);
        if (!player.playerNetworkManager.isParrying.Value)
            return;

        parryWindowTimer = Mathf.Max(0f, parryWindowTimer - Time.deltaTime);
        if (parryWindowTimer <= 0f || player.isDead.Value || player.playerLocomotionManager.isRolling ||
            (player.isPerformingAction && !player.playerNetworkManager.isBlocking.Value))
            CloseParryWindow();
    }

    public bool CanStartParry()
    {
        return parryCooldownTimer <= 0f && !player.playerNetworkManager.isParrying.Value;
    }

    public void StartParryWindow()
    {
        if (!player.IsOwner || !CanStartParry())
            return;

        player.playerNetworkManager.isParrying.Value = true;
        parryWindowTimer = parryWindowDuration;
        parryCooldownTimer = parryCooldown;
        // SEM ANIMAÇÃO AQUI: ERGUER O ESCUDO MOSTRA SÓ A GUARDA. A ANIMAÇÃO DE PARRY SAI EM OnParrySuccess,
        // QUANDO O PARRY ACONTECE DE FATO; GOLPE SÓ DEFENDIDO TOCA Block_* (TakeBlockedDamageEffect).
    }

    private void CloseParryWindow()
    {
        parryWindowTimer = 0f;
        player.playerNetworkManager.isParrying.Value = false;
    }

    public void OnParrySuccess()
    {
        if (!player.IsOwner)
            return;

        CloseParryWindow();
        player.playerAnimatorManager.PlayUpperBodyAnimation("Parry_Land_01");
        // SOM E FAÍSCA DO PARRY TOCAM NO ProcessParryFromServer, EM TODOS OS CLIENTES.
        PlayerCamera.instance?.Shake(transform.position, 0.12f, 0.2f);
    }

    public override void AttemptRiposte(CharacterManager target)
    {
        if (!player.IsOwner || player.isPerformingAction || player.isDead.Value || player.playerNetworkManager.currentStamina.Value <= 0)
            return;

        if (target == null || target == player || target.isDead.Value ||
            !target.characterNetworkManager.isRipostable.Value || target.characterNetworkManager.isBeingCriticallyDamaged.Value ||
            target.characterNetworkManager.isInvulnerable.Value)
            return;

        MeleeWeaponItem riposteWeapon = player.playerInventoryManager.currentRightHandWeapon as MeleeWeaponItem;
        if (riposteWeapon == null || player.playerEquipmentManager.rightWeaponManager == null)
            return;

        MeleeWeaponDamageCollider riposteCollider = player.playerEquipmentManager.rightWeaponManager.meleeDamageCollider;
        if (riposteCollider == null || WorldCharacterEffectsManager.instance.takeCriticalDamageEffect == null)
            return;

        // TODO: CHECAR SE ESTÁ USANDO A ARMA ESQUERDA COM DUAS MÃOS.
        canComboWithMainHandWeapon = false;
        DisableCanDoRollingAttack();
        DisableCanDoBackstepAttack();
        riposteCollider.DisableDamageCollider();
        if (player.playerEquipmentManager.leftWeaponManager != null && player.playerEquipmentManager.leftWeaponManager.meleeDamageCollider != null)
            player.playerEquipmentManager.leftWeaponManager.meleeDamageCollider.DisableDamageCollider();

        player.playerAnimatorManager.PlayTargetActionAnimationInstantly("Riposte_01", true);
        player.playerNetworkManager.isInvulnerable.Value = true;
        player.playerNetworkManager.isAttacking.Value = false;

        TakeCriticalDamageEffect damageEffect = Instantiate(WorldCharacterEffectsManager.instance.takeCriticalDamageEffect);
        damageEffect.physicalDamage = riposteCollider.physicalDamage * riposteWeapon.riposte_Attack_01_Modifier;
        damageEffect.magicDamage = riposteCollider.magicDamage * riposteWeapon.riposte_Attack_01_Modifier;
        damageEffect.fireDamage = riposteCollider.fireDamage * riposteWeapon.riposte_Attack_01_Modifier;
        damageEffect.eterDamage = riposteCollider.eterDamage * riposteWeapon.riposte_Attack_01_Modifier;
        damageEffect.poiseDamage = riposteCollider.poiseDamage * riposteWeapon.riposte_Attack_01_Modifier;

        target.characterNetworkManager.NotifyTheServerOfRiposteServerRpc(target.NetworkObjectId, character.NetworkObjectId,
            "Riposted_01", riposteWeapon.itemID, damageEffect.physicalDamage, damageEffect.magicDamage,
            damageEffect.fireDamage, damageEffect.eterDamage, damageEffect.poiseDamage);
        Destroy(damageEffect);

        if (riposteKickRoutine != null)
            StopCoroutine(riposteKickRoutine);
        riposteKickRoutine = StartCoroutine(StepIntoRiposteKick());
    }

    // O ENCAIXE DE 1,2 M SERVE À ESTOCADA; NO CHUTE A VÍTIMA JÁ ESTÁ CURVADA E O PÉ PARAVA ~0,4 M ANTES DO TRONCO.
    // O JOGADOR AVANÇA ENQUANTO LEVANTA A PERNA (TEMPO NORMALIZADO DO Riposte_01, MEDIDO EM PLAY).
    [Header("Riposte Kick")]
    [SerializeField] float riposteKickAdvance = 0.35f;
    [SerializeField] float riposteKickStepStart = 0.50f;
    [SerializeField] float riposteKickStepEnd = 0.60f;
    private Coroutine riposteKickRoutine;

    private System.Collections.IEnumerator StepIntoRiposteKick()
    {
        Animator animator = player.animator;
        float moved = 0;
        float timeout = 6f;
        bool seen = false;
        while (timeout > 0 && moved < riposteKickAdvance && player.IsOwner && !player.isDead.Value)
        {
            timeout -= Time.deltaTime;
            float normalizedTime = -1;
            for (int layer = 0; layer < animator.layerCount; layer++)
            {
                AnimatorStateInfo state = animator.GetCurrentAnimatorStateInfo(layer);
                if (state.IsName("Riposte_01")) { normalizedTime = state.normalizedTime; break; }
            }

            if (normalizedTime < 0)
            {
                if (seen) break; // SAIU DO RIPOSTE (INTERROMPIDO): NÃO AVANÇA MAIS
                yield return null;
                continue;
            }
            seen = true;

            float target = riposteKickAdvance * Mathf.SmoothStep(0, 1,
                Mathf.InverseLerp(riposteKickStepStart, riposteKickStepEnd, normalizedTime));
            float step = target - moved;
            if (step > 0)
            {
                Vector3 forward = transform.forward;
                forward.y = 0;
                if (player.characterController != null && player.characterController.enabled)
                    player.characterController.Move(forward.normalized * step);
                else
                    transform.position += forward.normalized * step;
                player.playerNetworkManager.networkPostion.Value = transform.position;
                moved = target;
            }
            yield return null;
        }
        riposteKickRoutine = null;
    }

    public void PerformWeaponBasedAction(WeaponItemAction weaponAction, WeaponItem weaponPerformingAction)
    {
        if (player.IsOwner)
        {
            weaponAction.AttemptToPerformAction(player, weaponPerformingAction);

            player.playerNetworkManager.NotifyTheServerOfWeaponActionServerRpc(NetworkManager.Singleton.LocalClientId, weaponAction.actionID, weaponPerformingAction.itemID);
        }

    }

    public virtual void DrainStaminaBasedOnAttack()
    {
        if (!player.IsOwner)
            return;

        if (currentWeaponBeingUsed == null)
            return;

        float staminaDeducted = 0;

        switch (currentAttackType)
        {
            case AttackType.LightAttack01:
                staminaDeducted = currentWeaponBeingUsed.baseStaminaCost * currentWeaponBeingUsed.lightAttackStaminaCostMultiplier;
                break;
            case AttackType.LightAttack02:
                staminaDeducted = currentWeaponBeingUsed.baseStaminaCost * currentWeaponBeingUsed.lightAttackStaminaCostMultiplier;
                break;
            case AttackType.HeavyAttack01:
                staminaDeducted = currentWeaponBeingUsed.baseStaminaCost * currentWeaponBeingUsed.heavyAttackStaminaCostMultiplier;
                break;
            case AttackType.HeavyAttack02:
                staminaDeducted = currentWeaponBeingUsed.baseStaminaCost * currentWeaponBeingUsed.heavyAttackStaminaCostMultiplier;
                break;
            case AttackType.ChargedAttack01:
                staminaDeducted = currentWeaponBeingUsed.baseStaminaCost * currentWeaponBeingUsed.chargedAttackStaminaCostMultiplier;
                break;
            case AttackType.ChargedAttack02:
                staminaDeducted = currentWeaponBeingUsed.baseStaminaCost * currentWeaponBeingUsed.chargedAttackStaminaCostMultiplier;
                break;
            case AttackType.RunningAttack01:
                staminaDeducted = currentWeaponBeingUsed.baseStaminaCost * currentWeaponBeingUsed.runningAttackStaminaCostMultiplier;
                break;
            case AttackType.RollingAttack01:
                staminaDeducted = currentWeaponBeingUsed.baseStaminaCost * currentWeaponBeingUsed.rollingAttackStaminaCostMultiplier;
                break;
            case AttackType.BackstepAttack01:
                staminaDeducted = currentWeaponBeingUsed.baseStaminaCost * currentWeaponBeingUsed.backstepAttackStaminaCostMultiplier;
                break;

            default:
                break;
        }

        player.playerNetworkManager.currentStamina.Value -= Mathf.RoundToInt(staminaDeducted);
    }

    public override void SetTarget(CharacterManager newTarget)
    {
        base.SetTarget(newTarget);

        if (player.IsOwner)
        {
            PlayerCamera.instance.SetLockCameraHeight();
        }
    }

    public WeaponItem SelectWeaponForBrassSouls()
    {
        WeaponItem selectedWeapon = player.playerInventoryManager.currentLeftHandWeapon;
        player.playerNetworkManager.SetCharacterActionHand(false);
        return selectedWeapon;
    }
}
