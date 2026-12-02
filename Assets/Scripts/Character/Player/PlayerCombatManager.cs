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

        // GESTO DO PARRY NA CAMADA DE CIMA (AS PERNAS SEGUEM NA LOCOMOÇÃO) E EM TODOS OS CLIENTES.
        // A TROCA DE CONTROLLER DA GUARDA NO MESMO CLIQUE PRESERVA ESTE ESTADO (UpdateAnimatorController).
        player.playerAnimatorManager.PlayUpperBodyAnimation("Parry_01");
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

    public override void AttemptRiposte(RaycastHit hit)
    {
        if (!player.IsOwner || player.isPerformingAction || player.isDead.Value || player.playerNetworkManager.currentStamina.Value <= 0)
            return;

        CharacterManager target = hit.collider.GetComponentInParent<CharacterManager>();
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

        Debug.Log("Stamina reduzida: " + staminaDeducted);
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
