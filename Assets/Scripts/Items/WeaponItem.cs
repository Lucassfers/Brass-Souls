using UnityEngine;
using System.Collections;
using System.Collections.Generic;



public class WeaponItem : Item
{
    [Header("Weapon Model")]
    public GameObject weaponModel;

    [Header("Weapon Requirements")]
    public int strengthREQ = 0;
    public int dexREQ = 0;
    public int intREQ = 0;
    public int faithREQ = 0;

    [Header("Weapon Base Damage")]
    public int physicalDamage = 0;
    [UnityEngine.Serialization.FormerlySerializedAs("magicalDamage")]
    public int magicDamage = 0;
    public int fireDamage = 0;
    public int lightningDamage = 0;
    public int eterDamage = 0;


    [Header("Weapon Base Poise Damage")]
    public float poiseDamage = 10;

    [Header("Attack Modifiers")]
    public float light_Attack_01_Modifier = 1f; // aumento do dano
    public float light_Attack_02_Modifier = 1.2f; // aumento do dano
    public float heavy_Attack_01_Modifier = 1.4f; // aumento do dano
    public float heavy_Attack_02_Modifier = 1.6f; // aumento do dano
    public float charge_Attack_01_Modifier = 2.0f; // aumento do dano
    public float charge_Attack_02_Modifier = 2.2f; // aumento do dano

    [Header("Stamina Costs")]
    public int baseStaminaCost = 20;
    public float lightAttackStaminaCostMultiplier = 1f;

    [Header("Actions")]
    public WeaponItemAction oh_M1_Action; // ONE HAND, MOUSE 1
    public WeaponItemAction oh_M1Heavy_Action; 

    [Header("Sword Swing Sounds")]
    public AudioClip[] swordSwingSounds;
}
