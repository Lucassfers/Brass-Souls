using UnityEngine;

public class AIOrcSoundFXManager : CharacterSoundFXManager
{
    [Header("Ax Whooshes")]
    public AudioClip[] axWhooshes;

    [Header("Ax Impacts")]
    public AudioClip[] axImpacts;

    [Header("Ax Impacts on Ground")]
    public AudioClip[] axImpactsOnGround;

    public virtual void PlayAxImpactSoundFX()
    {
        if (axImpacts.Length > 0)
            PlaySoundFX(WorldSoundFXManager.instance.ChooseRandomSFXFromArray(axImpacts));
    }

    public virtual void PlayAxImpactOnGroundSoundFX()
    {
        if (axImpactsOnGround.Length > 0)
            PlaySoundFX(WorldSoundFXManager.instance.ChooseRandomSFXFromArray(axImpactsOnGround));
    }

}
