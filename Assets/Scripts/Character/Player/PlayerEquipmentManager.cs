using UnityEngine;
using System.Collections;
using System.Collections.Generic;

public class PlayerEquipmentManager : CharacterEquipmentManager
{
    PlayerManager player;
    public WeaponModelInstantiationSlot rightHandSlot;
    public WeaponModelInstantiationSlot leftHandWeaponSlot;
    public WeaponModelInstantiationSlot leftHandShieldSlot;

    [SerializeField] WeaponManager rightWeaponManager;
    [SerializeField] WeaponManager leftWeaponManager;


    public GameObject rightHandWeaponModel;
    public GameObject leftHandWeaponModel;

    protected override void Awake()
    {
        base.Awake();
        player = GetComponent<PlayerManager>();
        InitializeWeaponSlots();
    }
    protected override void Start()
    {
        base.Start();
        LoadWeaponsOnBothHands();
    }

    private void InitializeWeaponSlots()
    {
        WeaponModelInstantiationSlot[] weaponSlots = GetComponentsInChildren<WeaponModelInstantiationSlot>();

        foreach (var weaponSlot in weaponSlots)
        {
            if (weaponSlot.weaponSlot == WeaponModelSlot.RightHand)
            {
                rightHandSlot = weaponSlot;
            }
            else if (weaponSlot.weaponSlot == WeaponModelSlot.LeftHandWeaponSlot)
            {
                leftHandWeaponSlot = weaponSlot;
            }
            else if (weaponSlot.weaponSlot == WeaponModelSlot.LeftHandShieldSlot)
            {
                leftHandShieldSlot = weaponSlot;
            }
        }
    }

    public void LoadWeaponsOnBothHands()
    {
        LoadRightWeapon();
        LoadLeftWeapon();
    }

    public void LoadRightWeapon()
    {
        rightHandSlot.UnloadWeapon();
        rightHandWeaponModel = null;
        rightWeaponManager = null;

        WeaponItem weapon = player.playerInventoryManager.currentRightHandWeapon;
        if (weapon == null || weapon.weaponModel == null)
            return;

        rightHandWeaponModel = Instantiate(weapon.weaponModel);
        rightHandSlot.LoadWeapon(rightHandWeaponModel);
        rightWeaponManager = rightHandWeaponModel.GetComponent<WeaponManager>();
        rightWeaponManager.SetWeaponDamage(player, weapon);
        player.playerAnimatorManager.UpdateAnimatorController(player.playerInventoryManager.currentRightHandWeapon.weaponAnimator);
    }

    public void SwitchRightWeapon()
    {
        if (!player.IsOwner)
            return;

        WeaponItem selectedWeapon = GetNextWeapon(
            player.playerInventoryManager.weaponInRightHandSlots,
            ref player.playerInventoryManager.rightHandWeaponIndex);

        player.playerAnimatorManager.PlayTargetActionAnimation("Upperbody Override.Swap_Right_Weapon_01", false, false, true, true);
        player.playerNetworkManager.currentRightHandWeaponID.Value = selectedWeapon.itemID;
    }


    public void LoadLeftWeapon()
    {
        leftHandWeaponSlot.UnloadWeapon();
        leftHandWeaponModel = null;
        leftWeaponManager = null;

        WeaponItem weapon = player.playerInventoryManager.currentLeftHandWeapon;
        if (weapon == null || weapon.weaponModel == null)
            return;

        leftHandWeaponModel = Instantiate(weapon.weaponModel);
        leftHandWeaponSlot.LoadWeapon(leftHandWeaponModel);
        leftWeaponManager = leftHandWeaponModel.GetComponent<WeaponManager>();
        leftWeaponManager.SetWeaponDamage(player, weapon);
    }

    public void SwitchLeftWeapon()
    {
        if (!player.IsOwner)
            return;

        WeaponItem selectedWeapon = GetNextWeapon(
            player.playerInventoryManager.weaponInLeftHandSlots,
            ref player.playerInventoryManager.leftHandWeaponIndex);

        player.playerAnimatorManager.PlayTargetActionAnimation("Upperbody Override.Swap_Left_Weapon_01", false, false, true, true);
        player.playerNetworkManager.currentLeftHandWeaponID.Value = selectedWeapon.itemID;
    }

    private WeaponItem GetNextWeapon(WeaponItem[] weaponSlots, ref int weaponIndex)
    {
        WeaponItem unarmedWeapon = WorldItemDatabase.Instance.unarmedWeapon;

        // Empty slots are skipped. After the last weapon, unequip before restarting.
        if (weaponSlots != null)
        {
            for (int i = Mathf.Max(0, weaponIndex + 1); i < weaponSlots.Length; i++)
            {
                WeaponItem weapon = weaponSlots[i];
                if (weapon == null || weapon.itemID == unarmedWeapon.itemID)
                    continue;

                weaponIndex = i;
                return weapon;
            }
        }

        weaponIndex = -1;
        return unarmedWeapon;
    }

    public void OpenDamageCollider()
    {
        if (player.playerNetworkManager.isUsingRightHand.Value)
        {
            rightWeaponManager.meleeDamageCollider.EnableDamageCollider();
            player.characterSoundFXManager.PlaySoundFX(WorldSoundFXManager.instance.ChooseRandomSFXFromArray(player.playerInventoryManager.currentRightHandWeapon.swordSwingSounds));
        }
        else if (player.playerNetworkManager.isUsingLeftHand.Value)
        {
            leftWeaponManager.meleeDamageCollider.EnableDamageCollider();
            player.characterSoundFXManager.PlaySoundFX(WorldSoundFXManager.instance.ChooseRandomSFXFromArray(player.playerInventoryManager.currentLeftHandWeapon.swordSwingSounds));
        }
    }

    public void CloseDamageCollider()
    {
        if (player.playerNetworkManager.isUsingRightHand.Value)
        {
            rightWeaponManager.meleeDamageCollider.DisableDamageCollider();
        }
        else if (player.playerNetworkManager.isUsingLeftHand.Value)
        {
            leftWeaponManager.meleeDamageCollider.DisableDamageCollider();

        }
    }
}
