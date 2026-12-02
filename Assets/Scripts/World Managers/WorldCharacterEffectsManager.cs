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
    public GameObject deathVFX;          // ALMA ESCAPANDO QUANDO UM INIMIGO MORRE
    public GameObject heavyGroundHitVFX; // POEIRA EXTRA NO GOLPE NO CHÃO DO BOSS
    public Material weaponTrailMaterial;
    public Color weaponTrailColor = new Color(1f, 0.97f, 0.9f, 0.85f);

    private void Awake()
    {
        if (instance == null)
        {
            instance = this;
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
