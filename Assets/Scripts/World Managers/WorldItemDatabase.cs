using UnityEngine;
using System.Collections;
using System.Collections.Generic;
using System.Linq;

public class WorldItemDatabase : MonoBehaviour
{
    public static WorldItemDatabase Instance;

    public WeaponItem unarmedWeapon;

    [Header("Weapons")]
    [SerializeField] List<WeaponItem> weapons = new List<WeaponItem>();

    [Header("Brass Souls")]
    [SerializeField] List<BrassSoulsItem> brassSouls = new List<BrassSoulsItem>();

    // Lista todos itens do jogo
    [Header("Items")]
    private List<Item> items = new List<Item>();
    private void Awake()
    {
        if (Instance == null)
        {
            Instance = this;
        }
        else
        {
            Destroy(gameObject);
        }

        // Adiciona todos os itens de armas à lista de itens
        foreach (var weapon in weapons)
        {
            items.Add(weapon);
        }

        foreach (var item in brassSouls)
        {
            items.Add(item);
        }

        // Assina todos itens adquiridos com um ID único
        for (int i = 0; i < items.Count; i++)
        {
            items[i].itemID = i;
        }
    }

    public WeaponItem GetWeaponByID(int ID)
    {
        return weapons.FirstOrDefault(weapon => weapon.itemID == ID);
    }

    public BrassSoulsItem GetBrassSoulsByID(int ID)
    {
        return brassSouls.FirstOrDefault(item => item.itemID == ID);
    }
}
