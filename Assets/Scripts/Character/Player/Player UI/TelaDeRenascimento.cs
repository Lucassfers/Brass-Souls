using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

public class TelaDeRenascimento : MonoBehaviour
{
    static TelaDeRenascimento instancia;
    Canvas canvas;
    CanvasGroup grupo;
    int versaoCena;

    public static TelaDeRenascimento Instancia
    {
        get
        {
            if (instancia == null)
            {
                GameObject objeto = new GameObject("Tela de renascimento");
                instancia = objeto.AddComponent<TelaDeRenascimento>();
            }
            return instancia;
        }
    }

    void Awake()
    {
        if (instancia != null && instancia != this)
        {
            Destroy(gameObject);
            return;
        }
        instancia = this;
        DontDestroyOnLoad(gameObject);
        canvas = gameObject.AddComponent<Canvas>();
        canvas.renderMode = RenderMode.ScreenSpaceOverlay;
        canvas.sortingOrder = 900;
        grupo = gameObject.AddComponent<CanvasGroup>();
        grupo.alpha = 0f;
        grupo.blocksRaycasts = false;
        grupo.interactable = false;

        GameObject fundo = new GameObject("Fundo preto", typeof(RectTransform), typeof(Image));
        fundo.transform.SetParent(transform, false);
        RectTransform retangulo = fundo.GetComponent<RectTransform>();
        retangulo.anchorMin = Vector2.zero;
        retangulo.anchorMax = Vector2.one;
        retangulo.offsetMin = Vector2.zero;
        retangulo.offsetMax = Vector2.zero;
        Image imagem = fundo.GetComponent<Image>();
        imagem.color = Color.black;
        imagem.raycastTarget = false;
        canvas.enabled = false;
        SceneManager.activeSceneChanged += AoTrocarCena;
    }

    void OnDestroy()
    {
        SceneManager.activeSceneChanged -= AoTrocarCena;
        if (instancia == this) instancia = null;
    }

    void AoTrocarCena(Scene anterior, Scene atual)
    {
        // Invalida também um fade que esteja sendo executado pelo jogador.
        versaoCena++;
        grupo.alpha = 0f;
        canvas.enabled = false;
    }

    public IEnumerator Escurecer(float duracao)
    {
        yield return AlterarAlfa(1f, duracao);
    }

    public IEnumerator Clarear(float duracao)
    {
        yield return AlterarAlfa(0f, duracao);
    }

    IEnumerator AlterarAlfa(float destino, float duracao)
    {
        int cena = versaoCena;
        float inicio = grupo.alpha;
        float tempo = 0f;
        canvas.enabled = true;
        while (tempo < duracao)
        {
            if (cena != versaoCena) yield break;
            float t = Mathf.Clamp01(tempo / duracao);
            grupo.alpha = Mathf.Lerp(inicio, destino, t * t * (3f - 2f * t));
            tempo += Time.unscaledDeltaTime;
            yield return null;
        }
        if (cena != versaoCena) yield break;
        grupo.alpha = destino;
        if (destino == 0f) canvas.enabled = false;
    }
}
