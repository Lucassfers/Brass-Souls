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

        // NOVO - TREMOR DE IMPACTO (2026-11-16): antes o impacto no chao so tocava o som.
        if (PlayerCamera.instance != null)
            PlayerCamera.instance.Shake(transform.position, 0.12f, 0.25f);
    }

    // Chamado por Animation Event no clipe Orc_Warrior_Shout (troca de fase), no frame em que o orc projeta o grito.
    // Sem variar o pitch: o grito toca uma vez por luta e a duração precisa casar com a animação.
    public virtual void PlayShoutSoundFX()
    {
        if (shoutSFX != null)
            PlaySoundFX(shoutSFX, 1f, false);

        // NOVO - GAME FEEL (2026-11-16): antes o grito da troca de fase so tocava o som.
        if (PlayerCamera.instance != null)
            PlayerCamera.instance.Shake(transform.position, 0.2f, 1f);
    }

    // NOVO - GAME FEEL (2026-11-16): passo pesado; antes o orc andava sem som (footSteps vazio no prefab) e sem tremor.
    public override void PlayFootStepSoundFX(Collider chao = null)
    {
        base.PlayFootStepSoundFX(chao);

        if (PlayerCamera.instance != null)
            PlayerCamera.instance.Shake(transform.position, 0.05f, 0.15f);
    }

}
