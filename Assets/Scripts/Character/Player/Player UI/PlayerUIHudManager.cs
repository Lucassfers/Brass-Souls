using UnityEngine;
using UnityEngine.UI;
using BrassSouls.UI;
using Unity.Netcode;

public class PlayerUIHudManager : MonoBehaviour
{
    [Header("STAT BARS")]
    [SerializeField] UI_StatBar healthBar;
    [SerializeField] UI_StatBar staminaBar;
    [SerializeField] Slider manaBar;

    [Header("QUICK SLOTS")]
    [SerializeField] Image rightWeaponQuickSlotIcon;
    [SerializeField] Image leftWeaponQuickSlotIcon;

    [Header("Boss Health Bar")]
    public Transform bossHealthBarParent;
    public GameObject bossHealthBarObject;

    [Header("QUICK SLOT PRESENTATION")]
    [SerializeField] BrassQuickSlotView rightWeaponSlot;
    [SerializeField] BrassQuickSlotView leftWeaponSlot;
    [SerializeField] BrassQuickSlotView[] spellSlots;
    [SerializeField] BrassQuickSlotView itemSlot;
    [SerializeField] WeaponItem unarmedWeapon;

    public void RefreshHUD()
    {
        healthBar.gameObject.SetActive(false);
        healthBar.gameObject.SetActive(true);
        staminaBar.gameObject.SetActive(false);
        staminaBar.gameObject.SetActive(true);
    }

    public void SetNewHealthValue(int oldValue, int newValue)
    {
        healthBar.SetStat(newValue);
    }

    public void SetMaxHealthValue(int maxHealth)
    {
        healthBar.SetMaxStat(maxHealth);
    }

    public void SetNewStaminaValue(float oldValue, float newValue)
    {
        staminaBar.SetStat(Mathf.RoundToInt(newValue));
    }

    public void SetMaxStaminaValue(int maxStamina)
    {
        staminaBar.SetMaxStat(maxStamina);
    }

    // Optional presentation API for a future resource. No subscriptions or gameplay values are invented here.
    public void SetMaxManaValue(int maxMana)
    {
        if (!manaBar) return;
        // Bind while hidden, before Awake would initialize a legacy UI_StatBar component.
        manaBar.maxValue = Mathf.Max(0, maxMana);
        manaBar.value = manaBar.maxValue;
        var layout = manaBar.GetComponent<BrassBarLayout>();
        if (layout) layout.Refresh();
    }

    public void SetNewManaValue(float oldValue, float newValue)
    {
        if (manaBar) manaBar.value = Mathf.RoundToInt(newValue);
    }

    public void SetManaBarVisible(bool visible)
    {
        if (manaBar) manaBar.gameObject.SetActive(visible);
    }

    public void SetRightWeaponQuickSlotIcon(int weaponID)
    {
        SetWeaponIcon(weaponID, rightWeaponQuickSlotIcon, rightWeaponSlot, true);
    }

    public void SetLeftWeaponQuickSlotIcon(int weaponID)
    {
        SetWeaponIcon(weaponID, leftWeaponQuickSlotIcon, leftWeaponSlot, false);
    }

    // Keep the original network callbacks and Image references. The view adds states around them.
    void SetWeaponIcon(int weaponID, Image icon, BrassQuickSlotView view, bool rightHand)
    {
        var database = WorldItemDatabase.Instance;
        WeaponItem weapon = database ? database.GetWeaponByID(weaponID) : null;
        // The title-scene database can be gone while the persistent player still owns its equipped item.
        // Read only this client's inventory; remote players must never drive the local HUD.
        if (!weapon)
        {
            var net = NetworkManager.Singleton;
            var owner = net && net.IsListening && net.LocalClient != null ? net.LocalClient.PlayerObject : null;
            var inventory = owner ? owner.GetComponent<PlayerInventoryManager>() : null;
            var equippedItem = inventory ? (rightHand ? inventory.currentRightHandWeapon : inventory.currentLeftHandWeapon) : null;
            if (equippedItem && equippedItem.itemID == weaponID) weapon = equippedItem;
        }
        var empty = unarmedWeapon ? unarmedWeapon : database ? database.unarmedWeapon : null;
        bool equipped = weapon && (!empty || weapon.itemID != empty.itemID);
        Sprite sprite = equipped ? weapon.itemIcon : null;
        if (icon)
        {
            icon.sprite = sprite;
            icon.enabled = sprite != null;
            icon.gameObject.SetActive(true);
            icon.preserveAspect = true;
        }
        if (view) view.SetItem(sprite, equipped);
    }

    public void SetSelectedWeapon(bool rightHand)
    {
        if (rightWeaponSlot) rightWeaponSlot.SetSelected(rightHand);
        if (leftWeaponSlot) leftWeaponSlot.SetSelected(!rightHand);
    }

    public void SetWeaponCycle(bool rightHand, int index, int count)
    {
        var view = rightHand ? rightWeaponSlot : leftWeaponSlot;
        if (view) view.SetCycle(index, count);
    }

    // The project has no spell inventory yet. These entry points accept its future data without coupling it to the skin.
    public void SetSpellQuickSlotIcon(int index, Sprite sprite)
    {
        if (spellSlots == null || index < 0 || index >= spellSlots.Length || !spellSlots[index]) return;
        spellSlots[index].SetItem(sprite, sprite != null);
    }

    public void SetSelectedSpellSlot(int index)
    {
        if (spellSlots == null) return;
        for (int i = 0; i < spellSlots.Length; i++)
            if (spellSlots[i]) spellSlots[i].SetSelected(i == index);
    }

    public void SetItemQuickSlotIcon(Sprite sprite)
    {
        if (itemSlot) itemSlot.SetItem(sprite, sprite != null);
    }
}
