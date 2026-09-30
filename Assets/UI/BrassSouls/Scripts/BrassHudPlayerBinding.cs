using Unity.Netcode;
using UnityEngine;

namespace BrassSouls.UI
{
    /// <summary>Attach the persistent HUD to this client's player, including after reconnects.</summary>
    public sealed class BrassHudPlayerBinding : MonoBehaviour
    {
        public PlayerUIHudManager hud;
        public BrassDeathPresentation death;
        PlayerManager player;
        PlayerNetworkManager source;
        int rightIndex = int.MinValue, leftIndex = int.MinValue;

        void LateUpdate()
        {
            NetworkManager net = NetworkManager.Singleton;
            NetworkObject local = net && net.IsListening && net.LocalClient != null ? net.LocalClient.PlayerObject : null;
            PlayerManager next = local ? local.GetComponent<PlayerManager>() : null;
            if (next != player)
            {
                Unbind();
                if (next && next.IsOwner && next.IsSpawned) Bind(next);
            }
            if (!player || !hud) return;
            var inventory = player.playerInventoryManager;
            if (!inventory) return;
            if (rightIndex != inventory.rightHandWeaponIndex || leftIndex != inventory.leftHandWeaponIndex)
            {
                rightIndex = inventory.rightHandWeaponIndex;
                leftIndex = inventory.leftHandWeaponIndex;
                hud.SetWeaponCycle(true, rightIndex, inventory.weaponInRightHandSlots == null ? 0 : inventory.weaponInRightHandSlots.Length);
                hud.SetWeaponCycle(false, leftIndex, inventory.weaponInLeftHandSlots == null ? 0 : inventory.weaponInLeftHandSlots.Length);
            }
        }

        void Bind(PlayerManager owner)
        {
            player = owner;
            source = owner.playerNetworkManager;
            if (!source || !hud) return;
            source.isUsingRightHand.OnValueChanged += RightHand;
            source.isUsingLeftHand.OnValueChanged += LeftHand;
            player.isDead.OnValueChanged += DeathChanged;
            // Initial values do not always raise OnValueChanged when a client joins.
            hud.SetRightWeaponQuickSlotIcon(source.currentRightHandWeaponID.Value);
            hud.SetLeftWeaponQuickSlotIcon(source.currentLeftHandWeaponID.Value);
            hud.SetSelectedWeapon(!source.isUsingLeftHand.Value);
            if (source.maxHealth.Value > 0) hud.SetMaxHealthValue(source.maxHealth.Value);
            if (source.maxStamina.Value > 0) hud.SetMaxStaminaValue(source.maxStamina.Value);
            hud.SetNewHealthValue(0, source.currentHealth.Value);
            hud.SetNewStaminaValue(0, source.currentStamina.Value);
        }

        void RightHand(bool before, bool now) { if (now && hud) hud.SetSelectedWeapon(true); }
        void LeftHand(bool before, bool now) { if (now && hud) hud.SetSelectedWeapon(false); }
        void DeathChanged(bool before, bool now) { if (!now && death) death.Hide(); }
        void OnDisable() => Unbind();
        void Unbind()
        {
            if (source)
            {
                source.isUsingRightHand.OnValueChanged -= RightHand;
                source.isUsingLeftHand.OnValueChanged -= LeftHand;
            }
            if (player) player.isDead.OnValueChanged -= DeathChanged;
            if (death) death.Hide();
            source = null;
            player = null;
            rightIndex = leftIndex = int.MinValue;
        }
    }
}
