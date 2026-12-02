using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;

// Gerente global de áudio: música com crossfade, vinhetas, sons de interface, ambiente do mundo e volumes.
// Persistente, criado sozinho antes da primeira cena (como o MenuDoJogo). Só toca localmente: nada de rede.
public class AudioDoJogo : MonoBehaviour
{
    public static AudioDoJogo Instancia { get; private set; }
    public static BibliotecaDeSons Sons => Instancia ? Instancia.sons : null;

    const string ChaveMusica = "BrassSouls.Audio.Musica";
    const string ChaveEfeitos = "BrassSouls.Audio.Efeitos";

    BibliotecaDeSons sons;
    AudioSource musicaA, musicaB, vinheta, ui, ambiente;
    bool musicaNoA = true;
    Coroutine fadeMusica, fadeAmbiente, cicloAmbiente;

    // Ambiente noturno (grilos) intermitente: toca um trecho, some, volta depois de um silêncio.
    const float AmbienteTocaMin = 10f, AmbienteTocaMax = 20f;       // duração audível, incluindo os fades
    const float AmbienteSilencioMin = 15f, AmbienteSilencioMax = 30f;
    const float AmbienteFade = 3f;
    const float AmbienteTom = .88f, AmbienteVariacaoTom = .03f;    // levemente mais lento e grave

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    static void Iniciar()
    {
        if (Application.isBatchMode || Instancia) return;
        var go = new GameObject("Audio do Jogo");
        DontDestroyOnLoad(go);
        go.AddComponent<AudioDoJogo>();
    }

    void Awake()
    {
        Instancia = this;
        sons = Resources.Load<BibliotecaDeSons>(BibliotecaDeSons.CaminhoResources);
        musicaA = Fonte("Música A", sons ? sons.grupoMusica : null);
        musicaB = Fonte("Música B", sons ? sons.grupoMusica : null);
        vinheta = Fonte("Vinheta", sons ? sons.grupoMusica : null);
        ui = Fonte("Interface", sons ? sons.grupoUI : null);
        ambiente = Fonte("Ambiente", sons ? sons.grupoEfeitos : null);
        ambiente.loop = true;
        SceneManager.sceneLoaded += AoCarregarCena;
    }

    void Start() => AplicarVolumes(); // o mixer só aceita SetFloat depois do primeiro frame de áudio

    AudioSource Fonte(string nome, UnityEngine.Audio.AudioMixerGroup grupo)
    {
        var go = new GameObject(nome);
        go.transform.SetParent(transform, false);
        var fonte = go.AddComponent<AudioSource>();
        fonte.playOnAwake = false;
        fonte.spatialBlend = 0;
        fonte.ignoreListenerPause = nome == "Interface"; // os cliques do menu de pausa continuam soando
        fonte.outputAudioMixerGroup = grupo;
        return fonte;
    }

    // ---------------------------------------------------------------- volumes (Configurações)

    public static float VolumeMusica
    {
        get => PlayerPrefs.GetFloat(ChaveMusica, .8f);
        set { PlayerPrefs.SetFloat(ChaveMusica, Mathf.Clamp01(value)); PlayerPrefs.Save(); if (Instancia) Instancia.AplicarVolumes(); }
    }

    public static float VolumeEfeitos
    {
        get => PlayerPrefs.GetFloat(ChaveEfeitos, .8f);
        set { PlayerPrefs.SetFloat(ChaveEfeitos, Mathf.Clamp01(value)); PlayerPrefs.Save(); if (Instancia) Instancia.AplicarVolumes(); }
    }

    void AplicarVolumes()
    {
        if (!sons || !sons.mixer) return;
        sons.mixer.SetFloat("MusicVolume", Decibeis(VolumeMusica));
        sons.mixer.SetFloat("SfxVolume", Decibeis(VolumeEfeitos));
        sons.mixer.SetFloat("UiVolume", Decibeis(VolumeEfeitos));
    }

    static float Decibeis(float linear) => linear <= .0001f ? -80f : Mathf.Log10(linear) * 20f;

    // ---------------------------------------------------------------- música

    // Troca a música com crossfade. clip nulo = silêncio.
    public static void TocarMusica(AudioClip clip, float fade = 2f, bool repetir = true, float volume = 1f)
    {
        if (!Instancia) return;
        Instancia.Crossfade(clip, fade, repetir, volume);
    }

    public static void PararMusica(float fade = 2f) => TocarMusica(null, fade);

    void Crossfade(AudioClip clip, float fade, bool repetir, float volume)
    {
        AudioSource sai = musicaNoA ? musicaA : musicaB;
        AudioSource entra = musicaNoA ? musicaB : musicaA;
        if (clip && sai.isPlaying && sai.clip == clip) return; // já está tocando
        musicaNoA = !musicaNoA;
        if (clip)
        {
            entra.clip = clip;
            entra.loop = repetir;
            entra.volume = 0;
            entra.Play();
        }
        if (fadeMusica != null) StopCoroutine(fadeMusica);
        fadeMusica = StartCoroutine(Cruzar(sai, clip ? entra : null, fade, volume));
    }

    IEnumerator Cruzar(AudioSource sai, AudioSource entra, float duracao, float volume)
    {
        float inicioSai = sai.volume;
        for (float t = 0; t < duracao; t += Time.unscaledDeltaTime)
        {
            float k = t / duracao;
            sai.volume = Mathf.Lerp(inicioSai, 0, k);
            if (entra) entra.volume = Mathf.Lerp(0, volume, k);
            yield return null;
        }
        sai.Stop();
        sai.volume = 0;
        if (entra) entra.volume = volume;
    }

    // A música do título é um AudioSource da cena do menu; ela some quando o jogo começa.
    public static void SilenciarMusicaDoTitulo(float fade = 1.5f)
    {
        if (!Instancia) return;
        var titulo = FindAnyObjectByType<TitleScreenMusic>();
        if (titulo) Instancia.StartCoroutine(Instancia.Sumir(titulo.GetComponent<AudioSource>(), fade));
    }

    IEnumerator Sumir(AudioSource fonte, float duracao)
    {
        if (!fonte) yield break;
        fonte.GetComponent<TitleScreenMusic>()?.StopAllCoroutines(); // interrompe o fade-in, se ainda estiver nele
        float inicio = fonte.volume;
        for (float t = 0; t < duracao && fonte; t += Time.unscaledDeltaTime)
        {
            fonte.volume = Mathf.Lerp(inicio, 0, t / duracao);
            yield return null;
        }
        if (fonte) fonte.Stop();
    }

    // ---------------------------------------------------------------- vinhetas e interface

    public static void TocarVinheta(AudioClip clip, float volume = 1f)
    {
        if (!Instancia || !clip) return;
        Instancia.vinheta.PlayOneShot(clip, volume);
    }

    public enum SomDeUI { Navegar, Confirmar, Voltar, AbrirMenu }

    static float ultimoSomUI = -1;

    public static void TocarUI(SomDeUI tipo)
    {
        var s = Sons;
        if (!s) return;
        // a seleção automática ao abrir um menu também dispara "navegar": ignora logo depois de outro som de UI
        if (tipo == SomDeUI.Navegar && Time.unscaledTime - ultimoSomUI < .1f) return;
        ultimoSomUI = Time.unscaledTime;
        AudioClip clip = tipo == SomDeUI.Navegar ? s.uiNavegar : tipo == SomDeUI.Confirmar ? s.uiConfirmar
                       : tipo == SomDeUI.Voltar ? s.uiVoltar : s.uiAbrirMenu;
        if (clip) Instancia.ui.PlayOneShot(clip, s.volumeUI);
    }

    // ---------------------------------------------------------------- ambiente

    void AoCarregarCena(Scene cena, LoadSceneMode modo)
    {
        // fontes da cena sem canal (fog wall, letras da história...) passam a obedecer ao volume dos efeitos
        if (sons && sons.grupoEfeitos)
            foreach (AudioSource fonte in FindObjectsByType<AudioSource>(FindObjectsInactive.Include, FindObjectsSortMode.None))
                if (!fonte.outputAudioMixerGroup && fonte.gameObject.scene == cena) fonte.outputAudioMixerGroup = sons.grupoEfeitos;

        bool mundo = WorldSaveGameManager.instance && WorldSaveGameManager.instance.IsWorldScene(cena.buildIndex);
        if (mundo) LigarAmbiente();
        else
        {
            DesligarAmbiente(1f);
            PararMusica(1f);
        }
    }

    void LigarAmbiente()
    {
        if (!sons || sons.ambienteNoite == null || sons.ambienteNoite.Length == 0) return;
        AudioClip clip = sons.ambienteNoite[Random.Range(0, sons.ambienteNoite.Length)];
        if (!clip) return;
        if (fadeAmbiente != null) { StopCoroutine(fadeAmbiente); fadeAmbiente = null; }
        if (cicloAmbiente != null) StopCoroutine(cicloAmbiente);
        cicloAmbiente = StartCoroutine(CicloDoAmbiente(clip));
    }

    public static void DesligarAmbiente(float fade = 2f)
    {
        if (!Instancia) return;
        // o ciclo para mesmo em silêncio, senão ele religaria o som fora do mundo
        if (Instancia.cicloAmbiente != null) { Instancia.StopCoroutine(Instancia.cicloAmbiente); Instancia.cicloAmbiente = null; }
        if (!Instancia.ambiente.isPlaying) return;
        if (Instancia.fadeAmbiente != null) Instancia.StopCoroutine(Instancia.fadeAmbiente);
        Instancia.fadeAmbiente = Instancia.StartCoroutine(Instancia.Volume(Instancia.ambiente, 0, fade));
    }

    IEnumerator CicloDoAmbiente(AudioClip clip)
    {
        // Trocando de cena no meio de um trecho: um clipe diferente sai suave; o mesmo segue tocando.
        if (ambiente.isPlaying && ambiente.clip != clip)
        {
            yield return FadeSuave(ambiente, 0, 1f);
            ambiente.Stop();
        }
        bool primeiro = true;
        while (true)
        {
            if (!ambiente.isPlaying)
            {
                yield return new WaitForSecondsRealtime(primeiro ? Random.Range(.5f, 3f) : Random.Range(AmbienteSilencioMin, AmbienteSilencioMax));
                ambiente.clip = clip;
                ambiente.pitch = AmbienteTom + Random.Range(-AmbienteVariacaoTom, AmbienteVariacaoTom);
                ambiente.volume = 0;
                ambiente.Play();
                ambiente.time = Random.Range(0f, clip.length * .9f); // começa num ponto qualquer do clipe
            }
            primeiro = false;
            float audivel = Random.Range(AmbienteTocaMin, AmbienteTocaMax);
            yield return FadeSuave(ambiente, sons.volumeAmbiente, AmbienteFade);
            yield return new WaitForSecondsRealtime(Mathf.Max(0, audivel - 2 * AmbienteFade));
            yield return FadeSuave(ambiente, 0, AmbienteFade);
            ambiente.Stop();
        }
    }

    // Fade com curva suave (SmoothStep) e relógio real, sem degraus nem cliques.
    IEnumerator FadeSuave(AudioSource fonte, float alvo, float duracao)
    {
        float inicio = fonte.volume;
        for (float t = 0; t < duracao; t += Time.unscaledDeltaTime)
        {
            fonte.volume = Mathf.Lerp(inicio, alvo, Mathf.SmoothStep(0, 1, t / duracao));
            yield return null;
        }
        fonte.volume = alvo;
    }

    IEnumerator Volume(AudioSource fonte, float alvo, float duracao)
    {
        float inicio = fonte.volume;
        for (float t = 0; t < duracao; t += Time.unscaledDeltaTime)
        {
            fonte.volume = Mathf.Lerp(inicio, alvo, t / duracao);
            yield return null;
        }
        fonte.volume = alvo;
        if (alvo <= 0) fonte.Stop();
    }

    // ---------------------------------------------------------------- utilitário

    // Toca um som 3D solto num ponto (impactos, bloqueios), roteado para Efeitos.
    // duracaoMax > 0 corta o som com fade (clipes de cauda longa); inicioMax sorteia o ponto de partida.
    public static void TocarEm(AudioClip clip, Vector3 posicao, float volume = 1f, float variacaoTom = .08f,
                               float duracaoMax = 0f, float inicioMax = 0f)
    {
        if (!clip) return;
        var go = new GameObject("Som " + clip.name);
        go.transform.position = posicao;
        var fonte = go.AddComponent<AudioSource>();
        fonte.clip = clip;
        fonte.volume = volume;
        fonte.pitch = 1 + Random.Range(-variacaoTom, variacaoTom);
        fonte.spatialBlend = 1;
        fonte.minDistance = 2;
        fonte.maxDistance = 40;
        fonte.rolloffMode = AudioRolloffMode.Linear;
        if (Sons) fonte.outputAudioMixerGroup = Sons.grupoEfeitos;
        if (inicioMax > 0) fonte.time = Random.Range(0f, Mathf.Min(inicioMax, clip.length * .5f));
        fonte.Play();

        float restante = (clip.length - fonte.time) / Mathf.Max(.1f, fonte.pitch);
        if (duracaoMax > 0 && restante > duracaoMax)
        {
            if (Instancia) Instancia.StartCoroutine(Encurtar(fonte, duracaoMax, .3f));
            Destroy(go, duracaoMax + .05f);
        }
        else Destroy(go, restante + .1f);
    }

    static IEnumerator Encurtar(AudioSource fonte, float duracao, float fade)
    {
        yield return new WaitForSeconds(Mathf.Max(0, duracao - fade));
        if (!fonte) yield break;
        float inicio = fonte.volume;
        for (float t = 0; t < fade && fonte; t += Time.deltaTime)
        {
            fonte.volume = Mathf.Lerp(inicio, 0, t / fade);
            yield return null;
        }
        if (fonte) fonte.volume = 0;
    }

    public static AudioClip Sortear(AudioClip[] clips) =>
        clips == null || clips.Length == 0 ? null : clips[Random.Range(0, clips.Length)];
}
