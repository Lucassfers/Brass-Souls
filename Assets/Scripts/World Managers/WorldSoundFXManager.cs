using UnityEngine;
using UnityEngine.SceneManagement;
using System.Collections;

public class WorldSoundFXManager : MonoBehaviour
{
    public static WorldSoundFXManager instance;

    [Header("Boss Track Player")]
    [SerializeField] AudioSource bossIntroPlayer;
    [SerializeField] AudioSource bossLoopPlayer;

    [Header("Damage Sounds")]
    public AudioClip[] physicalDamageSFX;

    [Header("Action Sounds")]
    public AudioClip rollSFX;
    public AudioClip stanceBreakSFX;
    public AudioClip parrySFX;
    public AudioClip parryRingSFX; // ANEL METÁLICO EM CAMADA COM O ESTALO DO parrySFX
    public AudioClip parryTellSFX; // "SHING" DO AVISO DE PARRY
    public AudioClip criticalStrikeSFX;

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
    }
    
    private void Start()
    {
        DontDestroyOnLoad(gameObject);
    }

    private void OnEnable()
    {
        SceneManager.sceneLoaded += OnSceneLoaded;
    }

    private void OnDisable()
    {
        SceneManager.sceneLoaded -= OnSceneLoaded;
    }

    // O OBJETO SOBREVIVE À TROCA DE CENA: AO IR PARA O MENU (OU TROCAR A CENA INTEIRA) A ARENA SUMIU, ENTÃO A MÚSICA DO BOSS PARA NA HORA.
    // SE A NOVA CENA TIVER UMA LUTA ATIVA, O BOSS CHAMA PlayBossTrack DE NOVO AO SPAWNAR.
    private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
    {
        if (scene.buildIndex == 0 || mode == LoadSceneMode.Single)
            StopBossMusicImmediately();
    }

    public AudioClip ChooseRandomSFXFromArray(AudioClip[] array)
    {
        int index = Random.Range(0, array.Length);
        return array[index];
    }

    public void PlayBossTrack(AudioClip introTrack, AudioClip loopTrack)
    {
        // CANCELA UM FADE-OUT EM ANDAMENTO: SENÃO ELE ZERAVA O VOLUME E DAVA Stop() NA MÚSICA QUE ACABOU DE COMEÇAR
        CancelBossMusicFade();

        bossIntroPlayer.Stop();
        bossLoopPlayer.Stop();

        bossIntroPlayer.volume = 1f;
        bossIntroPlayer.clip = introTrack;
        bossIntroPlayer.loop = false;
        bossIntroPlayer.Play();

        bossLoopPlayer.volume = 1f;
        bossLoopPlayer.clip = loopTrack;
        bossLoopPlayer.loop = true;
        bossLoopPlayer.PlayDelayed(introTrack != null ? introTrack.length : 0f);
    }

    public void StopBossMusic()
    {
        if (!isActiveAndEnabled)
        {
            StopBossMusicImmediately();
            return;
        }

        CancelBossMusicFade();
        bossMusicFadeCoroutine = StartCoroutine(FadeOutBossMusicThenStop());
    }

    public void StopBossMusicImmediately()
    {
        CancelBossMusicFade();

        if (bossIntroPlayer != null) bossIntroPlayer.Stop();
        if (bossLoopPlayer != null) bossLoopPlayer.Stop();
    }

    private Coroutine bossMusicFadeCoroutine;

    private void CancelBossMusicFade()
    {
        if (bossMusicFadeCoroutine != null)
        {
            StopCoroutine(bossMusicFadeCoroutine);
            bossMusicFadeCoroutine = null;
        }
    }

    private IEnumerator FadeOutBossMusicThenStop()
    {
        // TEMPO NÃO ESCALADO: COM O JOGO PAUSADO (timeScale = 0) O FADE NUNCA TERMINAVA E A MÚSICA FICAVA TOCANDO PARA SEMPRE
        while (bossLoopPlayer.volume > 0f || bossIntroPlayer.volume > 0f)
        {
            float step = Time.unscaledDeltaTime;
            bossLoopPlayer.volume = Mathf.Max(0f, bossLoopPlayer.volume - step);
            bossIntroPlayer.volume = Mathf.Max(0f, bossIntroPlayer.volume - step);
            yield return null;
        }

        bossIntroPlayer.Stop();
        bossLoopPlayer.Stop();
        bossMusicFadeCoroutine = null;
    }
    //public AudioClip ChooseRandomFootStepSoundBasedOnGround(GameObject steppedOnObject, CharacterManager character)
    //{
    //    if (steppedOnObject.tag == "Untagged")
    //    {
    //        return ChooseRandomSFXFromArray(character.characterSoundFXManager.footSteps);
    //    }
    //    else if (steppedOnObject.tag == "Dirt")
    //    {
    //        return ChooseRandomSFXFromArray(character.characterSoundFXManager.footStepsDirt);
    //    }
    //    else
    //    {
    //        return ChooseRandomSFXFromArray(character.characterSoundFXManager.footSteps);
    //    }
    //}
}
