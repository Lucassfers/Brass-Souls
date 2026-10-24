using System.Collections;
using UnityEngine;

[RequireComponent(typeof(AudioSource))]
public class TitleScreenMusic : MonoBehaviour
{
    [SerializeField] float startDelay = 3f;
    [SerializeField] float fadeInDuration = 8f;

    AudioSource audioSource;
    float targetVolume;

    private void Awake()
    {
        audioSource = GetComponent<AudioSource>();

        // O VOLUME CONFIGURADO NO INSPECTOR É O VOLUME FINAL DO FADE
        targetVolume = audioSource.volume;
        audioSource.volume = 0f;
        audioSource.playOnAwake = false;
    }

    private void Start()
    {
        StartCoroutine(FadeInRoutine());
    }

    private IEnumerator FadeInRoutine()
    {
        yield return new WaitForSeconds(startDelay);

        audioSource.Play();

        float elapsed = 0f;

        while (elapsed < fadeInDuration)
        {
            elapsed += Time.deltaTime;
            audioSource.volume = Mathf.Lerp(0f, targetVolume, elapsed / fadeInDuration);
            yield return null;
        }

        audioSource.volume = targetVolume;
    }
}
