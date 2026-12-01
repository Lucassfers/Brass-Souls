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
    }

    public void PlayCriticalBloodSplatterVFX(Vector3 position)
    {
        GameObject effect = criticalBloodSplatterVFX != null ? criticalBloodSplatterVFX :
            WorldCharacterEffectsManager.instance.criticalBloodSplatterVFX;
        if (effect != null)
            Instantiate(effect, position, Quaternion.identity);
    }
}
