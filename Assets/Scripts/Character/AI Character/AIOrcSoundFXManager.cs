using UnityEngine;

public class AIOrcSoundFXManager : CharacterSoundFXManager
{
    [Header("Ax Whooshes")]
    public AudioClip[] axWhooshes;

    [Header("Ax Impacts")]
    public AudioClip[] axImpacts;

    [Header("Ax Impacts on Ground")]
    public AudioClip[] axImpactsOnGround;

    [Header("Shout")]
    public AudioClip shoutSFX;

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

    // Chamado por Animation Event no clipe Orc_Warrior_Shout (troca de fase), no frame em que o orc projeta o grito.
    // Sem variar o pitch: o grito toca uma vez por luta e a duração precisa casar com a animação.
    public virtual void PlayShoutSoundFX()
    {
        if (shoutSFX != null)
            PlaySoundFX(shoutSFX, 1f, false);
    }

}
