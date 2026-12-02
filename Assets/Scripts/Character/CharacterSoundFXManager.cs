using UnityEngine;

public class CharacterSoundFXManager : MonoBehaviour
{
    private AudioSource audioSource;

    [Header("Damage Grunts")]
    [SerializeField] protected AudioClip[] damageGrunts;
    
    [Header("Attack Grunts")]
    [SerializeField] protected AudioClip[] attackGrunts;

    [Header("FootSteps")]
    [SerializeField] protected AudioClip[] footSteps;
    //public AudioClip[] footStepsDirt;
    //public AudioClip[] footStepsStone;

    protected virtual void Awake()
    {
        audioSource = GetComponent<AudioSource>();
    }

    public void PlaySoundFX(AudioClip soundFX, float volume = 1f, bool randomizePitch = true, float pitchRandom = 0.1f)
    {
        if (soundFX == null) return;
        // ANTES o tom era sorteado DEPOIS de tocar (valia só para o próximo som); agora vale para este
        audioSource.pitch = randomizePitch ? 1 + Random.Range(-pitchRandom, pitchRandom) : 1;
        audioSource.PlayOneShot(soundFX, volume);
    }

    public void PlayRollSoundFX()
    {
        AudioClip rolamento = AudioDoJogo.Sortear(AudioDoJogo.Sons ? AudioDoJogo.Sons.rolamento : null);
        PlaySoundFX(rolamento ? rolamento : WorldSoundFXManager.instance.rollSFX, .9f, true, .06f);
    }

    public virtual void PlayStanceBreakSoundFX()
    {
        PlaySoundFX(WorldSoundFXManager.instance.stanceBreakSFX);
    }

    public virtual void PlayParrySoundFX()
    {
        PlaySoundFX(WorldSoundFXManager.instance.parrySFX);
        PlaySoundFX(WorldSoundFXManager.instance.parryRingSFX, .7f, true, .05f);
    }

    public virtual void PlayCriticalStrikeSoundFX()
    {
        PlaySoundFX(WorldSoundFXManager.instance.criticalStrikeSFX);
    }

    [Header("Death")]
    [SerializeField] protected AudioClip[] deathSounds;

    public void PlayDeathSoundFX()
    {
        if (deathSounds != null && deathSounds.Length > 0)
            PlaySoundFX(WorldSoundFXManager.instance.ChooseRandomSFXFromArray(deathSounds), 1f, true, .05f);
    }

    public void PlayDamageGruntSoundFX()
    {
        if (damageGrunts.Length > 0)
            PlaySoundFX(WorldSoundFXManager.instance.ChooseRandomSFXFromArray(damageGrunts));   
    }        

    public virtual void PlayAttackGruntSoundFX()
    {
        if (attackGrunts.Length > 0)
            PlaySoundFX(WorldSoundFXManager.instance.ChooseRandomSFXFromArray(attackGrunts));   
    }

    // Passo de quem encosta o pé no chão (CharacterFootStepSFXMaker). Quem tem passos próprios (Orc) usa os seus;
    // os demais usam a superfície pisada da biblioteca, com som de corrida se estiver correndo.
    public virtual void PlayFootStepSoundFX(Collider chao = null)
    {
        if (footSteps.Length > 0)
        {
            PlaySoundFX(WorldSoundFXManager.instance.ChooseRandomSFXFromArray(footSteps));
            return;
        }
        var sons = AudioDoJogo.Sons;
        if (!sons || sons.superficies == null || sons.superficies.Length == 0) return;
        var superficie = sons.EscolherSuperficie(chao);
        var rede = GetComponent<CharacterNetworkManager>();
        bool correndo = rede && rede.isSprinting.Value;
        AudioClip clip = AudioDoJogo.Sortear(correndo && superficie.corrida != null && superficie.corrida.Length > 0 ? superficie.corrida : superficie.caminhada);
        PlaySoundFX(clip, correndo ? .6f : .45f, true, .07f);
    }
    
}
