using UnityEngine;
using System.Collections;
using System.Collections.Generic;

public class WorldCharacterEffectsManager : MonoBehaviour
{
    public static WorldCharacterEffectsManager instance;

    [Header("Damage")]
    public TakeDamageEffect takeDamageEffect;
    public TakeBlockedDamageEffect takeBlockedDamageEffect;
    public TakeCriticalDamageEffect takeCriticalDamageEffect;

    [SerializeField] List<InstantCharacterEffect> instantEffects;

    [Header("VFX")]
    public GameObject bloodSplatterVFX;
    public GameObject criticalBloodSplatterVFX;
    public GameObject blockSparksVFX;
    public GameObject hitImpactVFX;      // CLARÃO DO GOLPE, JUNTO DO SANGUE
    public float hitImpactScale = 0.5f;  // O CFXR VEM GRANDE DEMAIS PARA UM GOLPE COMUM
    public GameObject deathVFX;          // ALMA ESCAPANDO QUANDO UM INIMIGO MORRE
    public GameObject heavyGroundHitVFX; // ONDA DE CHOQUE NO GOLPE NO CHÃO DO BOSS
    public float heavyGroundHitScale = 1.5f;
    public GameObject parryVFX;          // FAÍSCA DO PARRY ENTRE O ESCUDO E O ATACANTE
    public float parryVFXScale = 1f;
    public GameObject parryTellVFX;      // BRILHO NA LÂMINA AVISANDO QUE O GOLPE PODE SER APARADO
    public float parryTellScale = 1f;
    public Material weaponTrailMaterial;
    public Color weaponTrailColor = new Color(1f, 0.97f, 0.9f, 1f);

    private void Awake()
    {
        if (instance == null)
        {
            instance = this;
            // FICA NA CENA DO MENU: SEM ISSO ERA DESTRUÍDO AO CARREGAR O MUNDO (IGUAL AOS OUTROS World*Manager)
            DontDestroyOnLoad(gameObject);
        }
        else
        {
            Destroy(gameObject);
        }

        GenerateEffectIDs();
    }

    private void GenerateEffectIDs()
    {
        if (instantEffects == null)
            instantEffects = new List<InstantCharacterEffect>();

        // PRESERVA OS IDS EXISTENTES E REGISTRA O NOVO EFEITO AO FINAL.
        if (takeCriticalDamageEffect != null && !instantEffects.Contains(takeCriticalDamageEffect))
            instantEffects.Add(takeCriticalDamageEffect);

        for (int i = 0; i < instantEffects.Count; i++)
        {
            instantEffects[i].instantEffectID = i;
        }
    }
}
