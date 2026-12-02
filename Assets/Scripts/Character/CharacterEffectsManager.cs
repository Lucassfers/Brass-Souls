using UnityEngine;
using System.Collections;
using System.Collections.Generic;

public class CharacterEffectsManager : MonoBehaviour
{
    CharacterManager character;

    [Header("VFX")]
    [SerializeField] GameObject bloodSplatterVFX;
    [SerializeField] GameObject criticalBloodSplatterVFX;

    protected virtual void Awake()
    {
        character = GetComponent<CharacterManager>();
    }

    public virtual void ProcessInstantEffect(InstantCharacterEffect effect)
    {
        effect.ProcessEffect(character);
    }

    public void PlayBloodSplatterVFX(Vector3 contactPoint)
    {
        if (bloodSplatterVFX != null)
        {
            GameObject bloodSplatter = Instantiate(bloodSplatterVFX, contactPoint, Quaternion.identity);
        }
        else
        {
            GameObject bloodSplatter = Instantiate(WorldCharacterEffectsManager.instance.bloodSplatterVFX, contactPoint, Quaternion.identity);
        }

        PlayOneShotVFX(WorldCharacterEffectsManager.instance.hitImpactVFX, contactPoint);
    }

    public void PlayDeathVFX()
    {
        Transform ponto = character.characterCombatManager.lockOnTransform;
        PlayOneShotVFX(WorldCharacterEffectsManager.instance.deathVFX, ponto != null ? ponto.position : transform.position + Vector3.up);
    }

    public static void PlayOneShotVFX(GameObject prefab, Vector3 position)
    {
        if (prefab != null)
            Destroy(Instantiate(prefab, position, Quaternion.identity), 6f);
    }

    public void PlayBlockSparksVFX(Vector3 contactPoint)
    {
        GameObject effect = WorldCharacterEffectsManager.instance.blockSparksVFX;
        if (effect != null)
        {
            GameObject sparks = Instantiate(effect, contactPoint, Quaternion.identity);
            Destroy(sparks, 3f);
        }
    }

    public void PlayCriticalBloodSplatterVFX(Vector3 position)
    {
        GameObject effect = criticalBloodSplatterVFX != null ? criticalBloodSplatterVFX :
            WorldCharacterEffectsManager.instance.criticalBloodSplatterVFX;
        if (effect != null)
            Instantiate(effect, position, Quaternion.identity);
    }
}
