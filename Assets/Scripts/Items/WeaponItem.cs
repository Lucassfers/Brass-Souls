using UnityEngine;
using System.Collections;
using System.Collections.Generic;



public class WeaponItem : Item
{

    [Header("Weapon Class")]
    public WeaponClass weaponClass;

    [Header("Animations")]
    public AnimatorOverrideController weaponAnimator;

    [Header("Model Instantiation")]
    public WeaponModelType weaponModelType;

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
    public float riposte_Attack_01_Modifier = 3.3f;
    public float light_Attack_01_Modifier = 1f; // aumento do dano
    public float light_Attack_02_Modifier = 1.2f; // aumento do dano
    public float heavy_Attack_01_Modifier = 1.4f; // aumento do dano
    public float heavy_Attack_02_Modifier = 1.6f; // aumento do dano
    public float charge_Attack_01_Modifier = 2.0f; // aumento do dano
    public float charge_Attack_02_Modifier = 2.2f; // aumento do dano
    public float running_Attack_01_Modifier = 1.1f;
    public float rolling_Attack_01_Modifier = 1.1f;
    public float backstep_Attack_01_Modifier = 1.1f;

    [Header("Stamina Costs")]
    public int baseStaminaCost = 20;
    public float lightAttackStaminaCostMultiplier = 1f;
    public float heavyAttackStaminaCostMultiplier = 1.3f;
    public float chargedAttackStaminaCostMultiplier = 1.5f;
    public float runningAttackStaminaCostMultiplier = 1.1f;
    public float rollingAttackStaminaCostMultiplier = 1f;
    public float backstepAttackStaminaCostMultiplier = 1f;

    [Header("Weapon Blocking Absorption")]
    public float physicalBaseDamageAbsorption = 50;
    public float magicBaseDamageAbsorption = 50;
    public float fireBaseDamageAbsorption = 50;
    public float eterBaseDamageAbsorption = 50;
    public float lightningBaseDamageAbsorption = 50;
    public float stability = 50; // Reduz a quantidade de stamina perdida ao bloquear 

    [Header("Actions")]
    public WeaponItemAction oh_M1_Action; // ONE HAND, MOUSE 1
    public WeaponItemAction oh_M1Heavy_Action;
    public WeaponItemAction oh_M2_Action; // ONE HAND, MOUSE 2
    public BrassSoulsItem BrassSoulsAction; // ONE HAND, MOUSE 2

    [Header("Sword Swing Sounds")]
    public AudioClip[] swordSwingSounds;
}
