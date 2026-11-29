using UnityEngine;
using TMPro;
using System.Collections;
using BrassSouls.UI;

public class PlayerUIPopUpManager : MonoBehaviour
{
    [Header("Pop Up Message")]
    [SerializeField] TextMeshProUGUI popUpMessageText;
    [SerializeField] GameObject popUpMessageGameObject;



    [Header("Death presentation")]
    [SerializeField] BrassDeathPresentation deathPresentation;
    [Header("YOU DIED Pop Up")]
    [SerializeField] GameObject youDiedPopUpGameObject;
    [SerializeField] TextMeshProUGUI youDiedPopUpBackgroundText;
    [SerializeField] TextMeshProUGUI youDiedPopUpText;
    [SerializeField] CanvasGroup youDiedPopUpCanvasGroup;   // Permite definir o alfa para desvanecer ao longo do tempo
    
    [Header("Boss defeated presentation")]
    [SerializeField] BrassDeathPresentation bossDefeatedPresentation;
    [Header("BOSS DEFEATED Pop Up")]
    [SerializeField] GameObject bossDefeatedPopUpGameObject;
    [SerializeField] TextMeshProUGUI bossDefeatedPopUpBackgroundText;
    [SerializeField] TextMeshProUGUI bossDefeatedPopUpText;
    [SerializeField] CanvasGroup bossDefeatedPopUpCanvasGroup;   // Permite definir o alfa para desvanecer ao longo do tempo
    
    [Header("CALDEIRA DA ORDEM Pop Up")]
    [SerializeField] GameObject CaldeiraRestoredPopUpGameObject;
    [SerializeField] TextMeshProUGUI CaldeiraRestoredPopUpBackgroundText;
    [SerializeField] TextMeshProUGUI CaldeiraRestoredPopUpText;
    [SerializeField] CanvasGroup CaldeiraRestoredPopUpCanvasGroup;   // Permite definir o alfa para desvanecer ao longo do tempo

    public void CloseAllPopUpWindows()
    {
        popUpMessageGameObject.SetActive(false);
        
        PlayerUIManager.instance.popUpWindowsIsOpen = false;
    }

    public void SendPlayerMessagePopUp(string messageText)
    {
        PlayerUIManager.instance.popUpWindowsIsOpen = true;
        popUpMessageText.text = messageText;
        popUpMessageGameObject.SetActive(true);
    }

    public void SendYouDiedPopUp()
    {
        if (AudioDoJogo.Sons) AudioDoJogo.TocarVinheta(AudioDoJogo.Sons.vinhetaMorte, AudioDoJogo.Sons.volumeVinhetaMorte);
        // The dedicated view owns the full sequence; serialized legacy fields remain for older prefabs.
        if (deathPresentation)
        {
            deathPresentation.Show();
            return;
        }
        StopAllCoroutines();
        // ATIVA OS EFEITOS DE PÓS-PROCESSAMENTO

        youDiedPopUpGameObject.SetActive(true);
        youDiedPopUpBackgroundText.characterSpacing = 0;
        StartCoroutine(StretchPopUpTextOverTime(youDiedPopUpBackgroundText, 8, 19f));
        StartCoroutine(FadeInPopUpOverTime(youDiedPopUpCanvasGroup, 5f));
        StartCoroutine(WaitThenFadeOutPopUpOverTime(youDiedPopUpCanvasGroup, 2f, 5f));
    }

    public void SendBossDefeatedPopUp(string bossDefeatedMessage)
    {
        if (AudioDoJogo.Sons) AudioDoJogo.TocarVinheta(AudioDoJogo.Sons.vinhetaBossDerrotado, AudioDoJogo.Sons.volumeVinhetaBoss);
        bossDefeatedPopUpText.text = bossDefeatedMessage;
        bossDefeatedPopUpBackgroundText.text = bossDefeatedMessage;

        // The dedicated view owns the full sequence; serialized legacy fields remain for older prefabs.
        if (bossDefeatedPresentation)
        {
            bossDefeatedPresentation.Show();
            return;
        }
        StopAllCoroutines();
        // ATIVA OS EFEITOS DE PÓS-PROCESSAMENTO

        bossDefeatedPopUpGameObject.SetActive(true);
        bossDefeatedPopUpBackgroundText.characterSpacing = 0;
        StartCoroutine(StretchPopUpTextOverTime(bossDefeatedPopUpBackgroundText, 8, 19f));
        StartCoroutine(FadeInPopUpOverTime(bossDefeatedPopUpCanvasGroup, 5f));
        StartCoroutine(WaitThenFadeOutPopUpOverTime(bossDefeatedPopUpCanvasGroup, 2f, 5f));
    }

    public void SendCaldeiraRestoredPopUp(string caldeiraRestoredMessage)
    {
        if (AudioDoJogo.Sons) AudioDoJogo.TocarVinheta(AudioDoJogo.Sons.vinhetaCaldeira, AudioDoJogo.Sons.volumeVinhetaCaldeira);
        CaldeiraRestoredPopUpText.text = caldeiraRestoredMessage;
        CaldeiraRestoredPopUpBackgroundText.text = caldeiraRestoredMessage;

        CaldeiraRestoredPopUpGameObject.SetActive(true);
        CaldeiraRestoredPopUpBackgroundText.characterSpacing = 0;
        StartCoroutine(StretchPopUpTextOverTime(CaldeiraRestoredPopUpBackgroundText, 8, 19f));
        StartCoroutine(FadeInPopUpOverTime(CaldeiraRestoredPopUpCanvasGroup, 5f));
        StartCoroutine(WaitThenFadeOutPopUpOverTime(CaldeiraRestoredPopUpCanvasGroup, 2f, 5f));
    }

    private IEnumerator StretchPopUpTextOverTime(TextMeshProUGUI text, float duration, float stretchAmount)
    {
        if (duration > 0f)
        {
            text.characterSpacing = 0f; // RESETA O ESPAÇAMENTO DE CARACTERES PARA 0
            float timer = 0;
            
            yield return null;

            while (timer < duration)
            {
                timer = timer + Time.deltaTime;
                text.characterSpacing = Mathf.Lerp(text.characterSpacing, stretchAmount, duration * (Time.deltaTime / 20));
                yield return null;
            }
        }
    }

    private IEnumerator FadeInPopUpOverTime(CanvasGroup canvas, float duration)
    {
        if (duration > 0f)
        {
            canvas.alpha = 0; // RESETA O ALFA PARA 0
            float timer = 0;

            yield return null;

            while (timer < duration)
            {
                timer = timer + Time.deltaTime;
                canvas.alpha = Mathf.Lerp(canvas.alpha, 1f, duration * Time.deltaTime);
                yield return null;
            }
        }

        canvas.alpha = 1; // GARANTE QUE O ALFA SEJA DEFINIDO PARA 1 NO FINAL

        yield return null;
    }

    private IEnumerator WaitThenFadeOutPopUpOverTime(CanvasGroup canvas, float duration, float delay)
    {
        if (duration > 0)
        {
            while (delay > 0)
            {
                delay = delay - Time.deltaTime;
                yield return null;
            }

            canvas.alpha = 1; // RESETA O ALFA PARA 1
            float timer = 0;

            yield return null;

            while (timer < duration)
            {
                timer = timer + Time.deltaTime;
                canvas.alpha = Mathf.Lerp(canvas.alpha, 0f, duration * Time.deltaTime);
                yield return null;
            }
        }

        canvas.alpha = 0; // GARANTE QUE O ALFA SEJA DEFINIDO PARA 0 NO FINAL

        yield return null;
    }
}
